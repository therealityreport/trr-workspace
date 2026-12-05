#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEV_SCRIPT="$ROOT/scripts/dev-workspace.sh"
RUNTIME_RECONCILE_CONTRACT="$ROOT/scripts/lib/workspace-runtime-reconcile-contract.sh"
PROFILE_FILE="$ROOT/profiles/default.env"
OUT_FILE="$ROOT/docs/workspace/env-contract.md"

MODE="${1:---generate}"
if [[ "$MODE" != "--generate" && "$MODE" != "--check" ]]; then
  echo "Usage: $0 [--generate|--check]" >&2
  exit 1
fi

mkdir -p "$(dirname "$OUT_FILE")"

extract_var_rows() {
  {
    grep -E '^[A-Z][A-Z0-9_]*="\$\{[A-Z0-9_]+:-[^}]*\}"' "$DEV_SCRIPT" "$RUNTIME_RECONCILE_CONTRACT" \
      | sed -E 's|^[^:]+:||' \
      | sed -E 's/^([A-Z0-9_]+)="\$\{[A-Z0-9_]+:-([^}]*)\}".*/\1\t\2/'
    printf 'TRR_DB_POOL_MINCONN\t\n'
    printf 'TRR_DB_POOL_MAXCONN\t\n'
    printf 'TRR_SOCIAL_PROFILE_DB_POOL_MINCONN\t\n'
    printf 'TRR_SOCIAL_PROFILE_DB_POOL_MAXCONN\t\n'
    printf 'TRR_SOCIAL_CONTROL_DB_POOL_MINCONN\t\n'
    printf 'TRR_SOCIAL_CONTROL_DB_POOL_MAXCONN\t\n'
    printf 'TRR_SOCIAL_PROGRESS_DB_POOL_MINCONN\t\n'
    printf 'TRR_SOCIAL_PROGRESS_DB_POOL_MAXCONN\t\n'
    printf 'TRR_HEALTH_DB_POOL_MINCONN\t\n'
    printf 'TRR_HEALTH_DB_POOL_MAXCONN\t\n'
    printf 'ADMIN_AUTH_EXTERNAL_TIMEOUT_MS\t3000\n'
    printf 'SOCIAL_INSTAGRAM_COMMENTS_PER_POST_CONCURRENCY\t1\n'
    printf 'INSTAGRAM_BROWSER_NETWORK_POLICY_ENABLED\ttrue\n'
    printf 'INSTAGRAM_BROWSER_BLOCK_STATIC_ASSETS\ttrue\n'
    printf 'INSTAGRAM_BROWSER_DISABLE_EXTRA_RESOURCES\ttrue\n'
    printf 'INSTAGRAM_BROWSER_NETWORK_POLICY_REPORT_ONLY\tfalse\n'
    printf 'TRR_DECODO_ENABLED\t0\n'
    printf 'TRR_GETTY_CLOUD_PREFETCH_ENABLED\t1\n'
    printf 'DECODO_PROXY_URL\t\n'
    printf 'WORKSPACE_USE_PORTLESS_URLS\t1\n'
    printf 'TRR_INTERNAL_ADMIN_ALLOW_RAW_SECRET_FALLBACK\t\n'
    printf 'TRR_ADMIN_ALLOW_SERVICE_ROLE\t\n'
    printf 'TRR_INTERNAL_ADMIN_ALLOW_SERVICE_ROLE\t\n'
    printf 'TRR_LEGACY_LOCAL_ADMIN_FALLBACK\t0\n'
    printf 'TRR_REMOTE_DEBUG_LOG_ENABLED\t0\n'
    printf 'REDIS_URL\t\n'
    printf 'OBJECT_STORAGE_ACCESS_KEY_ID\t\n'
    printf 'OBJECT_STORAGE_BUCKET\ttrr-media-prod\n'
    printf 'OBJECT_STORAGE_ENDPOINT_URL\thttps://73204b3e632bd7137a1bd2c867dc8ae8.r2.cloudflarestorage.com\n'
    printf 'OBJECT_STORAGE_PROVIDER\tr2\n'
    printf 'OBJECT_STORAGE_PUBLIC_BASE_URL\thttps://media.thereality.report\n'
    printf 'OBJECT_STORAGE_REGION\tauto\n'
    printf 'OBJECT_STORAGE_SECRET_ACCESS_KEY\t\n'
    printf 'OBJECT_STORAGE_VIDEO_BUCKET\ttrr-video-prod\n'
    printf 'OBJECT_STORAGE_VIDEO_URL_TTL_SECONDS\t3600\n'
  } | awk -F '\t' '!seen[$1]++' | sort
}

