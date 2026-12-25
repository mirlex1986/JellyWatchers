#!/usr/bin/env bash
# Установка JellyWatchersServer на Linux с systemd user unit.
# Использует только bash, coreutils и python3 из стандартной библиотеки.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(cd -- "$SCRIPT_DIR/.." && pwd)"

SERVICE_NAME="jellywatchers"
TARGET="$HOME/jellywatchers"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/jellywatchers"
CONFIG_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/jellywatchers.env"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

LISTEN_HOST="0.0.0.0"
LISTEN_PORT="8080"
JELLYFIN_URL="http://127.0.0.1:8096"
JELLYFIN_API_KEY=""
JELLYFIN_PUBLIC_URL=""

FORCE_CONFIG=0
ASSUME_YES=0
DRY_RUN=0
NO_SYSTEMD=0
HEALTH_TIMEOUT="${JW_INSTALL_HEALTH_TIMEOUT:-180}"

usage() {
  cat <<'EOF'
Установка JellyWatchersServer (Python 3 + SQLite, без Docker).

Использование:
  bash deploy/install.sh [параметры]

Каталоги и сервис:
  --dir PATH                 куда установить код (по умолчанию ~/jellywatchers)
  --data-dir PATH            каталог базы и config.json (по умолчанию ~/.local/share/jellywatchers)
  --config PATH              env-файл для systemd (по умолчанию ~/.config/jellywatchers.env)
  --unit-dir PATH            каталог systemd user unit (по умолчанию ~/.config/systemd/user)
  --service-name NAME        имя systemd user unit (по умолчанию jellywatchers)
  --no-systemd               не создавать unit, не запускать сервис и не ждать /api/health

Первичная настройка:
  --listen HOST:PORT         адрес дашборда (по умолчанию 0.0.0.0:8080; HOST: 127.0.0.1 или 0.0.0.0)
  --host HOST                адрес прослушивания (127.0.0.1 или 0.0.0.0)
  --port PORT                порт дашборда (по умолчанию 8080)
  --jellyfin-url URL         адрес Jellyfin (по умолчанию http://127.0.0.1:8096)
  --jellyfin-api-key KEY     API-ключ Jellyfin (можно не задавать и ввести в мастере /setup)
  --jellyfin-public-url URL  публичный адрес Jellyfin для ссылок в браузере (необязательно)

Поведение:
  --force-config             перезаписать существующие config.json, env-файл и unit
  --yes, -y                  не задавать вопросы: обновлять env-файл и unit без спроса.
                             Существующий config.json без --force-config не меняется.
  --dry-run                  только показать план; ничего не менять и не запускать
  -h, --help                 эта справка

После установки сервис запускается, а в конце печатаются адрес мастера /setup
и одноразовый код настройки из терминала. Повторный запуск безопасен: база,
существующий config.json и данные не перезаписываются без подтверждения.
EOF
}

die() {
  echo "Ошибка: $*" >&2
  exit 1
}

warn() {
  echo "Внимание: $*" >&2
}

need_arg() {
  if [ "$#" -lt 2 ]; then
    die "для параметра $1 нужен аргумент (см. --help)"
  fi
}

expand_path() {
  case "$1" in
    "~") printf '%s\n' "$HOME" ;;
    "~/"*) printf '%s/%s\n' "$HOME" "${1#~/}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

parse_listen() {
  local raw="$1"
  case "$raw" in
    *:*) ;;
    *) die "неверный --listen '$raw': ожидается HOST:PORT" ;;
  esac
  LISTEN_HOST="${raw%:*}"
  LISTEN_PORT="${raw##*:}"
}

