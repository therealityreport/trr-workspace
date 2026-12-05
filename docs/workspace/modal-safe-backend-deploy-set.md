# Modal-Safe Backend Deploy Set

Status: historical source-slice reference. This document does not identify a currently deployable patch.

The 2026-09-25 read-only `scripts/modal-deploy-patch.sh --list` check found no approved Backend diff for this slice. The root checkout also had unrelated edits. Whether the earlier source revision reached Modal remains unverified.

## Historical Slice

- Historical slice: [Backend model and Modal lock runtime slice](../../modal-deploy-slices/backend-model-lock-runtime.md)
- Patch generator: `scripts/modal-deploy-patch.sh`
- This source slice is not an active release candidate until a new nonempty approved diff and exact target environment are confirmed.
- The historical slice listed no SQL, direct-SQL, or Supabase migration changes.

## Read-Only Review Workflow

List the approved files and current dirty-file status:

```bash
scripts/modal-deploy-patch.sh --list
```

The old command would create a patch from current dirty files, which may be empty. Run it only after a new approved source diff exists:

```bash
scripts/modal-deploy-patch.sh --patch /tmp/trr-modal-backend-model-lock-runtime.patch
```

Do not deploy from this historical pointer. Resolve the exact source revision, Modal environment, and deployment state, then prepare a fresh release-specific handoff if work remains.