visibility_tier() {
  local key="$1"
  case "$key" in
    WORKSPACE_OPEN_BROWSER|WORKSPACE_CLEAN_NEXT_CACHE|WORKSPACE_BROWSER_TAB_SYNC_MODE|WORKSPACE_TRR_JOB_PLANE_MODE|WORKSPACE_TRR_REMOTE_EXECUTOR|WORKSPACE_TRR_MODAL_ENABLED|WORKSPACE_TRR_REMOTE_WORKERS_ENABLED|WORKSPACE_TRR_REMOTE_SOCIAL_WORKERS|WORKSPACE_SUPAVISOR_SESSION_POOL_SIZE|WORKSPACE_ENFORCE_DB_HOLDER_BUDGET|WORKSPACE_BACKEND_AUTO_RESTART|TRR_BACKEND_RELOAD|TRR_ADMIN_ROUTE_CACHE_DISABLED|WORKSPACE_USE_PORTLESS_URLS)
      echo "common"
      ;;
    WORKSPACE_RUNTIME_RECONCILE_ENABLED|WORKSPACE_RUNTIME_DB_AUTO_APPLY_ENABLED|WORKSPACE_RUNTIME_MODAL_AUTO_DEPLOY|WORKSPACE_RUNTIME_EXTERNAL_VERIFY_ENABLED)
      echo "common"
      ;;
    REDIS_URL|SOCIAL_INSTAGRAM_COMMENTS_PER_POST_CONCURRENCY|INSTAGRAM_BROWSER_NETWORK_POLICY_ENABLED|INSTAGRAM_BROWSER_BLOCK_STATIC_ASSETS|INSTAGRAM_BROWSER_DISABLE_EXTRA_RESOURCES|INSTAGRAM_BROWSER_NETWORK_POLICY_REPORT_ONLY)
      echo "advanced"
      ;;
    WORKSPACE_*)
      echo "advanced"
      ;;
    *)
      echo "internal"
      ;;
  esac
}

accepted_values() {
  local key="$1"
  case "$key" in
    WORKSPACE_TRR_APP_POSTGRES_POOL_MAX|WORKSPACE_TRR_APP_POSTGRES_MAX_CONCURRENT_OPERATIONS|WORKSPACE_SUPAVISOR_SESSION_POOL_SIZE)
      echo "integer"
      ;;
    ADMIN_AUTH_EXTERNAL_TIMEOUT_MS)
      echo "integer milliseconds"
      ;;
    SOCIAL_INSTAGRAM_COMMENTS_PER_POST_CONCURRENCY)
      echo 'integer `1` through `8`'
      ;;
    INSTAGRAM_BROWSER_NETWORK_POLICY_ENABLED|INSTAGRAM_BROWSER_BLOCK_STATIC_ASSETS|INSTAGRAM_BROWSER_DISABLE_EXTRA_RESOURCES|INSTAGRAM_BROWSER_NETWORK_POLICY_REPORT_ONLY)
      echo 'boolean (`true`/`false`)'
      ;;
    REDIS_URL)
      echo "Redis connection URL"
      ;;
    OBJECT_STORAGE_ACCESS_KEY_ID|OBJECT_STORAGE_SECRET_ACCESS_KEY)
      echo "secret value; never commit"
      ;;
    OBJECT_STORAGE_BUCKET)
      echo '`trr-media-prod`'
      ;;
    OBJECT_STORAGE_ENDPOINT_URL)
      echo "HTTPS R2 account endpoint"
      ;;
    OBJECT_STORAGE_PROVIDER)
      echo '`r2`'
      ;;
    OBJECT_STORAGE_PUBLIC_BASE_URL)
      echo '`https://media.thereality.report`'
      ;;
    OBJECT_STORAGE_REGION)
      echo '`auto`'
      ;;
    OBJECT_STORAGE_VIDEO_BUCKET)
      echo '`trr-video-prod`'
      ;;
    OBJECT_STORAGE_VIDEO_URL_TTL_SECONDS)
      echo '`3600` seconds'
      ;;
    TRR_DB_POOL_MINCONN|TRR_DB_POOL_MAXCONN|TRR_SOCIAL_PROFILE_DB_POOL_MINCONN|TRR_SOCIAL_PROFILE_DB_POOL_MAXCONN|TRR_SOCIAL_CONTROL_DB_POOL_MINCONN|TRR_SOCIAL_CONTROL_DB_POOL_MAXCONN|TRR_SOCIAL_PROGRESS_DB_POOL_MINCONN|TRR_SOCIAL_PROGRESS_DB_POOL_MAXCONN|TRR_HEALTH_DB_POOL_MINCONN|TRR_HEALTH_DB_POOL_MAXCONN)
      echo "integer"
      ;;
    WORKSPACE_USE_PORTLESS_URLS)
      echo '`1`'
      ;;
    TRR_INTERNAL_ADMIN_ALLOW_RAW_SECRET_FALLBACK|TRR_ADMIN_ALLOW_SERVICE_ROLE|TRR_INTERNAL_ADMIN_ALLOW_SERVICE_ROLE|TRR_LEGACY_LOCAL_ADMIN_FALLBACK|WORKSPACE_ENFORCE_DB_HOLDER_BUDGET)
      echo '`0` or `1`'
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_WORKERS)
      echo '`0` or `1`'
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_DISPATCH_LIMIT|WORKSPACE_TRR_MODAL_SOCIAL_JOB_CONCURRENCY_LIMIT|WORKSPACE_TRR_REMOTE_SOCIAL_POSTS|WORKSPACE_TRR_REMOTE_SOCIAL_COMMENTS|WORKSPACE_TRR_REMOTE_SOCIAL_MEDIA_MIRROR|WORKSPACE_TRR_REMOTE_SOCIAL_COMMENT_MEDIA_MIRROR)
      echo "integer"
      ;;
    WORKSPACE_RUNTIME_DB_MAX_AUTO_APPLY)
      echo "integer"
      ;;
    ADMIN_ENFORCE_HOST|ADMIN_STRICT_HOST_ROUTING)
      echo '`true` or `false`'
      ;;
    *MODE)
      if [[ "$key" == "WORKSPACE_TRR_JOB_PLANE_MODE" ]]; then
        echo '`local` or `remote`'
      else
        echo "string"
      fi
      ;;
    *PORT)
      echo "integer port"
      ;;
    *TIMEOUT*|*INTERVAL*|*WORKERS|*RETRIES|*_SECONDS|*_MAX_TIME)
      echo "integer"
      ;;
    WORKSPACE_OPEN_ADMIN_BROWSER|*ENABLED|*AUTO_RESTART|*FORCE_KILL_PORT_CONFLICTS|*CLEAN_NEXT_CACHE|*OPEN_BROWSER|*RELOAD|*DISABLED|*REQUIRE_REDIS_FOR_MULTI_WORKER|*LONG_JOB_ENFORCE_REMOTE|*STRICT)
      echo '`0` or `1`'
      ;;
    *)
      echo "string"
      ;;
  esac
}

