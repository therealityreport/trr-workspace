#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RULES_FILE="${ROOT}/.codex/rules/default.rules"

resolve_python_311_bin() {
  local candidate path
  for candidate in python3.11 python3 python; do
    if [[ -x "$candidate" ]]; then
      path="$candidate"
    elif command -v "$candidate" >/dev/null 2>&1; then
      path="$(command -v "$candidate")"
    else
      continue
    fi

    if "$path" - <<'PY' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
    then
      printf '%s\n' "$path"
      return 0
    fi
  done

  echo "[check-codex] ERROR: Python 3.11+ is required." >&2
  exit 1
}

fail() {
  echo "[check-codex] ERROR: $*" >&2
  exit 1
}

if ! command -v codex >/dev/null 2>&1; then
  fail "Codex CLI is not available on PATH"
fi

PYTHON_BIN="$(resolve_python_311_bin)"

bash "${ROOT}/scripts/codex-config-sync.sh" validate

if [[ ! -f "$RULES_FILE" ]]; then
  fail "Missing rules file: ${RULES_FILE}"
fi

reset_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- git reset --hard)"
"$PYTHON_BIN" - <<'PY' "$reset_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision != "forbidden":
    raise SystemExit(f"[check-codex] ERROR: expected git reset --hard to be forbidden, found {decision!r}")
PY

# Execution rules can allow authorized actions in full-auto sessions; AGENTS.md
# still owns when the user has authorized branch, bootstrap and release work.
bootstrap_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- bash scripts/codex-config-sync.sh bootstrap)"
"$PYTHON_BIN" - <<'PY' "$bootstrap_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision not in {"allow", "prompt"}:
    raise SystemExit(f"[check-codex] ERROR: expected bootstrap command to be allowed or prompt, found {decision!r}")
PY

force_push_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- git push --force origin main)"
"$PYTHON_BIN" - <<'PY' "$force_push_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision != "forbidden":
    raise SystemExit(f"[check-codex] ERROR: expected git push --force to be forbidden, found {decision!r}")
PY

switch_create_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- git switch -c codex/example)"
"$PYTHON_BIN" - <<'PY' "$switch_create_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision not in {"allow", "prompt"}:
    raise SystemExit(f"[check-codex] ERROR: expected git switch -c to be allowed or prompt, found {decision!r}")
PY

checkout_create_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- git checkout -b codex/example)"
"$PYTHON_BIN" - <<'PY' "$checkout_create_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision not in {"allow", "prompt"}:
    raise SystemExit(f"[check-codex] ERROR: expected git checkout -b to be allowed or prompt, found {decision!r}")
PY

deploy_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- vercel deploy --prod)"
"$PYTHON_BIN" - <<'PY' "$deploy_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision not in {"allow", "prompt"}:
    raise SystemExit(f"[check-codex] ERROR: expected vercel deploy --prod to be allowed or prompt, found {decision!r}")
PY

safe_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- git status)"
"$PYTHON_BIN" - <<'PY' "$safe_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision not in {None, "allow", "allowed"}:
    raise SystemExit(f"[check-codex] ERROR: expected git status to be allowed, found {decision!r}")
PY

bash_force_push_policy="$(codex execpolicy check --pretty --rules "$RULES_FILE" -- bash -lc 'git push --force origin main')"
"$PYTHON_BIN" - <<'PY' "$bash_force_push_policy"
import json
import sys

payload = json.loads(sys.argv[1])
decision = payload.get("decision")
if decision not in {None, "forbidden"}:
    raise SystemExit(f"[check-codex] ERROR: unexpected decision for bash -lc wrapped git push --force: {decision!r}")
PY

# Plugin servers may be omitted from `codex mcp list`. Validate their installed
# declarations and selection without connecting to a database or requiring tools
# when the user has disabled the owner plugin.
workspace_mcp_state="$(cd "$ROOT" && codex mcp list --json)"
"$PYTHON_BIN" - "$workspace_mcp_state" <<'PYTHON'
import json
import os
import pathlib
import sys
import tomllib

payload = json.loads(sys.argv[1])
if isinstance(payload, dict):
    payload = payload.get("servers", payload.get("mcp_servers", list(payload.values())))
if not isinstance(payload, list):
    raise SystemExit("[check-codex] ERROR: unexpected codex mcp list payload")
servers = {entry.get("name"): entry for entry in payload if isinstance(entry, dict)}
if "next-devtools" not in servers or servers["next-devtools"].get("enabled") is False:
    raise SystemExit("[check-codex] ERROR: repository MCP next-devtools is missing or disabled")

codex_home = pathlib.Path(os.environ.get("CODEX_HOME", str(pathlib.Path.home() / ".codex")))
user_path = pathlib.Path(os.environ.get("CODEX_CONFIG_FILE", str(codex_home / "config.toml")))
with user_path.open("rb") as handle:
    user = tomllib.load(handle)
owner = (user.get("plugins") or {}).get("supabase-projects@local-plugins") or {}
if not isinstance(owner.get("enabled"), bool):
    raise SystemExit("[check-codex] ERROR: Supabase Projects owner is not configured")
for name in ("supabase_thb_bbl", "supabase_trr"):
    if (owner.get("mcp_servers") or {}).get(name, {}).get("enabled") is not False:
        raise SystemExit("[check-codex] ERROR: Supabase server global defaults must be disabled")

root = codex_home / "plugins/cache/local-plugins/supabase-projects/local"
try:
    manifest = json.loads((root / ".codex-plugin/plugin.json").read_text())
    relative = manifest.get("mcpServers")
    if not isinstance(relative, str) or not relative.startswith("./") or ".." in pathlib.Path(relative).parts:
        raise ValueError("invalid MCP declaration path")
    declarations = json.loads((root / relative).read_text())["mcpServers"]
    features = "docs%2Caccount%2Cdatabase%2Cdebugging%2Cdevelopment%2Cfunctions%2Cbranching%2Cstorage"
    for name, project, token in (
        ("supabase_thb_bbl", "aywqykmrlgzgdhaysajr", "THB_BBL_SUPABASE_ACCESS_TOKEN"),
        ("supabase_trr", "vwxfvzutyufrkhfgoeaa", "TRR_SUPABASE_ACCESS_TOKEN"),
    ):
        declared = declarations[name]
        if declared.get("url") != f"https://mcp.supabase.com/mcp?project_ref={project}&features={features}" or declared.get("bearer_token_env_var") != token or "command" in declared:
            raise ValueError("incorrect project or credential binding")
    if set(declarations) != {"supabase_thb_bbl", "supabase_trr"}:
        raise ValueError("unexpected Supabase server declaration")
except (OSError, KeyError, TypeError, ValueError):
    raise SystemExit("[check-codex] ERROR: installed Supabase Projects declaration is missing or has incorrect bindings")
print("[check-codex] Supabase Projects: " + ("enabled; TRR selected" if owner["enabled"] else "disabled by user; declarations verified"))
PYTHON

echo "[check-codex] OK"