set_option() {
  local flag="$1" value="$2"
  case "$flag" in
    --dir) TARGET="$value" ;;
    --data-dir) DATA_DIR="$value" ;;
    --config) CONFIG_FILE="$value" ;;
    --unit-dir) UNIT_DIR="$value" ;;
    --service-name) SERVICE_NAME="$value" ;;
    --listen) parse_listen "$value" ;;
    --host) LISTEN_HOST="$value" ;;
    --port) LISTEN_PORT="$value" ;;
    --jellyfin-url) JELLYFIN_URL="$value" ;;
    --jellyfin-api-key) JELLYFIN_API_KEY="$value" ;;
    --jellyfin-public-url) JELLYFIN_PUBLIC_URL="$value" ;;
  esac
}

while [ "$#" -gt 0 ]; do
  flag="$1"
  case "$flag" in
    -h|--help) usage; exit 0 ;;
    --force-config) FORCE_CONFIG=1; shift ;;
    --yes|-y) ASSUME_YES=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --no-systemd) NO_SYSTEMD=1; shift ;;
    --dir|--data-dir|--config|--unit-dir|--service-name|--listen|--host|--port|--jellyfin-url|--jellyfin-api-key|--jellyfin-public-url)
      need_arg "$@"
      set_option "$flag" "$2"
      shift 2
      ;;
    --dir=*|--data-dir=*|--config=*|--unit-dir=*|--service-name=*|--listen=*|--host=*|--port=*|--jellyfin-url=*|--jellyfin-api-key=*|--jellyfin-public-url=*)
      set_option "${flag%%=*}" "${flag#*=}"
      shift
      ;;
    *)
      echo "Ошибка: неизвестный параметр: $flag" >&2
      usage >&2
      exit 2
      ;;
  esac
done

case "$LISTEN_HOST" in
  localhost) LISTEN_HOST="127.0.0.1" ;;
  127.0.0.1|0.0.0.0) ;;
  *) die "недопустимый адрес '$LISTEN_HOST'; используйте 127.0.0.1 или 0.0.0.0 (или --listen HOST:PORT)" ;;
esac
[[ "$LISTEN_PORT" =~ ^[0-9]+$ ]] || die "порт должен быть числом: '$LISTEN_PORT'"
LISTEN_PORT=$((10#$LISTEN_PORT))
if [ "$LISTEN_PORT" -lt 1 ] || [ "$LISTEN_PORT" -gt 65535 ]; then
  die "порт вне диапазона 1..65535: $LISTEN_PORT"
fi
[[ "$SERVICE_NAME" =~ ^[A-Za-z0-9_.-]+$ ]] || die "недопустимое имя сервиса: $SERVICE_NAME"
[[ "$HEALTH_TIMEOUT" =~ ^[0-9]+$ ]] || die "JW_INSTALL_HEALTH_TIMEOUT должен быть числом секунд"

case "$JELLYFIN_URL" in
  http://*|https://*) ;;
  *) die "адрес Jellyfin должен начинаться с http:// или https://" ;;
esac
if [ -n "$JELLYFIN_PUBLIC_URL" ]; then
  case "$JELLYFIN_PUBLIC_URL" in
    http://*|https://*) ;;
    *) die "публичный адрес Jellyfin должен начинаться с http:// или https://" ;;
  esac
fi

# --- Проверки окружения (ничего не меняют) ---------------------------------

if ! command -v python3 >/dev/null 2>&1; then
  die "не найден python3. Установите Python 3 (например: sudo apt install python3)."
fi
PYTHON="$(command -v python3)"
if ! "$PYTHON" -c 'import sqlite3, ssl, json, http.server' >/dev/null 2>&1; then
  die "Python 3 найден, но не хватает встроенных модулей sqlite3/ssl/http.server."
fi

TARGET="$(expand_path "$TARGET")"
DATA_DIR="$(expand_path "$DATA_DIR")"
CONFIG_FILE="$(expand_path "$CONFIG_FILE")"
UNIT_DIR="$(expand_path "$UNIT_DIR")"
TARGET="$("$PYTHON" -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$TARGET")"
DATA_DIR="$("$PYTHON" -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$DATA_DIR")"
CONFIG_FILE="$("$PYTHON" -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$CONFIG_FILE")"
UNIT_DIR="$("$PYTHON" -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$UNIT_DIR")"