description_for() {
  local key="$1"
  case "$key" in
    WORKSPACE_TRR_APP_POSTGRES_POOL_MAX)
      echo "TRR-APP child-process override for \`POSTGRES_POOL_MAX\`. Default local workspace keeps the app session pool at one holder."
      ;;
    WORKSPACE_TRR_APP_POSTGRES_MAX_CONCURRENT_OPERATIONS)
      echo "TRR-APP child-process override for \`POSTGRES_MAX_CONCURRENT_OPERATIONS\`. Default local workspace keeps direct app SQL concurrency at one operation."
      ;;
    WORKSPACE_SUPAVISOR_SESSION_POOL_SIZE)
      echo "Expected Supavisor session pool size used by local holder-budget warnings and CI contract enforcement."
      ;;
    WORKSPACE_ENFORCE_DB_HOLDER_BUDGET)
      echo "When set to 1, contract checks fail if projected local DB holders exceed the configured Supavisor pool size minus five slots."
      ;;
    TRR_DB_POOL_MINCONN)
      echo "Backend default psycopg2 pool minimum for local workspace runs. Keep conservative when using the Supabase session pooler."
      ;;
    TRR_DB_POOL_MAXCONN)
      echo "Backend default psycopg2 pool maximum for local workspace runs. Default local direct lane uses more headroom than cloud/session; explicit cloud/session profiles keep this conservative."
      ;;
    TRR_SOCIAL_PROFILE_DB_POOL_MINCONN)
      echo "Dedicated TRR-Backend social-profile read pool minimum for local workspace runs."
      ;;
    TRR_SOCIAL_PROFILE_DB_POOL_MAXCONN)
      echo "Dedicated TRR-Backend social-profile read pool maximum for local workspace runs. This local lane may be higher than the general backend pool to keep social admin pages responsive."
      ;;
    TRR_SOCIAL_CONTROL_DB_POOL_MINCONN)
      echo "Minimum Postgres pool connections reserved for social run/finalize/status control-plane reads."
      ;;
    TRR_SOCIAL_CONTROL_DB_POOL_MAXCONN)
      echo "Maximum Postgres pool connections reserved for social run/finalize/status control-plane reads."
      ;;
    TRR_SOCIAL_PROGRESS_DB_POOL_MINCONN)
      echo "Minimum Postgres pool connections reserved for catalog and comments progress polling."
      ;;
    TRR_SOCIAL_PROGRESS_DB_POOL_MAXCONN)
      echo "Maximum Postgres pool connections reserved for catalog and comments progress polling."
      ;;
    TRR_HEALTH_DB_POOL_MINCONN)
      echo "Dedicated TRR-Backend health-check pool minimum for local workspace runs."
      ;;
    TRR_HEALTH_DB_POOL_MAXCONN)
      echo "Dedicated TRR-Backend health-check pool maximum for local workspace runs."
      ;;
    ADMIN_AUTH_EXTERNAL_TIMEOUT_MS)
      echo "Timeout for external auth fallbacks in TRR-APP, including Identity Toolkit lookup and Supabase token shadow verification."
      ;;
    ADMIN_APP_HOSTS)
      echo 'Workspace runtime variable consumed by local launchers. Portless uses `admin.trr.localhost,trr.localhost` for clean browser routing; add legacy hosts only when testing the legacy fallback flag.'
      ;;
    ADMIN_APP_ORIGIN)
      echo 'Workspace runtime variable consumed by local launchers. Portless uses `https://admin.trr.localhost` so admin/browser tooling does not depend on numeric Next.js ports.'
      ;;
    TRR_INTERNAL_ADMIN_ALLOW_RAW_SECRET_FALLBACK)
      echo "Dev-only backend escape hatch that allows raw shared-secret internal admin requests. Leave unset in production."
      ;;
    TRR_ADMIN_ALLOW_SERVICE_ROLE)
      echo "Dev-only backend escape hatch that allows service-role tokens through human-admin routes. Leave unset in production."
      ;;
    TRR_INTERNAL_ADMIN_ALLOW_SERVICE_ROLE)
      echo "Dev-only backend escape hatch that allows service-role tokens through internal-admin routes. Leave unset in production."
      ;;
    TRR_LEGACY_LOCAL_ADMIN_FALLBACK)
      echo "Dev-only app compatibility flag for isolated admin-route debugging. Workspace make targets keep Portless app/admin/API URLs regardless of this flag."
      ;;
    TRR_REMOTE_DEBUG_LOG_ENABLED)
      echo "Hard kill switch for remote /api/debug-log writes. Localhost logging remains admin-gated; remote hosts require this to be explicitly enabled."
      ;;
    SOCIAL_INSTAGRAM_COMMENTS_PER_POST_CONCURRENCY)
      echo "Overlaps per-post Instagram comments fetches while preserving one serialized persistence/progress consumer. Keep at 1 unless running a controlled backfill validation."
      ;;
    INSTAGRAM_BROWSER_NETWORK_POLICY_ENABLED)
      echo "Enable Instagram browser warmup traffic controls before Scrapling browser requests."
      ;;
    INSTAGRAM_BROWSER_BLOCK_STATIC_ASSETS)
      echo "Block known Instagram/Facebook static CDN and ad hosts during browser warmups to reduce proxy traffic."
      ;;
    INSTAGRAM_BROWSER_DISABLE_EXTRA_RESOURCES)
      echo "Disable nonessential browser resources such as images, media, fonts, stylesheets, and beacons during Instagram warmups."
      ;;
    INSTAGRAM_BROWSER_NETWORK_POLICY_REPORT_ONLY)
      echo "Record Instagram network-policy decisions without enforcing blocks. Keep false before broad reruns."
      ;;
    TRR_GETTY_CLOUD_PREFETCH_ENABLED)
      echo "Use durable Getty cloud jobs (default 1). Explicit 0 retains local recovery. See scrapling-transport-migration-guide.md for the API and credential contract."
      ;;
    TRR_DECODO_ENABLED)
      echo "Decodo traffic policy. Defaults to 0 (disabled, credentials and packages retained for recovery); Modal pins 0. Does not disable generic non-Decodo proxies."
      ;;
    DECODO_PROXY_URL)
      echo "Optional explicit Decodo Residential proxy URL for TRR custom scrapers. Prefer the Decodo dashboard-generated endpoint and keep Web Scraping API tokens out of this path."
      ;;
    REDIS_URL)
      echo "Optional Redis connection URL for ephemeral realtime pub/sub, presence/typing, short TTL state, and cross-instance invalidation. Required before enabling multi-worker or multi-instance realtime; do not use for durable job truth."
      ;;
    OBJECT_STORAGE_ACCESS_KEY_ID)
      echo "R2-native bucket-scoped runtime access key ID. Keep redacted and never commit a value."
      ;;
    OBJECT_STORAGE_BUCKET)
      echo "Public application media bucket. Production uses \`trr-media-prod\`."
      ;;
    OBJECT_STORAGE_ENDPOINT_URL)
      echo "TRR Cloudflare R2 account S3-compatible endpoint. Production must use the exact documented account endpoint."
      ;;
    OBJECT_STORAGE_PROVIDER)
      echo "Canonical object-storage provider. Production uses Cloudflare R2."
      ;;
    OBJECT_STORAGE_PUBLIC_BASE_URL)
      echo "Public application media base. Production uses \`https://media.thereality.report\`."
      ;;
    OBJECT_STORAGE_REGION)
      echo "S3-compatible signing region. Cloudflare R2 production uses \`auto\`."
      ;;
    OBJECT_STORAGE_SECRET_ACCESS_KEY)
      echo "R2-native bucket-scoped runtime secret access key. Keep redacted and never commit a value."
      ;;
    OBJECT_STORAGE_VIDEO_BUCKET)
      echo "Private video bucket. Production uses \`trr-video-prod\` and does not expose permanent public video URLs."
      ;;
    OBJECT_STORAGE_VIDEO_URL_TTL_SECONDS)
      echo "Signed private video GET lifetime and maximum upload-presign lifetime. Production uses 3600 seconds."
      ;;
    WORKSPACE_OPEN_BROWSER)
      echo "Enable automatic browser tab sync/open after startup."
      ;;
    WORKSPACE_USE_PORTLESS_URLS)
      echo "Always enabled by the workspace launcher. All TRR workspace make targets publish app, admin, and API URLs through Portless clean local HTTPS routes."
      ;;
    WORKSPACE_BROWSER_TAB_SYNC_MODE)
      echo 'Tab synchronization strategy (`reuse_no_reload`, `reload_first`, `reload_all`).'
      ;;
    WORKSPACE_TRR_JOB_PLANE_MODE)
      echo 'Long-job ownership mode (`local` API-owned or `remote` worker-owned). `make dev-cloud` and `make dev-hybrid` select remote explicitly.'
      ;;
    WORKSPACE_TRR_REMOTE_EXECUTOR)
      echo 'Remote long-job backend (`modal` by default, `legacy_worker` for rollback/debug only).'
      ;;
    WORKSPACE_TRR_MODAL_ENABLED)
      echo "Enable Modal-backed remote dispatch in explicit cloud/hybrid workspace modes."
      ;;
    WORKSPACE_TRR_REMOTE_WORKERS_ENABLED)
      echo "Enable remote background execution in explicit cloud/hybrid workspace modes. When executor is Modal, local claim loops are skipped and Modal-owned dispatch remains active."
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_WORKERS)
      echo "Enable or disable the Modal social lane in the remote execution contract; this is not a worker-count knob."
      ;;
    WORKSPACE_RUNTIME_RECONCILE_ENABLED)
      echo "Enable the startup runtime reconcile phase that checks hosted DB, Modal, and Decodo contracts."
      ;;
    WORKSPACE_RUNTIME_DB_AUTO_APPLY_ENABLED)
      echo "Allow startup to auto-apply a bounded allowlisted Supabase migration suffix."
      ;;
    WORKSPACE_RUNTIME_DB_MAX_AUTO_APPLY)
      echo "Maximum number of allowlisted pending migrations startup may auto-apply."
      ;;
    WORKSPACE_RUNTIME_MODAL_AUTO_DEPLOY)
      echo "Allow startup to auto-apply Modal secrets and redeploy the app when readiness or fingerprint drift is detected."
      ;;
    WORKSPACE_RUNTIME_EXTERNAL_VERIFY_ENABLED)
      echo "Enable verify-only checks for external Decodo contracts."
      ;;
    WORKSPACE_RUNTIME_DECODO_VERIFY_ONLY)
      echo "Keep Decodo credential checks advisory-only during startup."
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_DISPATCH_LIMIT)
      echo "Maximum number of queued social jobs the backend will dispatch per Modal sweep."
      ;;
    WORKSPACE_TRR_MODAL_SOCIAL_JOB_CONCURRENCY_LIMIT)
      echo "Maximum concurrent Modal containers allowed for each social Modal function."
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_POSTS)
      echo "Posts-stage cap used by Modal social dispatch and by legacy local social worker mode."
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_COMMENTS)
      echo "Comments-stage cap used by Modal social dispatch and by legacy local social worker mode."
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_MEDIA_MIRROR)
      echo "Post media mirror stage cap used by Modal social dispatch and by legacy local social worker mode."
      ;;
    WORKSPACE_TRR_REMOTE_SOCIAL_COMMENT_MEDIA_MIRROR)
      echo "Comment media mirror stage cap used by Modal social dispatch and by legacy local social worker mode."
      ;;
    WORKSPACE_BACKEND_AUTO_RESTART)
      echo "Enable the backend process watchdog that restarts TRR-Backend after repeated failed liveness probes or unexpected process exits."
      ;;
    WORKSPACE_BACKEND_HEALTH_BUSY_TIMEOUT_IGNORE)
      echo "When set to 1, active-traffic curl timeouts log warnings but do not trigger backend auto-restarts."
      ;;
    WORKSPACE_BACKEND_HEALTH_BUSY_TIMEOUT_STREAK)
      echo "Advisory busy-timeout streak denominator used in watchdog logs while active-traffic timeout ignore mode is enabled."
      ;;
    TRR_BACKEND_RELOAD)
      echo "Enable backend reload mode (1) instead of non-reload server mode (0)."
      ;;
    TRR_ADMIN_ROUTE_CACHE_DISABLED)
      echo "Disable Next.js in-memory admin route caching during managed local workspace runs."
      ;;
    TRR_BACKEND_WORKERS)
      echo "Number of FastAPI worker processes requested by the backend launcher. Keep at 1 unless Redis-backed realtime is configured."
      ;;
    TRR_BACKEND_REQUIRE_REDIS_FOR_MULTI_WORKER)
      echo "When set to 1, requires REDIS_URL before multi-worker FastAPI can run. Local/dev launchers fall back to one worker; deployed launchers fail fast."
      ;;
    *)
      echo 'Workspace runtime variable consumed by `scripts/dev-workspace.sh`.'
      ;;
  esac
}

