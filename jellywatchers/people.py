"""Сканирование персон Jellyfin и поиск дублей по внешним идентификаторам."""

from __future__ import annotations

import difflib
import itertools
import unicodedata
from datetime import datetime, timedelta, timezone

SCAN_META_KEY = "actor_scan_at"
INTERVAL_META_KEY = "actor_scan_interval_hours"
DEFAULT_INTERVAL_HOURS = 24


def _stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}

PROVIDER_LABELS = {"imdb": "IMDb", "tmdb": "TMDb", "tvdb": "TVDB"}
NAME_SIMILARITY_THRESHOLD = 0.84


def _latin_key(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = "".join(ch if ch.isalnum() else " " for ch in text.casefold())
    return " ".join(text.split())


def name_keys(value: str) -> set[str]:
    """Ключи для сравнения имён: латиница и транслитерация кириллицы."""
    keys: set[str] = set()
    latin = _latin_key(value)
    if latin:
        keys.add(latin)
    if any("\u0400" <= ch <= "\u04ff" for ch in value or ""):
        translit = _latin_key("".join(_CYRILLIC.get(ch, ch) for ch in value.casefold()))
        if translit:
            keys.add(translit)
    return {key for key in keys if len(key.replace(" ", "")) >= 5}


def name_similarity(first: str, second: str) -> float:
    """Лучшее сходство имён с учётом транслитерации.

    Сравниваются только варианты с общей частью имени (обычно фамилией),
    чтобы не склеивать просто похожие по написанию, но разные имена.
    """
    first_keys = name_keys(first)
    second_keys = name_keys(second)
    best = 0.0
    for key_a in first_keys:
        tokens_a = set(key_a.split())
        for key_b in second_keys:
            tokens_b = set(key_b.split())
            if not tokens_a & tokens_b:
                continue
            ratio = difflib.SequenceMatcher(None, key_a, key_b).ratio()
            best = max(best, ratio)
    return best


def similar_names(first: str, second: str,
                  threshold: float = NAME_SIMILARITY_THRESHOLD) -> bool:
    """Приблизительное совпадение имён, включая русскую транслитерацию."""
    return name_similarity(first, second) >= threshold


def confidence_label(score: int) -> tuple[str, str]:
    """Человеческая оценка уверенности и CSS-тон для интерфейса."""
    if score >= 90:
        return "Высокая", "high"
    if score >= 75:
        return "Средняя", "medium"
    return "Низкая", "low"


def scanned_at(store) -> str:
    return store.get_meta(SCAN_META_KEY, "") or ""


def scan_interval_hours(store) -> int:
    try:
        hours = int(float(store.get_meta(INTERVAL_META_KEY, DEFAULT_INTERVAL_HOURS)))
    except (TypeError, ValueError):
        hours = DEFAULT_INTERVAL_HOURS
    return max(1, min(168, hours))


def set_scan_interval_hours(store, hours) -> int:
    try:
        value = int(float(hours))
    except (TypeError, ValueError) as exc:
        raise ValueError("Интервал должен быть числом часов") from exc
    value = max(1, min(168, value))
    store.set_meta(INTERVAL_META_KEY, str(value))
    return value


def scan_people(store, client, *, force: bool = False,
                interval_hours: float = DEFAULT_INTERVAL_HOURS) -> int:
    """Сохраняет ProviderIds персон. Возвращает number обработанных записей."""
    last = scanned_at(store)
    if not force and last:
        try:
            when = datetime.fromisoformat(last.replace("Z", "+00:00"))
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - when < timedelta(hours=interval_hours):
                return 0
        except ValueError:
            pass

    people = client.persons()
    for person in people:
        person_id = person.get("Id")
        if not person_id:
            continue
        name = person.get("Name") or ""
        tag = person.get("PrimaryImageTag") or ""
        providers = person.get("ProviderIds") or {}
        imdb = str(providers.get("Imdb") or "")
        tmdb = str(providers.get("Tmdb") or "")
        tvdb = str(providers.get("Tvdb") or "")
        store.execute(
            "INSERT INTO people(id,name,image_tag) VALUES(?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET "
            "name=excluded.name, image_tag=COALESCE(NULLIF(excluded.image_tag,''),people.image_tag)",
            (person_id, name, tag),
        )
        store.execute(
            "INSERT INTO person_provider_ids(person_id,imdb_id,tmdb_id,tvdb_id) "
            "VALUES(?,?,?,?) ON CONFLICT(person_id) DO UPDATE SET "
            "imdb_id=CASE WHEN excluded.imdb_id!='' THEN excluded.imdb_id "
            "ELSE person_provider_ids.imdb_id END, "
            "tmdb_id=CASE WHEN excluded.tmdb_id!='' THEN excluded.tmdb_id "
            "ELSE person_provider_ids.tmdb_id END, "
            "tvdb_id=CASE WHEN excluded.tvdb_id!='' THEN excluded.tvdb_id "
            "ELSE person_provider_ids.tvdb_id END",
            (person_id, imdb, tmdb, tvdb),
        )
    store.set_meta(SCAN_META_KEY, _stamp())
    return len(people)


def _person_titles(store, person_ids: set[str]) -> dict[str, list[str]]:
    """Названия тайтлов, где встречается персона (эпизоды — по названию сериала).

    Учитываются и каталог медиатеки, и элементы из истории просмотров.
    Удалённые из Jellyfin элементы пропускаются; повторы и разные эпизоды
    одного сериала схлопываются в одно название.
    """
    if not person_ids:
        return {}
    found: dict[str, set[str]] = {}
    ids = sorted(person_ids)
    catalog_sql = (
        "SELECT cp.person_id AS person_id, "
        "CASE WHEN ci.type IN ('Episode','Season') "
        "AND TRIM(COALESCE(ci.series_name,'')) <> '' "
        "THEN TRIM(ci.series_name) ELSE TRIM(ci.name) END AS title "
        "FROM catalog_people cp JOIN catalog_items ci ON ci.id=cp.item_id "
        "WHERE cp.person_id IN ({marks}) AND COALESCE(ci.missing,0)=0 "
        "AND TRIM(COALESCE(ci.name,'')) <> ''"
    )
    history_sql = (
        "SELECT ip.person_id AS person_id, "
        "CASE WHEN i.type IN ('Episode','Season') "
        "AND TRIM(COALESCE(i.series_name,'')) <> '' "
        "THEN TRIM(i.series_name) ELSE TRIM(i.name) END AS title "
        "FROM item_people ip JOIN items i ON i.id=ip.item_id "
        "WHERE ip.person_id IN ({marks}) AND ip.type='Actor' "
        "AND COALESCE(i.missing,0)=0 AND TRIM(COALESCE(i.name,'')) <> ''"
    )
    for offset in range(0, len(ids), 400):
        chunk = ids[offset:offset + 400]
        marks = ",".join("?" for _ in chunk)
        for sql in (catalog_sql, history_sql):
            for row in store.query(sql.format(marks=marks), tuple(chunk)):
                person_id = str(row["person_id"] or "")
                title = str(row["title"] or "").strip()
                if person_id and title:
                    found.setdefault(person_id, set()).add(title)
    return {
        person_id: sorted(titles, key=lambda title: (title.casefold(), title))
        for person_id, titles in found.items()
    }


def find_duplicates(store, alias_map: dict[str, str]) -> list[dict]:
    """Группы персон с общим IMDb/TMDb/TVDB или похожим именем.

    Уверенность группы равна самому слабому звену цепочки: общий ID — 100%,
    точное имя — 90%, похожее имя — процент сходства.
    """
    rows = store.query(
        "SELECT p.id,p.name,p.image_tag,pp.imdb_id,pp.tmdb_id,pp.tvdb_id,"
        "COALESCE(pp.ignored,0) AS ignored "
        "FROM people p LEFT JOIN person_provider_ids pp ON pp.person_id=p.id "
        "ORDER BY p.name COLLATE NOCASE"
    )
    plays: dict[str, int] = {}
    for row in store.query(
        "SELECT ip.person_id, COUNT(DISTINCT s.user_id || ':' || "
        "COALESCE(NULLIF(i.series_id,''),i.id)) AS n "
        "FROM item_people ip "
        "JOIN user_item_status s ON s.item_id=ip.item_id AND s.played=1 "
        "JOIN items i ON i.id=ip.item_id "
        "GROUP BY ip.person_id"
    ):
        plays[str(row["person_id"])] = int(row["n"] or 0)

    items: list[dict] = []
    by_key: dict[str, list[dict]] = {}
    by_name: dict[str, list[dict]] = {}
    for row in rows:
        person_id = row["id"]
        if not person_id or person_id in alias_map or row["ignored"]:
            continue
        item = {
            "id": person_id,
            "name": row["name"],
            "image_tag": row["image_tag"] or "",
            "imdb_id": row["imdb_id"] or "",
            "tmdb_id": row["tmdb_id"] or "",
            "tvdb_id": row["tvdb_id"] or "",
            "ignored": bool(row["ignored"]),
            "plays": plays.get(person_id, 0),
        }
        items.append(item)
        for prefix, value in (
            ("imdb", item["imdb_id"]),
            ("tmdb", item["tmdb_id"]),
            ("tvdb", item["tvdb_id"]),
        ):
            if value:
                by_key.setdefault(f"{prefix}:{value}", []).append(item)
        for key in name_keys(item["name"]):
            by_name.setdefault(key, []).append(item)

    parent = {item["id"]: item["id"] for item in items}

    def find(person_id: str) -> str:
        while parent[person_id] != person_id:
            parent[person_id] = parent[parent[person_id]]
            person_id = parent[person_id]
        return person_id

    def union(first: str, second: str) -> None:
        root_a, root_b = find(first), find(second)
        if root_a != root_b:
            parent[root_b] = root_a

    edges: dict[tuple[str, str], dict] = {}

    def add_edge(first_id: str, second_id: str, score: int, reason: str) -> None:
        key = tuple(sorted((first_id, second_id)))
        edge = edges.setdefault(key, {"score": 0, "reasons": []})
        edge["score"] = max(edge["score"], score)
        if reason not in edge["reasons"]:
            edge["reasons"].append(reason)

    for key, members in by_key.items():
        provider = PROVIDER_LABELS.get(key.split(":", 1)[0], "ID")
        for member in members[1:]:
            union(members[0]["id"], member["id"])
            add_edge(members[0]["id"], member["id"], 100, f"совпадает {provider}")

    def names_agree(first: dict, second: dict) -> bool:
        for field in ("imdb_id", "tmdb_id"):
            if first[field] and second[field] and first[field] != second[field]:
                return False
        return True

    for members in by_name.values():
        for member in members[1:]:
            if names_agree(members[0], member):
                union(members[0]["id"], member["id"])
                add_edge(members[0]["id"], member["id"], 90, "имена совпадают")

    # Транслитерация не всегда даёт точный ключ: «Пирс» → pirs, а не pierce.
    # Сравниваем только имена с общей частью, чтобы не перебирать все пары.
    by_token: dict[str, list[dict]] = {}
    for item in items:
        for key in name_keys(item["name"]):
            for token in key.split():
                if len(token) >= 3:
                    by_token.setdefault(token, []).append(item)
    checked: set[tuple[str, str]] = set()
    for members in by_token.values():
        for first, second in itertools.combinations(members, 2):
            if find(first["id"]) == find(second["id"]):
                continue
            pair = tuple(sorted((first["id"], second["id"])))
            if pair in checked:
                continue
            checked.add(pair)
            if not names_agree(first, second):
                continue
            if name_keys(first["name"]) & name_keys(second["name"]):
                continue
            ratio = name_similarity(first["name"], second["name"])
            if ratio >= NAME_SIMILARITY_THRESHOLD:
                union(first["id"], second["id"])
                add_edge(
                    first["id"],
                    second["id"],
                    round(ratio * 100),
                    f"имена похожи на {round(ratio * 100)}%",
                )

    components: dict[str, list[dict]] = {}
    for item in items:
        components.setdefault(find(item["id"]), []).append(item)

    duplicate_members = [
        member
        for members in components.values()
        if len(members) >= 2
        for member in members
    ]
    titles_by_person = _person_titles(
        store, {str(member["id"]) for member in duplicate_members}
    )
    for member in duplicate_members:
        member["titles"] = titles_by_person.get(str(member["id"]), [])

    result = []
    for members in components.values():
        if len(members) < 2:
            continue
        imdb = sorted({m["imdb_id"] for m in members if m["imdb_id"]})
        tmdb = sorted({m["tmdb_id"] for m in members if m["tmdb_id"]})
        tvdb = sorted({m["tvdb_id"] for m in members if m["tvdb_id"]})
        providers = (
            [{"provider": "IMDb", "value": value} for value in imdb]
            + [{"provider": "TMDb", "value": value} for value in tmdb]
            + [{"provider": "TVDB", "value": value} for value in tvdb]
        )
        primary = providers[0] if providers else {"provider": "TMDb", "value": ""}
        prefix = {
            "IMDb": "imdb",
            "TMDb": "tmdb",
            "TVDB": "tvdb",
        }[primary["provider"]]
        member_ids = {m["id"] for m in members}
        component_edges = [
            edge
            for (first_id, second_id), edge in edges.items()
            if first_id in member_ids and second_id in member_ids
        ]
        score = min((edge["score"] for edge in component_edges), default=0)
        conf_label, conf_tone = confidence_label(score)
        reasons: list[str] = []
        for edge in sorted(component_edges, key=lambda edge: -edge["score"]):
            for reason in edge["reasons"]:
                if reason not in reasons:
                    reasons.append(reason)
        result.append({
            "id": f"{prefix}:{primary['value']}",
            "provider": primary["provider"],
            "value": primary["value"],
            "providers": providers,
            "people": members,
            "plays": sum(m["plays"] for m in members),
            "confidence": score,
            "confidence_label": conf_label,
            "confidence_tone": conf_tone,
            "reasons": reasons,
        })
    result.sort(key=lambda g: (-g["plays"], g["provider"], g["value"]))
    return result
