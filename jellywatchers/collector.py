"""Опрос активных сессий и расчёт просмотренного времени."""

from __future__ import annotations

import json
import threading
from datetime import timedelta

from . import rules
from .config import Config
from .db import Store, iso, parse_iso, utc_now
from .history import library_for, library_roots
from .jellyfin import JellyfinClient
from .sessions import is_continuation, merge_continuations

TICKS = 10_000_000


class Collector:
    def __init__(self, config: Config, store: Store, client: JellyfinClient):
        self.config = config
        self.store = store
        self.client = client
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._library_roots: list[tuple[str, str]] | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, name="collector", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def _loop(self) -> None:
        while not self._stop.is_set():
            self.refresh_once()
            self._stop.wait(self.config.poll_interval)

    def refresh_once(self) -> None:
        try:
            self._refresh()
            self.store.set_meta("last_error", "")
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            self.store.set_meta("last_error", message[:500])
            print(f"[collector] {message}", flush=True)

    def _refresh(self) -> None:
        now = utc_now()
        now_str = iso(now)
        for user in self.client.users():
            if user.get("Id"):
                self._upsert_user(str(user["Id"]), str(user.get("Name") or "Unknown"), now_str)

        active: set[str] = set()
        sessions = self.client.sessions()
        playing = [
            session for session in sessions
            if isinstance(session.get("NowPlayingItem"), dict)
            and session["NowPlayingItem"].get("Id")
        ]
        counts: dict[tuple[str, str], int] = {}
        for session in playing:
            pair = (
                str(session.get("UserId") or ""),
                str(session["NowPlayingItem"]["Id"]),
            )
            counts[pair] = counts.get(pair, 0) + 1
        for session in playing:
            item = session["NowPlayingItem"]
            base_key = "|".join(
                str(part)
                for part in (
                    session.get("Id") or "",
                    session.get("DeviceId") or "",
                    session.get("UserId") or "",
                    item.get("Id") or "",
                )
                if part
            ) or str(item["Id"])
            self._upsert_item(item, now_str)

            state = session.get("PlayState") or {}
            position = int(state.get("PositionTicks") or 0)
            run_ticks = int(item.get("RunTimeTicks") or 0)
            transcode = session.get("TranscodingInfo") or {}
            fields = (
                str(state.get("PlayMethod") or ""),
                str(session.get("Client") or ""),
                str(session.get("DeviceName") or ""),
                str(session.get("DeviceId") or ""),
                str(session.get("RemoteEndPoint") or ""),
                "direct" if transcode.get("IsVideoDirect") else str(transcode.get("VideoCodec") or ""),
                "direct" if transcode.get("IsAudioDirect") else str(transcode.get("AudioCodec") or ""),
                ",".join(str(r) for r in (transcode.get("TranscodeReasons") or [])),
            )
            user_id = str(session.get("UserId") or "")
            if user_id and session.get("UserName"):
                self._upsert_user(user_id, str(session["UserName"]), now_str)

            allow_continuation = counts.get((user_id, str(item["Id"])), 0) == 1
            key = self._track_session(
                base_key, user_id, str(item["Id"]), position, run_ticks,
                bool(state.get("IsPaused")), now, now_str, fields,
                allow_continuation=allow_continuation,
            )
            active.add(key)
        self._close_stale(active, now_str)
        rule = rules.load(self.store, self.config)
        merge_continuations(self.store, rule.merge_gap_seconds, rule.complete_ratio)
        self.store.set_meta("last_poll", now_str)

    def _track_session(
        self,
        base_key: str,
        user_id: str,
        item_id: str,
        position: int,
        run_ticks: int,
        paused: bool,
        now,
        now_str: str,
        fields: tuple,
        allow_continuation: bool = True,
    ) -> str:
        """Один просмотр = одна строка в БД.

        Возвращает фактический ключ строки (может получить суффикс при повторном
        просмотре того же файла внутри одной Jellyfin-сессии). Сессия на другом
        устройстве, начальная в течение окна продолжения, обновляет ту же строку.
        """
        rule = rules.load(self.store, self.config)
        row = self.store.one(
            "SELECT * FROM play_sessions WHERE session_key=? OR session_key LIKE ? "
            "ORDER BY id DESC LIMIT 1",
            (base_key, base_key + "#%"),
        )
        continuing = False
        if row is None and allow_continuation:
            threshold = iso(now - timedelta(seconds=rule.merge_gap_seconds))
            recent = self.store.one(
                "SELECT * FROM play_sessions WHERE user_id=? AND item_id=? "
                "AND last_seen_at>=? ORDER BY last_seen_at DESC LIMIT 1",
                (user_id, item_id, threshold),
            )
            if recent and is_continuation(recent, now, rule.merge_gap_seconds, rule.complete_ratio):
                row = recent
                continuing = True
        prev_position = int(row["position_ticks"] or 0) if row else 0
        max_position = int(row["max_position_ticks"] or 0) if row else 0

        # Позиция откатилась к началу — это новый просмотр того же файла.
        # Старая строка должна остаться в истории, поэтому делаем новый ключ.
        # При продолжении на другом устройстве позиция может легитимно начаться
        # с сохранённого места, поэтому этот защитный механизм не применяем.
        if (
            row and not continuing
            and prev_position > run_ticks * 0.1 and position * 4 < prev_position
        ):
            key = f"{base_key}#r{row['id']}"
            row = None
            prev_position = 0
            max_position = 0
        else:
            key = row["session_key"] if row else base_key

        max_position = max(max_position, position)
        completion = round(min(100.0, max_position * 100.0 / run_ticks), 2) if run_ticks else 0.0

        if row is None:
            for attempt in range(10):
                try:
                    self.store.execute(
                        "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
                        "position_ticks,max_position_ticks,played_seconds,completion,paused,play_method,"
                        "client,device,device_id,ip,video_codec,audio_codec,transcode_reason,source) "
                        "VALUES(?,?,?,?,?,?,?,0,?,?,?,?,?,?,?,?,?,?,'poll')",
                        (
                            key, user_id, item_id, now_str, now_str, position, position,
                            completion, 1 if paused else 0, *fields,
                        ),
                    )
                    break
                except Exception as exc:
                    if "UNIQUE" not in str(exc) or attempt == 9:
                        raise
                    key = f"{base_key}#{int(now.timestamp())}#{attempt}"
            return key

        # Сессию могли закрыть как устаревшую, а воспроизведение продолжается —
        # открываем её заново вместо вставки дубля с тем же ключом.
        if row["ended_at"]:
            self.store.execute(
                "UPDATE play_sessions SET ended_at=NULL WHERE id=?", (row["id"],)
            )

        try:
            elapsed = max(0.0, (now - parse_iso(row["last_seen_at"])).total_seconds())
        except (ValueError, TypeError):
            elapsed = float(self.config.poll_interval)
        delta = max(0, position - prev_position)
        seconds = 0.0 if paused else min(delta, elapsed * TICKS) / TICKS
        self.store.execute(
            "UPDATE play_sessions SET last_seen_at=?,position_ticks=?,max_position_ticks=?,"
            "played_seconds=?,completion=?,paused=?,play_method=?,client=?,device=?,device_id=?,ip=?,"
            "video_codec=?,audio_codec=?,transcode_reason=? WHERE id=?",
            (
                now_str,
                position,
                max_position,
                round(float(row["played_seconds"] or 0) + seconds, 3),
                completion,
                1 if paused else 0,
                *fields,
                row["id"],
            ),
        )
        self._track_usage(row["id"], user_id, item_id, fields, seconds, now, now_str)
        return key

    def _track_usage(
        self, session_id: int, user_id: str, item_id: str, fields: tuple,
        seconds: float, now, now_str: str,
    ) -> None:
        """Учесть время за текущий опрос за конкретное устройство/плеер.

        Сессия может продолжаться на другом устройстве: основная строка
        `play_sessions` при этом одна, а здесь остаётся отдельная запись на
        каждое устройство. Так «Клиенты и устройства» показывает реальные
        10 и 40 минут, а не одно объединённое значение.
        """
        if seconds <= 0:
            return
        play_method, client, device, device_id, ip, video, audio, reasons = fields
        device_key = str(device_id or (client + "|" + device))
        window = max(self.config.stale_after * 2, self.config.poll_interval * 3)
        threshold = iso(now - timedelta(seconds=window))
        previous = self.store.one(
            "SELECT * FROM session_devices WHERE session_id=? AND device_key=? "
            "AND last_seen_at>=? ORDER BY id DESC LIMIT 1",
            (session_id, device_key, threshold),
        )
        transcode = 1 if (play_method == "Transcode" or reasons) else 0
        if previous:
            self.store.execute(
                "UPDATE session_devices SET last_seen_at=?,seconds=seconds+?,client=?,"
                "device=?,play_method=?,transcode=?,ip=?,video_codec=?,audio_codec=?,"
                "transcode_reason=? WHERE id=?",
                (
                    now_str, round(seconds, 3), client, device, play_method, transcode,
                    ip, video, audio, reasons, previous["id"],
                ),
            )
            return
        self.store.execute(
            "INSERT INTO session_devices(session_id,user_id,item_id,device_key,client,device,"
            "device_id,play_method,transcode,started_at,last_seen_at,seconds,ip,video_codec,"
            "audio_codec,transcode_reason,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'poll')",
            (
                session_id, user_id, item_id, device_key, client, device, device_id,
                play_method, transcode,
                iso(now - timedelta(seconds=seconds)), now_str, round(seconds, 3),
                ip, video, audio, reasons,
            ),
        )

    def _close_stale(self, active: set[str], now_str: str) -> None:
        rule = rules.load(self.store, self.config)
        rows = self.store.query(
            "SELECT id, session_key, played_seconds FROM play_sessions WHERE ended_at IS NULL"
        )
        for row in rows:
            if row["session_key"] in active:
                continue
            self.store.execute(
                "UPDATE play_sessions SET ended_at=? WHERE id=? AND ended_at IS NULL",
                (now_str, row["id"]),
            )
            if float(row["played_seconds"] or 0) < rule.min_play_seconds:
                self.store.execute("DELETE FROM play_sessions WHERE id=?", (row["id"],))
        threshold = iso(utc_now() - timedelta(seconds=self.config.stale_after))
        self.store.execute(
            "UPDATE play_sessions SET ended_at=? WHERE ended_at IS NULL AND last_seen_at < ?",
            (now_str, threshold),
        )

    def _upsert_user(self, user_id: str, name: str, now_str: str) -> None:
        self.store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name",
            (user_id, name, now_str),
        )

    def _upsert_item(self, item: dict, now_str: str) -> None:
        genres = item.get("Genres") or []
        path = str(item.get("Path") or "")
        library = None
        if path:
            if self._library_roots is None:
                try:
                    self._library_roots = library_roots(self.client)
                except Exception:
                    self._library_roots = []
            library = library_for(path, self._library_roots)
        self.store.execute(
            "INSERT INTO items(id,name,type,series_name,season_number,episode_number,run_ticks,genres,library,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,"
            "type=excluded.type,series_name=excluded.series_name,"
            "season_number=excluded.season_number,episode_number=excluded.episode_number,"
            "run_ticks=excluded.run_ticks,genres=COALESCE(excluded.genres,genres),"
            "library=COALESCE(excluded.library,library)",
            (
                str(item["Id"]),
                str(item.get("Name") or "Unknown"),
                str(item.get("Type") or ""),
                str(item.get("SeriesName") or ""),
                item.get("ParentIndexNumber"),
                item.get("IndexNumber"),
                item.get("RunTimeTicks"),
                json.dumps(genres, ensure_ascii=False) if genres else None,
                library,
                now_str,
            ),
        )