used_by() {
  local key="$1"
  case "$key" in
    TRR_DB_POOL_MINCONN|TRR_DB_POOL_MAXCONN|TRR_SOCIAL_PROFILE_DB_POOL_MINCONN|TRR_SOCIAL_PROFILE_DB_POOL_MAXCONN|TRR_SOCIAL_CONTROL_DB_POOL_MINCONN|TRR_SOCIAL_CONTROL_DB_POOL_MAXCONN|TRR_SOCIAL_PROGRESS_DB_POOL_MINCONN|TRR_SOCIAL_PROGRESS_DB_POOL_MAXCONN|TRR_HEALTH_DB_POOL_MINCONN|TRR_HEALTH_DB_POOL_MAXCONN)
      echo '`TRR-Backend/trr_backend/db/pg.py`, `profiles/default.env`'
      ;;
    ADMIN_AUTH_EXTERNAL_TIMEOUT_MS)
      echo '`TRR-APP/apps/web/src/lib/server/auth.ts`, `TRR-APP/apps/web/.env.example`'
      ;;
    ADMIN_APP_HOSTS|ADMIN_APP_ORIGIN)
      echo '`scripts/dev-workspace.sh`, `Makefile`, `TRR-APP/package.json`'
      ;;
    TRR_REMOTE_DEBUG_LOG_ENABLED)
      echo '`TRR-APP/apps/web/src/app/api/debug-log/route.ts`'
      ;;
    SOCIAL_INSTAGRAM_COMMENTS_PER_POST_CONCURRENCY)
      echo '`TRR-Backend/trr_backend/socials/instagram/comments_scrapling/job_runner.py`, `TRR-Backend/.env.example`'
      ;;
    REDIS_URL)
      echo '`TRR-Backend/api/realtime/broker.py`, `TRR-Backend/start-api.sh`, `TRR-Backend/docs/api/run.md`'
      ;;
    OBJECT_STORAGE_ACCESS_KEY_ID|OBJECT_STORAGE_BUCKET|OBJECT_STORAGE_ENDPOINT_URL|OBJECT_STORAGE_PROVIDER|OBJECT_STORAGE_PUBLIC_BASE_URL|OBJECT_STORAGE_REGION|OBJECT_STORAGE_SECRET_ACCESS_KEY|OBJECT_STORAGE_VIDEO_BUCKET|OBJECT_STORAGE_VIDEO_URL_TTL_SECONDS)
      echo '`TRR-Backend/trr_backend/object_storage.py`, `TRR-Backend/docs/deploy/R2-setup.md`, `TRR-Backend/.env.example`'
      ;;
    TRR_BACKEND_WORKERS|TRR_BACKEND_REQUIRE_REDIS_FOR_MULTI_WORKER)
      echo '`scripts/dev-workspace.sh`, `TRR-Backend/start-api.sh`, `TRR-Backend/docs/api/run.md`'
      ;;
    TRR_INTERNAL_ADMIN_ALLOW_RAW_SECRET_FALLBACK|TRR_ADMIN_ALLOW_SERVICE_ROLE|TRR_INTERNAL_ADMIN_ALLOW_SERVICE_ROLE)
      echo '`TRR-Backend/api/auth.py`, `TRR-Backend/.env.example`'
      ;;
    *)
      echo '`scripts/dev-workspace.sh`, `Makefile`'
      ;;
  esac
}

