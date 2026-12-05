# Auth Posture

Original review: 2026-04-14. Authorization source rechecked: 2026-09-25.

## Current source behavior

The current app DB layer accepts an `isAdmin` boolean passed
into `withAuthTransaction` / `queryWithAuth` (`TRR-APP/apps/web/src/lib/server/postgres.ts`)
and forwards it into the Postgres session variable `app.is_admin`, which RLS
policies read.

Current server-side authorization uses verified email and UID allowlists plus Firebase custom claims. `ADMIN_DISPLAYNAME_ALLOWLIST` is diagnostics-only and does not authorize.
It is a **convention**, not a mechanical guarantee — a caller could pass
`isAdmin: true` from client-derived state, and no code would stop it.

The 2026-04-14 pre-public deferral rationale is historical. Public-launch status and deployment configuration were not rechecked for this note. Keep the caller-supplied `isAdmin` convention under review regardless of launch state.

## Open authorization-hardening proposal

Derive `isAdmin` **inside** `withAuthTransaction` by querying an admins table
against `firebaseUid`, rather than accepting it as a caller-provided parameter.
Remove the `isAdmin` field from `AuthContext`. This converts the load-bearing
convention into a mechanical guarantee.

Tracking: this file. When the work lands, delete this section and update the
"Current source behavior" section to describe the new posture.

## Why documented here

An audit found this as a load-bearing convention. Capturing the deferral in
a doc prevents the decision from becoming silent folklore — without this file,
the same finding would likely surface again in six months with no record of
the pre-public rationale.
