# Private historical archive restoration (2026-11-29)

The twelve original ZIP archives are preserved in the private-data repository. The core and unified research runners now use scripts/restore_frozen_inputs.py. It checks original artifact metadata, exact ZIP size/SHA-256 and pinned member hashes, rejects unsafe paths and nonempty destinations, and refuses digest mismatches rather than silently replacing inputs. Only the four pinned historical/model input keys are eligible for fallback. Official dated pregame locks still require original run and upload metadata. No historical predictions are rerun automatically.

Verified tests:
- private archive bytes persisted: private workflow 46333194365.
- private checkout restore: 46333408435.
- authenticated private Git blob restore: 46333841055 (all four daily input archives).
- public daily original archive restore: 46333873773 (all four). Private cross-repository secret absent, so cross-repository fallback not tested.
- public CI 46333823463: 98 tests passed.

## One account-side setup remaining
Before the December 25 original history artifact expiration, the repository owner should create a fine-grained GitHub token restricted to ONLY kylewish19/wshl-x-nhl-private-data, with repository Contents read-only (Metadata read-only automatically). Choose an appropriate expiry and rotate as needed. Add it directly to the public model repository's Actions repository secrets as NHL_PRIVATE_ARCHIVE_READ_TOKEN. Do not paste it into chat, git, a config file, or workflow logs. Do not grant write permissions or access to PuckAPI credentials.

Then manually dispatch "Verify daily historical input restore" on main and verify CROSS_REPOSITORY_PRIVATE_FALLBACK_VERIFIED. No live slate required. If token setup is undesirable, consider moving execution to the private repo; that would require a deliberate separate migration of pregame provenance and grading contracts.

Core and shadow workflows no longer auto-execute merely because the workflow YAML changed. Core still starts on explicit dated request file pushes or dispatch; shadow follows successful trusted main core run or explicit dispatch. Source artifact fallback applies only to static historical inputs, never original pregame cutoff metadata. Existing archive integrity scripts and older diagnostic workflows may still require original Actions artifacts. Backup is verified; unattended cross-repository recovery is pending account-side configuration.
