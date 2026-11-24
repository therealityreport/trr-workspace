#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
APP_DIR="$ROOT_DIR/TRR-APP"
LOG_DIR="$ROOT_DIR/.logs/workspace"
STATE_DIR="$LOG_DIR/portless-managed"
WEB_SESSION="${TRR_PORTLESS_WEB_SESSION:-trr-portless-web}"
API_SESSION="${TRR_PORTLESS_API_SESSION:-trr-portless-api}"
WORDLE_SESSION="${TRR_PORTLESS_WORDLE_SESSION:-trr-portless-wordle}"
WEB_LOG="$LOG_DIR/portless-web.log"
API_LOG="$LOG_DIR/portless-api.log"
WORDLE_LOG="$LOG_DIR/portless-wordle.log"
READY_TIMEOUT_SECONDS="${TRR_PORTLESS_READY_TIMEOUT_SECONDS:-45}"

# Keep the caller's preferred CLI and Node ahead of the Homebrew fallback.
export PATH="$PATH:/opt/homebrew/bin"

usage() {
  cat <<EOF
Usage: $0 [start|stop|status]

Starts TRR clean local URLs through Portless as separate managed sessions:
  app/admin: $WEB_SESSION
  API:       $API_SESSION
  Wordle:    $WORDLE_SESSION
EOF
}

fail() {
  echo "[dev-portless] ERROR: $*" >&2
  return 2
}

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "[dev-portless] ERROR: required command '$1' was not found." >&2
    exit 127
  fi
}

validate_session_names() {
  local session
  for session in "$WEB_SESSION" "$API_SESSION" "$WORDLE_SESSION"; do
    if ! [[ "$session" =~ ^[A-Za-z0-9_.-]+$ ]]; then
      fail "Invalid screen session name: $session"
      return
    fi
  done
  if [[ "$WEB_SESSION" == "$API_SESSION" || "$WEB_SESSION" == "$WORDLE_SESSION" || "$API_SESSION" == "$WORDLE_SESSION" ]]; then
    fail "Web, API, and Wordle must have distinct screen session names."
  fi
}

screen_ids() {
  local output status=0
  output="$(LC_ALL=C screen -ls 2>&1)" || status=$?
  if [[ "$status" == 0 || "$status" == 1 ]]; then
    case "$output" in
      "No Sockets found in "*) return 0 ;;
      "There is a screen on:"*|"There are screens on:"*) ;;
      *) fail "Could not verify current screen sessions."; return ;;
    esac
  else
    fail "Could not verify current screen sessions."
    return
  fi
  awk '$1 ~ /^[0-9]+[.]/ { print $1 }' <<< "$output"
}

screen_stamp() {
  LC_ALL=C TZ=UTC ps -p "$1" -o lstart= 2>/dev/null
}

owned_screen() {
  local screen_id="$1" record="$STATE_DIR/$1" stamp
  [[ -f "$record" ]] || return 1
  stamp="$(screen_stamp "${screen_id%%.*}")" || return 1
  [[ -n "$stamp" && "$(cat "$record")" == "$(printf '%s\n%s\n' "$ROOT_DIR" "$stamp")" ]]
}

stop_owned_screen() {
  local screen_id="$1" ids attempt
  ids="$(screen_ids)" || return
  if ! grep -Fxq "$screen_id" <<< "$ids"; then
    return 0
  fi
  if ! owned_screen "$screen_id"; then
    fail "Screen session $screen_id is not verified as owned by this checkout. It is still running."
    return
  fi
  # Send SIGINT through the session's terminal so Portless can stop its child
  # and unregister its routes. Quitting Screen alone can leave children alive.
  if ! screen -S "$screen_id" -p 0 -X stuff $'\003'; then
    fail "Could not interrupt the verified screen session $screen_id."
    return
  fi
  for ((attempt = 0; attempt < 50; attempt++)); do
    ids="$(screen_ids)" || return
    if ! grep -Fxq "$screen_id" <<< "$ids"; then
      rm -f -- "$STATE_DIR/$screen_id"
      echo "[dev-portless] Stopped $screen_id"
      return 0
    fi
    sleep 0.1
  done
  fail "Screen session $screen_id has not exited. Review it from its original terminal."
}