[ "$TARGET" != "/" ] || die "нельзя устанавливать код в /"
[ "$DATA_DIR" != "/" ] || die "нельзя использовать / как DATA_DIR"

[ -f "$SRC/run.py" ] && [ -d "$SRC/jellywatchers" ] || die "не найден исходный код рядом с deploy/install.sh"

SAME_CODE_DIR="$("$PYTHON" -c 'import os,sys; print(1 if os.path.realpath(sys.argv[1]) == os.path.realpath(sys.argv[2]) else 0)' "$SRC" "$TARGET")"

if [ ! -e "$TARGET" ]; then
  TARGET_PARENT="$(dirname -- "$TARGET")"
  while [ ! -e "$TARGET_PARENT" ]; do TARGET_PARENT="$(dirname -- "$TARGET_PARENT")"; done
  [ -w "$TARGET_PARENT" ] || die "нет прав на создание каталога кода: $TARGET"
elif [ ! -w "$TARGET" ]; then
  die "нет прав на запись в каталог кода: $TARGET"
fi
DATA_PARENT="$DATA_DIR"
while [ ! -e "$DATA_PARENT" ]; do DATA_PARENT="$(dirname -- "$DATA_PARENT")"; done
[ -w "$DATA_PARENT" ] || die "нет прав на создание/запись DATA_DIR: $DATA_DIR"
DATA_EXISTED=0
[ -d "$DATA_DIR" ] && DATA_EXISTED=1

SERVICE_UNIT="${SERVICE_NAME}.service"
UNIT_FILE="$UNIT_DIR/$SERVICE_UNIT"
CONFIG_JSON="$DATA_DIR/config.json"

if [ "$NO_SYSTEMD" -eq 0 ]; then
  if ! command -v systemctl >/dev/null 2>&1; then
    if [ "$DRY_RUN" -eq 1 ]; then
      warn "systemctl не найден; при реальной установке используйте --no-systemd или установите systemd"
    else
      die "systemctl не найден. Для ручной установки без systemd используйте --no-systemd."
    fi
  elif [ "$DRY_RUN" -eq 0 ] && ! systemctl --user show-environment >/dev/null 2>&1; then
    die "systemd user session недоступна (systemctl --user). Войдите в сеанс пользователя или используйте --no-systemd."
  fi
fi

# --- Содержимое создаваемых файлов -----------------------------------------

CONFIG_JSON_CONTENT="$(JW_JELLYFIN_URL="$JELLYFIN_URL" JW_JELLYFIN_API_KEY="$JELLYFIN_API_KEY" JW_JELLYFIN_PUBLIC_URL="$JELLYFIN_PUBLIC_URL" JW_LISTEN="${LISTEN_HOST}:${LISTEN_PORT}" "$PYTHON" - <<'PY'
import json, os
obj = {"jellyfin_url": os.environ["JW_JELLYFIN_URL"], "listen": os.environ["JW_LISTEN"]}
if os.environ.get("JW_JELLYFIN_API_KEY"):
    obj["jellyfin_api_key"] = os.environ["JW_JELLYFIN_API_KEY"]
if os.environ.get("JW_JELLYFIN_PUBLIC_URL"):
    obj["jellyfin_public_url"] = os.environ["JW_JELLYFIN_PUBLIC_URL"]
print(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True))
PY
)"

ENV_CONTENT="$("$PYTHON" - "$DATA_DIR" <<'PY'
import sys
path = sys.argv[1]
if "'" not in path:
    value = "'" + path + "'"
