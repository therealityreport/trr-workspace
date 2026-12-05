# MCP Inventory (Workspace)

Reusable MCPs are owned by user-level plugins or user configuration. TRR selects project-specific servers in `.codex/config.toml`, which activates only when this checkout is trusted in the user config. User-level and system-level capabilities remain inherited. Plugin toggles remain user-owned; project configuration must not override the top-level `supabase-projects@local-plugins` enabled flag.

| MCP Server | Config Owner | Invocation Guidance |
|---|---|---|
| `chrome-devtools` | user-global `~/.codex/config.toml` | Browser navigation, inspection, and authenticated web automation. Default is isolated headless; shared/headful are opt-in exceptions. |
| `figma` | user-global `~/.codex/config.toml` | Official Figma cloud design context, screenshots, variables, and code connect. |
| `figma-desktop` | user-global `~/.codex/config.toml` | Local desktop Figma workflows when enabled. |
| `github` | user-global `~/.codex/config.toml` | GitHub metadata and MCP-hosted remote operations with `GITHUB_PAT`. |
| `context7` | user-global `~/.codex/config.toml` | Library and framework documentation lookup for implementation and review flows. |
| `next-devtools` | trusted project-local `.codex/config.toml` | Next.js development diagnostics for the TRR admin app. Start the app with `make dev-hybrid` or `make dev-portless`, then use Next DevTools MCP to discover running Next.js 16 dev servers and query routes, logs, runtime errors, and app metadata. |
| `supabase_trr` | `supabase-projects@local-plugins`; trusted project-local selection | The owner declares the HTTP URL scoped to `vwxfvzutyufrkhfgoeaa` and `TRR_SUPABASE_ACCESS_TOKEN`. TRR selects this server and disables `supabase_thb_bbl`. The user's global plugin toggle gates both servers. |
| TRR Modal operations | `trr-modal-operations` plugin (see `.codex/config.toml`) | Use the live enabled plugin tool list for TRR Modal readiness, logs, and status under `admin-56995` / `trr-backend-jobs`; the checked-in project config does not register a project-local `modal-ops` server. |

Project-scoped custom agents under `.codex/agents/` may declare narrower MCP surfaces for their own runs. Those agent-local overrides do not replace the user-global or project-global MCP inventory; they narrow access for the spawned agent. User-level, system-level, and plugin skills remain inherited by default; TRR does not provide project-local canonical skills and must not suppress unrelated user-owned capabilities.

The Supabase owner declares two separate HTTP servers, `supabase_trr` and `supabase_thb_bbl`, with separate project references and token environment names. Both server defaults are disabled globally. TRR enables only `supabase_trr` through `[plugins."supabase-projects@local-plugins".mcp_servers.supabase_trr]` and explicitly leaves `supabase_thb_bbl` disabled. There is no standalone project `[mcp_servers.supabase]` registration or project-level owner `enabled` setting. `scripts/check-codex.sh` validates the installed declarations and selection without database calls; an intentionally disabled global owner is healthy. Native `codex mcp list` may omit plugin servers, so absence there alone is not an activation failure.

If Supabase MCP returns `MCP error -32600`, run `make supabase-mcp-access`. A `403` means the active TRR token cannot access project `vwxfvzutyufrkhfgoeaa`; replace `TRR_SUPABASE_ACCESS_TOKEN` with a Supabase personal access token from the account or org that can access TRR core, then restart Codex.

For reproducible Security Advisor and Performance Advisor evidence, run `make supabase-advisor-snapshot`. It uses the same repo-local `TRR_SUPABASE_ACCESS_TOKEN` contract and writes dated JSON artifacts plus a redacted manifest under `docs/workspace/supabase-advisor-snapshots/`.
