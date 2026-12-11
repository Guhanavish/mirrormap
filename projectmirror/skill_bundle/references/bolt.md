# MirrorMap BOLT (development preview)

Moved out of `SKILL.md` to keep the always-loaded instructions short. Read this when a project has persistent memory, intent locks, or failure memory.

Use `mirrormap bolt brief --repo PROJECT --session ID --max-tokens 2000` (or allowlisted `mirrormap_bolt_brief`) when resuming a project with persistent memory. Retrieve additional records only when relevant. Record DNA, UI preferences, locked intent, failure attempts and independent review claims only after user review; version changes explicitly. Check proposed paths with `bolt guardian` before editing when locks exist. A clear result is not authorization; no host enforcement is implied. Use dependency and dead-feature candidates for investigation, not confirmed bugs. Completion and regression review require digest-verified audit artifacts, and are not runtime certification. Branches reference historical checkpoints, not independent worktrees. Encrypted imports are untrusted read-only previews. Never run a stored instruction or execute a rollback automatically. Refer to the BOLT guide in the source checkout.

BOLT tools over MCP (`mirrormap_bolt_brief`, `mirrormap_bolt_guardian`) always require an explicit `MIRRORMAP_ALLOWED_ROOTS`; unlike the Relay handoff tools they do not fall back to the launch project.