else:
    value = '"' + path.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`") + '"'
print("# Создано deploy/install.sh. Здесь хранится только каталог данных;")
print("# параметры Jellyfin, адрес и порт — в DATA_DIR/config.json и мастере /setup.")
print("DATA_DIR=" + value)
PY
)"

UNIT_CONTENT="$("$PYTHON" - "$SERVICE_NAME" "$TARGET" "$PYTHON" "$CONFIG_FILE" <<'PY'
import sys
svc, target, python, env_file = sys.argv[1:5]

def q(value):
    if value and all(c.isalnum() or c in "/._-:@+" for c in value):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'

print("[Unit]")
print("Description=JellyWatchersServer — статистика Jellyfin")
print("After=network-online.target jellyfin.service")
print("Wants=network-online.target")
print()
print("[Service]")
print("Type=simple")
print("WorkingDirectory=" + q(target))
print("EnvironmentFile=" + q(env_file))
print("ExecStart=" + q(python) + " " + q(target + "/run.py"))
print("Restart=always")
print("RestartSec=5")
print("SyslogIdentifier=" + svc)
print()
print("[Install]")
print("WantedBy=default.target")
PY
)"

write_bytes() {
  local path="$1" mode="$2" content="$3"
  mkdir -p "$(dirname -- "$path")"
  printf '%s\n' "$content" | "$PYTHON" -c '
import os, sys
path, mode = sys.argv[1], int(sys.argv[2], 8)
data = sys.stdin.buffer.read()
os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
tmp = path + ".tmp." + str(os.getpid())
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
with os.fdopen(fd, "wb") as f:
    f.write(data)
os.chmod(tmp, mode)
os.replace(tmp, path)
' "$path" "$mode"
}

same_content() {
  local path="$1" content="$2"
  [ -f "$path" ] || return 1
  [ "$(cat -- "$path" 2>/dev/null || true)" = "$content" ]
}

# Записывает служебный файл установки (env или unit), обновляя его по правилам
# подтверждения. config.json обрабатывается отдельно и без --force-config не меняется.
write_owned_file() {
  local path="$1" mode="$2" content="$3" label="$4"
  if same_content "$path" "$content"; then
    echo "Без изменений: $label"
    return 0
  fi
  if [ -e "$path" ]; then
    if [ "$FORCE_CONFIG" -ne 1 ]; then
      if [ "$ASSUME_YES" -eq 1 ]; then
        :
      elif [ -t 0 ]; then
        local answer=""
        read -r -p "Обновить $label ($path)? [y/N] " answer || true
        case "$answer" in
          y|Y|yes|YES|д|Д|да|ДА) ;;
          *) echo "Сохранён существующий $label: $path"; return 0 ;;
        esac
      else
        echo "Сохранён существующий $label: $path (обновить: --yes или --force-config)"
        return 0
      fi
    fi
  fi
  write_bytes "$path" "$mode" "$content"
  echo "Записан $label: $path"
}

effective_listen_if_preserved() {
  "$PYTHON" - "$CONFIG_JSON" "${LISTEN_HOST}:${LISTEN_PORT}" <<'PY'
import json, sys
path, fallback = sys.argv[1], sys.argv[2]
try:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    value = data.get("listen") if isinstance(data, dict) else None
    print(value if isinstance(value, str) and value else fallback)
except Exception:
    print(fallback)
PY
}

show_plan() {
  local listen_for_health="$1"
  echo "Режим --dry-run: изменения не вносятся, сервис не запускается."
  if [ "$SAME_CODE_DIR" -eq 1 ]; then
    echo "  код: уже в $TARGET (копирование не требуется)"
  else
    echo "  код: $SRC → $TARGET (run.py, jellywatchers/, deploy/, docs/, README.md, BACKUP.md)"
  fi
  if [ "$DATA_EXISTED" -eq 1 ]; then
    echo "  данные: $DATA_DIR (существующий каталог сохраняется)"
  else
    echo "  данные: создать $DATA_DIR (права 700)"
  fi
  if [ -f "$CONFIG_JSON" ]; then
    if same_content "$CONFIG_JSON" "$CONFIG_JSON_CONTENT"; then
      echo "  config.json: без изменений ($CONFIG_JSON)"
    elif [ "$FORCE_CONFIG" -eq 1 ]; then
      echo "  config.json: перезаписать ($CONFIG_JSON, права 600)"
    else
      echo "  config.json: сохранить существующий ($CONFIG_JSON; перезапись — --force-config)"
    fi
  else
    echo "  config.json: создать $CONFIG_JSON (права 600)"
  fi
  if [ -f "$CONFIG_FILE" ]; then
    if same_content "$CONFIG_FILE" "$ENV_CONTENT"; then
      echo "  env-файл: без изменений ($CONFIG_FILE)"
    elif [ "$FORCE_CONFIG" -eq 1 ] || [ "$ASSUME_YES" -eq 1 ]; then
      echo "  env-файл: обновить ($CONFIG_FILE, права 600)"
    else
      echo "  env-файл: сохранить существующий ($CONFIG_FILE)"
    fi
  else
    echo "  env-файл: создать $CONFIG_FILE (права 600)"
  fi
  if [ "$NO_SYSTEMD" -eq 1 ]; then
    echo "  systemd: пропущен (--no-systemd); unit не создаётся, сервис не запускается"
  else
    if [ -f "$UNIT_FILE" ]; then
      if same_content "$UNIT_FILE" "$UNIT_CONTENT"; then
        echo "  unit: без изменений ($UNIT_FILE)"
      else
        echo "  unit: обновить или сохранить по правилам подтверждения ($UNIT_FILE)"
      fi
    else
      echo "  unit: создать $UNIT_FILE"
    fi
    echo "  запуск: systemctl --user daemon-reload; enable; restart $SERVICE_UNIT"
    echo "  ожидание: http://127.0.0.1:${listen_for_health##*:}/api/health"
    echo "  мастер настройки: http://127.0.0.1:${listen_for_health##*:}/setup (код будет создан или обновлён при установке)"
  fi
  if [ -f "$DATA_DIR/jellywatchers.db" ]; then
    echo "  база: существующая $DATA_DIR/jellywatchers.db сохраняется (не перезаписывается)"
  else
    echo "  база: будет создана при подготовке кода настройки: $DATA_DIR/jellywatchers.db"
  fi
  echo "  мастер: код настройки будет создан/обновлён командой run.py --regenerate-setup-code"
  echo "  мастер настройки: http://127.0.0.1:${listen_for_health##*:}/setup"
}

EFFECTIVE_LISTEN_FOR_PLAN="$(effective_listen_if_preserved)"
if [ "$FORCE_CONFIG" -eq 1 ] || [ ! -f "$CONFIG_JSON" ]; then
  EFFECTIVE_LISTEN_FOR_PLAN="${LISTEN_HOST}:${LISTEN_PORT}"
fi
if [ "$DRY_RUN" -eq 1 ]; then
  show_plan "$EFFECTIVE_LISTEN_FOR_PLAN"
  exit 0
fi

# --- Установка --------------------------------------------------------------

if [ "$DATA_EXISTED" -eq 0 ]; then
  mkdir -p "$DATA_DIR"
  chmod 700 "$DATA_DIR" 2>/dev/null || true
fi

if [ "$SAME_CODE_DIR" -eq 1 ]; then
  echo "Код уже находится в $TARGET — копирование не требуется."
else
  mkdir -p "$TARGET"
  for item in run.py jellywatchers deploy docs README.md BACKUP.md; do
    [ -e "$SRC/$item" ] || continue
    cp -R "$SRC/$item" "$TARGET/"
  done
  if [ -d "$TARGET/jellywatchers" ]; then
    find "$TARGET/jellywatchers" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
    find "$TARGET/jellywatchers" -type f -name '*.py[co]' -delete 2>/dev/null || true
  fi
  echo "Код установлен в $TARGET"
fi

# config.json: существующий файл без явного --force-config не перезаписывается.
if same_content "$CONFIG_JSON" "$CONFIG_JSON_CONTENT"; then
  echo "Без изменений: config.json"
  EFFECTIVE_LISTEN="$(effective_listen_if_preserved)"
elif [ -e "$CONFIG_JSON" ]; then
  overwrite_config=0
  if [ "$FORCE_CONFIG" -eq 1 ]; then
    overwrite_config=1
  elif [ "$ASSUME_YES" -eq 0 ] && [ -t 0 ]; then
    answer=""
    read -r -p "Перезаписать существующий config.json ($CONFIG_JSON)? [y/N] " answer || true
    case "$answer" in
      y|Y|yes|YES|д|Д|да|ДА) overwrite_config=1 ;;
    esac
  fi
  if [ "$overwrite_config" -eq 1 ]; then
    write_bytes "$CONFIG_JSON" 600 "$CONFIG_JSON_CONTENT"
    echo "Перезаписан config.json: $CONFIG_JSON"
    EFFECTIVE_LISTEN="${LISTEN_HOST}:${LISTEN_PORT}"
  else
    echo "Сохранён существующий config.json: $CONFIG_JSON (перезапись: --force-config)"
    EFFECTIVE_LISTEN="$(effective_listen_if_preserved)"
  fi
else
  write_bytes "$CONFIG_JSON" 600 "$CONFIG_JSON_CONTENT"
  echo "Записан config.json: $CONFIG_JSON"
  EFFECTIVE_LISTEN="${LISTEN_HOST}:${LISTEN_PORT}"
fi

write_owned_file "$CONFIG_FILE" 600 "$ENV_CONTENT" "env-файл"

if [ "$NO_SYSTEMD" -eq 0 ]; then
  write_owned_file "$UNIT_FILE" 644 "$UNIT_CONTENT" "systemd unit"
else
  echo "systemd пропущен (--no-systemd): unit не создаётся, сервис не запускается."
fi

EFFECTIVE_HOST="${EFFECTIVE_LISTEN%:*}"
EFFECTIVE_PORT="${EFFECTIVE_LISTEN##*:}"

# --- Подготовка одноразового кода мастера ----------------------------------

run_cli() {
  (
    cd "$TARGET"
    env -u JELLYFIN_API_KEY -u JELLYFIN_URL -u JELLYFIN_PUBLIC_URL -u LISTEN_ADDR \
      -u DASH_USER -u DASH_PASS -u TMDB_API_KEY -u TVDB_API_KEY -u TVDB_PIN \
      DATA_DIR="$DATA_DIR" "$PYTHON" "$TARGET/run.py" "$@"
  )
}

SETUP_OUTPUT=""
CLI_RC=0
SETUP_OUTPUT="$(run_cli --regenerate-setup-code 2>&1)" || CLI_RC=$?
if [ "$CLI_RC" -ne 0 ]; then
  echo "$SETUP_OUTPUT" >&2
  die "не удалось подготовить код мастера настройки (код возврата $CLI_RC)"
fi

SETUP_DONE=0
SETUP_CODE=""
case "$SETUP_OUTPUT" in
  *"Настройка уже завершена"*)
    SETUP_DONE=1
    ;;
  *)
    SETUP_DONE=0
    SETUP_CODE="$(printf '%s\n' "$SETUP_OUTPUT" | sed -n 's/^.*[Оо]дноразовый код: //p' | head -n1)"
    ;;
esac

# --- Запуск systemd и ожидание /api/health ---------------------------------

if [ "$NO_SYSTEMD" -eq 0 ]; then
  if ! systemctl --user daemon-reload; then
    die "не удалось выполнить systemctl --user daemon-reload"
  fi
  if ! systemctl --user enable "$SERVICE_UNIT" >/dev/null 2>&1; then
    warn "не удалось включить автозапуск $SERVICE_UNIT (systemctl --user enable)"
  fi
  if ! systemctl --user restart "$SERVICE_UNIT"; then
    die "не удалось запустить $SERVICE_UNIT (systemctl --user restart)"
  fi
  if command -v loginctl >/dev/null 2>&1; then
    loginctl enable-linger "$USER" >/dev/null 2>&1 || warn "не удалось включить linger для $USER (не критично, если вход в систему остаётся)"
  fi
else
  echo "Сервис не запускался (--no-systemd). Ручной запуск:"
  echo "  set -a; . \"$CONFIG_FILE\"; set +a; $PYTHON \"$TARGET/run.py\""
fi

HEALTH_HOST="$EFFECTIVE_HOST"
if [ "$HEALTH_HOST" = "0.0.0.0" ] || [ -z "$HEALTH_HOST" ] || [ "$HEALTH_HOST" = "::" ]; then
  HEALTH_HOST="127.0.0.1"
fi
HEALTH_URL="http://${HEALTH_HOST}:${EFFECTIVE_PORT}/api/health"

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
if [ -z "$LAN_IP" ]; then
  LAN_IP="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i=1; i<=NF; i++) if ($i == "src") {print $(i+1); exit}}' || true)"
fi

print_summary() {
  echo
  if [ "$SETUP_DONE" -eq 1 ]; then
    echo "Настройка уже завершена."
    echo "Дашборд: http://127.0.0.1:${EFFECTIVE_PORT}/"
    if [ "$EFFECTIVE_HOST" = "0.0.0.0" ] && [ -n "$LAN_IP" ]; then
      echo "Дашборд в локальной сети: http://${LAN_IP}:${EFFECTIVE_PORT}/"
    fi
    echo "$SETUP_OUTPUT"
  else
    echo "Мастер настройки: http://127.0.0.1:${EFFECTIVE_PORT}/setup"
    if [ "$EFFECTIVE_HOST" = "0.0.0.0" ] && [ -n "$LAN_IP" ]; then
      echo "Мастер настройки в локальной сети: http://${LAN_IP}:${EFFECTIVE_PORT}/setup"
    fi
    if [ -n "$SETUP_CODE" ]; then
      echo "Одноразовый код: $SETUP_CODE"
    else
      echo "Не удалось выделить код из ответа run.py --regenerate-setup-code:"
      echo "$SETUP_OUTPUT"
    fi
    echo "Код действует до завершения мастера. Если он утерян:"
    echo "  DATA_DIR=\"$DATA_DIR\" $PYTHON \"$TARGET/run.py\" --regenerate-setup-code"
  fi
  if [ "$NO_SYSTEMD" -eq 1 ]; then
    echo "Сервис не запущен (--no-systemd)."
  else
    echo "Сервис: systemctl --user status $SERVICE_UNIT"
    echo "Журнал:  journalctl --user -u $SERVICE_UNIT -f"
  fi
}

if [ "$NO_SYSTEMD" -eq 1 ]; then
  print_summary
  exit 0
fi

echo "Ожидаем готовность сервиса: $HEALTH_URL (до ${HEALTH_TIMEOUT} с)…"
health_deadline=$((SECONDS + HEALTH_TIMEOUT))
health_ready=0
while [ "$SECONDS" -lt "$health_deadline" ]; do
  if "$PYTHON" - "$HEALTH_URL" >/dev/null 2>&1 <<'PY'
import json, sys, urllib.request
try:
    with urllib.request.urlopen(sys.argv[1], timeout=2) as response:
        data = json.loads(response.read().decode("utf-8"))
    raise SystemExit(0 if isinstance(data, dict) and data.get("ok") is True else 1)
except Exception:
    raise SystemExit(1)
PY
  then
    health_ready=1
    break
  fi
  sleep 1
done

if [ "$health_ready" -ne 1 ]; then
  echo "Ошибка: сервис не ответил на $HEALTH_URL за ${HEALTH_TIMEOUT} с." >&2
  echo "Проверьте журнал: journalctl --user -u $SERVICE_UNIT -n 50 --no-pager" >&2
  print_summary
  exit 1
fi
echo "Сервис отвечает: $HEALTH_URL"
print_summary