profile_default_for() {
  local key="$1"

  if [[ ! -f "$PROFILE_FILE" ]]; then
    return 1
  fi

  awk -F '=' -v target="$key" '
    /^[[:space:]]*#/ || /^[[:space:]]*$/ { next }
    {
      key = $1
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", key)
      if (key != target) {
        next
      }

      value = substr($0, index($0, "=") + 1)
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
      print value
      exit 0
    }
  ' "$PROFILE_FILE"
}

generate_contract() {
  local out="$1"
  {
    echo "# Workspace Environment Contract"
    echo
    echo 'This file is generated by `scripts/workspace-env-contract.sh`.'
    echo
    echo 'Defaults reflect the effective `make dev` baseline (`PROFILE=local-cloud`) when that profile overrides the raw script fallback.'
    echo
    echo 'Preferred contract: `make dev` is the Modal-capable hybrid baseline: local TRR-APP and TRR-Backend on the direct DB lane, remote workers on the session/pooler lane, and Portless app/admin/API URLs. All workspace `make dev*` launchers publish app/admin/API through Portless; `make dev-local` changes worker ownership only and is not a portful URL mode.'
    echo
    echo 'Route-scoped browser envs for disabled Flashback gameplay are intentionally excluded from the workspace startup contract.'
    echo
    echo "Visibility tiers:"
    echo '- `common`: frequently used day-to-day toggles'
    echo '- `advanced`: less common tuning and troubleshooting controls'
    echo '- `internal`: runtime/plumbing variables usually left at defaults'
    echo
    echo "Related Supabase docs:"
    echo "- Glossary: \`docs/workspace/supabase-glossary.md\`"
    echo "- Capacity/runbook: \`docs/workspace/supabase-capacity-budget.md\` and \`docs/workspace/db-pressure-runbook.md\`"
    echo "- Ownership inventory: \`docs/workspace/env-contract-inventory.md\`"
    echo "- Security-critical env semantics (fail-open vs fail-closed): \`docs/workspace/security-env-contract.md\`"
    echo
    echo "## Decodo Residential Proxy"
    echo
    echo "Decodo traffic and usage polling are disabled by \`TRR_DECODO_ENABLED=0\`. Packages and credentials remain installed for recovery. This is not full retirement or verified replacement parity."
    echo
    echo "Retained recovery configuration: \`DECODO_PROXY_URL\`, or set \`DECODO_USERNAME\`, \`DECODO_PASSWORD\`, and \`DECODO_GATEWAY\`. \`SCRAPER_API_TOKEN\` and the Decodo Web Scraping API are not required for TRR Instagram, Threads, TikTok, SocialBlade, or browser warmup scraping."
    echo
    echo "Use \`cd TRR-Backend && python3 scripts/dev/smoke_decodo_residential_proxy.py --dry-run --json\` for config shape. Live vendor probes are blocked while the policy is disabled; do not enable them during replacement verification."
    echo
    echo "## Runtime DB Application Names"
    echo
    echo "Connection holder snapshots rely on stable non-secret \`application_name\` values."
    echo "Use these defaults unless a task needs a more specific lane label:"
    echo
    echo "| Surface | Env | Default | Notes |"
    echo "|---|---|---|---|"
    echo "| TRR-APP | \`POSTGRES_APPLICATION_NAME\` | \`trr-app:web\` | Must be a label only; URLs, tokens, passwords, and keys fall back to the app default. |"
    echo "| TRR-Backend | \`TRR_DB_APPLICATION_NAME\` | \`trr-backend:<pool>\` | Backend named pools append their lane, such as \`default\`, \`social_profile\`, \`social_control\`, or \`health\`. |"
    echo
    echo "Do not use secret-bearing values as application names. The value appears in"
    echo "\`pg_stat_activity\` and in non-secret health/pressure diagnostics."
    echo
    echo "## Runtime DB URL Lanes"
    echo
    echo "\`make dev\` and \`make dev-hybrid\` keep the local app/backend on the direct DB lane and remote workers on the session/pooler lane. Local-only \`make dev-local\` requires the direct DB lane. Resolver order is: explicit \`TRR_DB_DIRECT_URL\`, validated derived direct URI for project \`vwxfvzutyufrkhfgoeaa\`, fail closed with operator instructions, then session fallback only when explicitly requested with \`WORKSPACE_TRR_DB_LANE=session\`. \`make dev-cloud\` uses the session/pooler lane."
    echo
    echo "| Variable | Lane | Selection rule | Notes |"
    echo "|---|---|---|---|"
    echo "| \`TRR_DB_DIRECT_URL\` | Direct local Postgres | Required explicit source for local app/backend in \`make dev\`, \`make dev-hybrid\`, and \`make dev-local\`, unless a validated direct URI can be derived. | Local-only. Never commit, print, or pass to Modal/Vercel. |"
    echo "| \`TRR_DB_SESSION_URL\` | Supavisor session/local | Preferred session source for \`make dev-cloud\`, remote workers, and hybrid remote surfaces. | Use \`pooler.supabase.com:5432\` for hosted Supabase. |"
    echo "| \`TRR_DB_URL\` | Compatibility session/local | Used when \`TRR_DB_SESSION_URL\` is absent or set only inside a tightly scoped local child-process env for legacy direct-lane compatibility. | Do not globally overwrite this with the direct URL. |"
    echo "| \`TRR_DB_TRANSACTION_URL\` | Supavisor transaction | Used only when \`TRR_DB_RUNTIME_LANE=transaction\` and \`TRR_DB_TRANSACTION_FLIGHT_TEST=1\`. | Use \`pooler.supabase.com:6543\`; route-by-route flight tests only. |"
    echo "| \`TRR_DB_FALLBACK_URL\` | Operator fallback | Used after primary lane candidates or when explicit fallback controls engage. | Keep on session/local unless a separate reviewed test says otherwise. |"
    echo
    echo "## Realtime Redis Lane"
    echo
    echo "The FastAPI realtime broker uses \`REDIS_URL\` when it is set and otherwise falls back to an in-process broker for local single-worker development. Redis owns only ephemeral realtime pub/sub, presence/typing, short TTL state, and cross-instance invalidation signals. Durable jobs, runs, locks, retries, analytics outputs, persisted cache state, and migration history stay in Postgres/Supabase; long-running execution stays in Modal. See \`docs/workspace/backend-runtime-ownership.md\`."
    echo
    echo "Multi-worker or multi-instance FastAPI must set \`REDIS_URL\`. The default workspace guard is \`TRR_BACKEND_REQUIRE_REDIS_FOR_MULTI_WORKER=1\`: local/dev launchers fall back to one worker when Redis is missing, while deployed multi-worker launchers fail fast."
    echo
    echo "## Operator Failure Lanes"
    echo
    echo "When a runtime check fails, classify it by the first concrete lane named in logs, health payloads, or readiness output:"
    echo
    echo "| Lane | Primary signals | Where to verify |"
    echo "|---|---|---|"
    echo "| Direct URL | \`url_lane=direct_url\`, \`source=TRR_DB_DIRECT_URL\`, direct Supabase host, local-only direct lane messages. | Backend startup logs, \`/health\` \`database_lane\`, \`/admin/health/db-pressure\` \`operator_failure_lanes.database\`. |"
    echo "| Pooler URL | \`url_lane=pooler_url\`, \`TRR_DB_SESSION_URL\`, \`TRR_DB_URL\`, \`pooler.supabase.com:5432\`, or session pool sizing warnings. | Backend startup logs, DB pool logs, and \`/admin/health/db-pressure\`. |"
    echo "| Health pool | \`pool_name=health\`, \`pool_lane=health_pool\`, or \`health-probe\` failures. | \`/health\` and \`/admin/health/db-pressure\`. |"
    echo "| Social pools | \`social_profile_pool\`, \`social_control_pool\`, \`social_progress_pool\`, social profile/catalog/control saturation, or named \`trr-backend:social_*\` application names. | \`/admin/health/db-pressure\` and backend social route logs. |"
    echo "| Local fallback | \`url_lane=local_fallback\`, \`TRR_DB_FALLBACK_URL\`, or local Postgres/Supabase status resolution. | Backend startup logs and DB resolution summary. |"
    echo "| Auth | \`401\`, \`403\`, \`AUTH_REQUIRED\`, \`FORBIDDEN\`, missing admin/shared-secret/service-role allowlist flags. | App/admin responses and backend auth logs. |"
    echo "| Modal deployment state | Missing Modal app, secret, function, web endpoint, runtime probe, or social auth probe. | \`cd TRR-Backend && python3.11 scripts/modal/verify_modal_readiness.py\`. |"
    echo
    echo "| Variable | Default | Accepted Values | Used By | Visibility | Notes |"
    echo "|---|---|---|---|---|---|"

    while IFS=$'\t' read -r key default_value; do
      [[ -z "$key" ]] && continue

      effective_default="$default_value"
      if profile_default="$(profile_default_for "$key")"; then
        if [[ -n "$profile_default" ]]; then
          effective_default="$profile_default"
        fi
      fi
      case "$key" in
        ADMIN_APP_HOSTS)
          effective_default="admin.trr.localhost,trr.localhost,localhost,127.0.0.1,[::1]"
          ;;
        ADMIN_APP_ORIGIN)
          effective_default="https://admin.trr.localhost"
          ;;
        WORKSPACE_USE_PORTLESS_URLS)
          effective_default="1"
          ;;
      esac

      printf '| `%s` | `%s` | %s | %s | `%s` | %s |\n' \
        "$key" \
        "$effective_default" \
        "$(accepted_values "$key")" \
        "$(used_by "$key")" \
        "$(visibility_tier "$key")" \
        "$(description_for "$key")"
    done < <(extract_var_rows)
  } > "$out"
}

TMP_FILE="$(mktemp)"
trap 'rm -f "$TMP_FILE"' EXIT

generate_contract "$TMP_FILE"

if [[ "$MODE" == "--generate" ]]; then
  if [[ ! -f "$OUT_FILE" ]] || ! cmp -s "$TMP_FILE" "$OUT_FILE"; then
    mv "$TMP_FILE" "$OUT_FILE"
    echo "[env-contract] Wrote $OUT_FILE"
  else
    echo "[env-contract] No changes ($OUT_FILE is up to date)"
  fi
  exit 0
fi

if [[ ! -f "$OUT_FILE" ]]; then
  echo "[env-contract] ERROR: missing $OUT_FILE" >&2
  echo "[env-contract] Run: make env-contract" >&2
  exit 1
fi

if ! cmp -s "$TMP_FILE" "$OUT_FILE"; then
  echo "[env-contract] ERROR: $OUT_FILE is out of date." >&2
  echo "[env-contract] Run: make env-contract" >&2
  exit 1
fi

echo "[env-contract] OK"