stop_sessions() {
  local ids screen_id result=0
  ids="$(screen_ids)" || return
  while IFS= read -r screen_id; do
    case "${screen_id#*.}" in
      "$WEB_SESSION"|"$API_SESSION"|"$WORDLE_SESSION")
        stop_owned_screen "$screen_id" || result=$?
        ;;
    esac
  done <<< "$ids"
  return "$result"
}

portless_status() {
  local ids session screen_id label
  ids="$(screen_ids)" || return
  echo "[dev-portless] Managed sessions:"
  for session in "$WEB_SESSION" "$API_SESSION" "$WORDLE_SESSION"; do
    label=stopped
    while IFS= read -r screen_id; do
      [[ "${screen_id#*.}" == "$session" ]] || continue
      label="occupied by a session without verified ownership"
      if owned_screen "$screen_id"; then
        label=running
      fi
      break
    done <<< "$ids"
    echo "  $session: $label"
  done
  echo
  echo "[dev-portless] Portless routes:"
  portless list
}

read_routes() {
  NO_COLOR=1 FORCE_COLOR=0 python3 "$ROOT_DIR/scripts/lib/portless-managed-routes.py" "$TRR_PORTLESS_BIN" \
    trr.localhost admin.trr.localhost api.trr.localhost wordle.trr.localhost
}

check_conflicts() {
  local routes ids screen_id url
  routes="$(read_routes)" || return
  if [[ -n "$routes" ]]; then
    while IFS=$'\t' read -r url _; do
      echo "[dev-portless] Occupied route: $url" >&2
    done <<< "$routes"
    fail "Use make portless-status to identify the owner. Stop it through its launcher before starting TRR."
    return
  fi
  ids="$(screen_ids)" || return
  while IFS= read -r screen_id; do
    case "${screen_id#*.}" in
      "$WEB_SESSION"|"$API_SESSION"|"$WORDLE_SESSION")
        fail "Screen session $screen_id already exists. Stop it through its launcher before starting TRR."
        return
        ;;
    esac
  done <<< "$ids"
}

check_next_lock() {
  local lock_file="$APP_DIR/apps/web/.next/dev/lock" holders status=0
  [[ -e "$lock_file" ]] || return 0
  require_command lsof
  holders="$(lsof -t "$lock_file" 2>&1)" || status=$?
  if (( status == 1 )) && [[ -z "$holders" ]]; then
    # Next.js owns lock recovery. Leave the lock file in place.
    return 0
  fi
  fail "Could not verify that the Next.js dev lock is idle. Check the existing dev server with lsof."
}

launch_session() {
  local session="$1" role="$2" log_file="$3" pid screen_id stamp ids
  : >> "$log_file"
  # -DmS runs detached without forking. The launch PID is also the screen socket PID.
  screen -c /dev/null -DmS "$session" /bin/bash -lc '
    set -euo pipefail
    export PATH="$1" TRR_PORTLESS_BIN="$2"
    source "$3/scripts/lib/node-baseline.sh"
    cd "$3/TRR-APP"
    case "$4" in
      api) trr_pnpm "$PWD" run api:portless ;;
      web) trr_pnpm "$PWD" run dev:portless ;;
      wordle)
        PORTLESS_WILDCARD=1 "$TRR_PORTLESS_BIN" wordle.trr --app-port 5173 -- /bin/bash -c '\''
          set -euo pipefail
          source "$1/scripts/lib/node-baseline.sh"
          trr_pnpm "$PWD" -C apps/vue-wordle run dev
        '\'' bash "$3"
        ;;
    esac 2>&1 | tee -a "$5"
  ' bash "$PATH" "$TRR_PORTLESS_BIN" "$ROOT_DIR" "$role" "$log_file" </dev/null >/dev/null 2>&1 &
  pid=$!
  screen_id="$pid.$session"
  local attempt
  for ((attempt = 0; attempt < 20; attempt++)); do
    ids="$(screen_ids)" || return
    if grep -Fxq "$screen_id" <<< "$ids"; then
      stamp="$(screen_stamp "$pid")" || return
      [[ -n "$stamp" ]] || return 1
      (umask 077; printf '%s\n%s\n' "$ROOT_DIR" "$stamp" > "$STATE_DIR/$screen_id") || return
      STARTED_SCREEN_IDS+=("$screen_id")
      printf '[dev-portless] Started %s\n[dev-portless]   log: %s\n' "$screen_id" "$log_file"
      return 0
    fi
    sleep 0.1
  done
  fail "Could not verify the newly started $session screen session. Check $log_file."
}

