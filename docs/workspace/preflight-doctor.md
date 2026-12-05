# Preflight Doctor Notes

`make preflight` runs `scripts/doctor.sh` before any workspace startup.

Preflight modes:
- `make preflight` is the default local developer gate. It still fails on Node baseline, policy drift, and browser-wrapper/configuration errors; recoverable or degraded Chrome connection states are reported without blocking. Env-contract drift now warns with explicit remediation commands instead of rewriting tracked docs during startup.
- `make preflight` now warns and continues when generated handoff sync fails because a canonical source file is malformed. The warning includes the exact validator failure and points to `make handoff-check` / `make preflight-strict` for the blocking path.
- `make preflight-strict` enables `WORKSPACE_PREFLIGHT_STRICT=1` and fails on handoff-source validation errors and env-contract drift.
- `make env-contract` regenerates `docs/workspace/env-contract.md` directly when you want to refresh the contract without running the full preflight chain.
- `make env-contract-report` regenerates the env-contract inventory, deprecation review, and Vercel review docs intentionally instead of letting startup rewrite them in place.

Handoff validation:
- `make handoff-check` is the canonical blocking validator for `docs/ai/local-status/*.md` and cross-collab `STATUS.md` snapshot shape.
- Default local startup is intentionally runtime-focused: malformed handoff source docs should not stop `make dev` from booting the workspace.
- Use strict mode before handoff/closeout/CI-sensitive work so malformed continuity notes still fail loudly.

Node baseline behavior:
- Required local baseline is Node `24.x`.
- If current `node` is lower than `24`, doctor attempts an in-process auto-switch using `nvm`.
- Doctor reads workspace `/.nvmrc` first (currently `24`) and runs `nvm use --silent <target>`.
- If auto-switch fails or Node is still below `24`, preflight fails with explicit remediation commands.
- `pnpm --version` is bounded by `DOCTOR_COMMAND_TIMEOUT_SECONDS` and kills the
  whole spawned process group if a shim or Corepack child hangs. The default is
  `10` seconds.
- Preflight also wraps the entire doctor phase with
  `WORKSPACE_PREFLIGHT_DOCTOR_TIMEOUT_SECONDS` so `make dev-hybrid` cannot hang
  indefinitely on doctor output capture. The default is `60` seconds.

Manual fallback:
```bash
source ~/.nvm/nvm.sh && nvm use 24
# if 24 is not installed yet:
source ~/.nvm/nvm.sh && nvm install 24
```

Interrupt diagnostics:
- Run `make preflight-diagnostics` to enable opt-in tracing for the full preflight chain.
- Diagnostics logs are written to `.logs/workspace/preflight-diagnostics/<timestamp>-preflight-<pid>.log`.
- The log records:
  - `session_start`
  - `phase_start`
  - `phase_end`
  - `signal_received`
  - `process_snapshot`
  - `exit`
- Each event includes the current script, phase, pid, ppid, pgid, sid, tty, pwd, and parent command.

Intentional interrupt reproduction:
```bash
WORKSPACE_PREFLIGHT_DIAGNOSTICS=1 make preflight &
job_pid=$!
sleep 2
pgid="$(ps -o pgid= -p "$job_pid" | awk '{$1=$1; print}')"
kill -INT "-$pgid"
wait "$job_pid"
```

Reading the log:
- `phase_start` and `phase_end` show which preflight phase was active and the child pid/elapsed time.
- `signal_received` shows which script observed the signal.
- `process_snapshot` is the key section for root cause:
  - it captures the current script pid,
  - the parent pid,
  - every process still attached to the same process group.
- If the snapshot shows `make` or a parent shell/task runner taking the signal first, the interrupt came from outside the repo scripts.