route_belongs_to_screen() {
  local pid="$1" screen_id="$2" parent
  owned_screen "$screen_id" || return 1
  while (( pid > 1 )); do
    if [[ "$pid" == "${screen_id%%.*}" ]]; then
      return 0
    fi
    parent="$(ps -p "$pid" -o ppid= 2>/dev/null)" || return 1
    [[ "$parent" =~ ^[[:space:]]*([0-9]+)[[:space:]]*$ ]] || return 1
    parent="${BASH_REMATCH[1]}"
    [[ "$parent" != "$pid" ]] || return 1
    pid="$parent"
  done
  return 1
}

wait_for_routes() {
  local deadline=$((SECONDS + READY_TIMEOUT_SECONDS))
  local routes url pid count index
  while (( SECONDS < deadline )); do
    routes="$(read_routes)" || return
    count=0
    while IFS=$'\t' read -r url pid; do
      case "$url" in
        "") continue ;;
        https://api.trr.localhost) index=0 ;;
        https://trr.localhost) index=1 ;;
        https://wordle.trr.localhost) index=2 ;;
        *) fail "Unexpected route during startup: $url"; return ;;
      esac
      if ! route_belongs_to_screen "$pid" "${STARTED_SCREEN_IDS[index]}"; then
        fail "Route $url is not owned by its newly started session."
        return
      fi
      count=$((count + 1))
    done <<< "$routes"
    if (( count == 3 )); then
      return 0
    fi
    sleep 1
  done
  return 1
}

cleanup_failed_start() {
  local screen_id
  [[ -n "${STARTED_SCREEN_IDS[0]:-}" ]] || return 0
  for screen_id in "${STARTED_SCREEN_IDS[@]}"; do
    stop_owned_screen "$screen_id" || true
  done
}

start_sessions() {
  if [[ -n "${PORTLESS_PORT:-}" && "$PORTLESS_PORT" != "443" ]]; then
    fail "PORTLESS_PORT=$PORTLESS_PORT would publish numbered TRR URLs. Unset PORTLESS_PORT before starting."
    return
  fi
  require_command portless
  require_command python3
  source "$ROOT_DIR/scripts/lib/node-baseline.sh"
  trr_ensure_node_baseline_or_exit "dev-portless" "$APP_DIR"
  TRR_PORTLESS_BIN="$(type -P portless)"
  if [[ "$TRR_PORTLESS_BIN" != /* ]]; then
    fail "Portless must resolve to an absolute executable path."
    return
  fi
  "$TRR_PORTLESS_BIN" --version >/dev/null
  export TRR_PORTLESS_BIN

  check_conflicts
  check_next_lock
  echo "[dev-portless] Checking Portless wildcard routing..."
  PORTLESS_REPAIR_ALLOW_NO_ACTIVE_ROUTES=1 bash "$ROOT_DIR/scripts/portless-repair.sh"
  # The router may have exposed routes in a different registry after startup.
  check_conflicts

  mkdir -p "$STATE_DIR"
  node "$APP_DIR/scripts/portless-banner.mjs"

  STARTED_SCREEN_IDS=()
  trap cleanup_failed_start EXIT
  launch_session "$API_SESSION" api "$API_LOG"
  launch_session "$WEB_SESSION" web "$WEB_LOG"
  launch_session "$WORDLE_SESSION" wordle "$WORDLE_LOG"

  if ! wait_for_routes; then
    echo "[dev-portless] Routes did not become ready. Check $API_LOG, $WEB_LOG, and $WORDLE_LOG." >&2
    exit 1
  fi
  trap - EXIT

  cat <<EOF

[dev-portless] Clean TRR URLs are managed in separate sessions:
  Admin: https://admin.trr.localhost
  App:   https://trr.localhost
  API:   https://api.trr.localhost/health/live
  Wordle: https://wordle.trr.localhost

[dev-portless] Stop:
  $0 stop
EOF
}

case "${1:-start}" in
  start)
    require_command screen
    validate_session_names
    start_sessions
    ;;
  stop|--stop)
    require_command screen
    validate_session_names
    stop_sessions
    ;;
  status|--status)
    require_command portless
    require_command screen
    validate_session_names
    portless_status
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac
