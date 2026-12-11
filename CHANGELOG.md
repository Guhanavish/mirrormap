## Unreleased — Relay sync and skill portability

- Add `relay catchup`, `relay start`, `relay doctor` and `relay sessions --with-context`: resolve the session that actually holds notes, merge partial notes with provenance, flag stale notes and workspace drift, and treat git worktrees as one project.
- Inject a sanitized, size-capped, untrusted handoff brief (a fast variant without the journal-integrity check; `relay catchup` verifies) at session start for hook-capable agents (not in `manual` mode); hookless agents use `relay start`/`relay note` with any agent label.
- Continue the same task without retyping the prompt: `catchup` returns a `continuation` block (the user's request verbatim, completed steps in order, request state) and the session-start brief leads with it. `relay note --request` does the same for agents without hooks. **Behaviour change:** `install-hooks` and `setup` now save the user's requests (4,000 characters) and agents' final replies, bounded and redacted, by default; `--no-capture-context` restores metadata-only recording and manual mode never saves them. Existing installs are unchanged until reinstalled; `relay doctor` says so.
- Track the exact place a previous agent stopped: hooks now record the project-relative file and a short command label per tool call (credential files and outside paths are redacted; full commands only with `--capture-context`). `relay catchup` returns `where_it_stopped` (files edited, last actions, unfinished tool calls, last failure, clean end or cut-off), the start-of-session brief shows it even with no notes, and `relay note --stopped-at` records it explicitly for agents without hooks.
- Add `relay timeline` (ordered step-by-step trail of every command, edit, prompt and note across agents), `relay run -- <command>` (records start, end, exit code and duration for agents without hooks; an unfinished command is reported as in flight) and a `step_capture` line in `relay doctor`.
- Log hook failures to a private `hook-issues.log` instead of swallowing them; repair or tolerate store permissions on filesystems that ignore chmod; send earlier reminders until a session has a goal and next step.
- MCP: add `mirrormap_relay_catchup`, `_start` and `_note` (13 tools with `mirrormap_relay_timeline`). Relay tools default to the launch project; audit, report and BOLT still require `MIRRORMAP_ALLOWED_ROOTS`.
- Move the skill to `skills/mirrormap/` (about 25% shorter, long sections moved into `references/`) so `npx skills add` installs about 70 KB instead of the whole repository; add a self-locating `scripts/mirrormap.py` launcher that never installs anything. Audits now skip installed agent config folders.
- Fix SKILL.md frontmatter so strict YAML parsers accept it, with a test.

## Unreleased — Universal Installer preview

- Setup manager with explicit previews, interactive terminal wizard, local agent detection and absolute native runtime hook commands.
- Managed skill installation, repair/update/uninstall and diagnostics; preserve unrelated hooks and existing unowned skills.
- Native executable build workflow and checksum-verifying PowerShell, shell and Node bootstrap scripts. Publication is gated by platform smoke tests and source tests; unsigned preview, no npm registry package.

## Unreleased — MirrorMap BOLT development preview

- Introduce local, versioned project DNA/UI memory, explicit intent locks, reviewed failure records and scope checks.
- Add checkpoint references and comparisons, journey summaries, gap questions, compact project briefs, reviewer consensus and model capability/observation routing.
- Add static dependency and dead-feature candidates, digest-verified completion/regression review, read-only rollback previews and heuristic context firewall.
- Add offline HTML snapshots, optional AES-256-GCM encrypted context review, paired benchmark aggregation and read-only BOLT MCP tools.
- Preserve existing Relay/audit commands and standard-library core. No claim of automated host enforcement, live benchmark savings, fully isolated agent orchestration or runtime correctness.

## Unreleased — Relay Token Efficiency Engine preview

- Default Eco mode and adaptive reminder thresholds; balanced, detailed and manual recording modes.
- Field-level checkpoint deltas with periodic full anchors and legacy history hydration.
- Exact deduplication, relevance-ranked compact recovery, estimated token budgets, checkpoint-bound progressive retrieval, and read-only MCP brief/context tools.
- Local usage estimates and serialized payload comparisons; actual provider tokens and cross-agent savings remain unmeasured.

## Unreleased — persistent project state preview

- Durable event checkpoints, explicit manual save, historical recovery and character-budgeted continuation context.
- Opt-in redacted prompt and final-response excerpts, ancestor context, project memory, reviewed merge candidates and stage suggestions.
- Explicit acknowledgment of interrupted operations, unique temporary configuration files, and digest-linked audit manifests and portable context review.
- Preserve read-only authority, default metadata privacy, and legacy command compatibility; live agent certification remains pending.

## Unreleased — Relay continuity hardening and website

- Fix Cursor `beforeSubmitPrompt` output to avoid unsupported context injection; preserve metadata-only event capture.
- Add read-only `relay field-check` CLI validation for recorded cross-agent lineage, safety, workspace fingerprints, and post-handoff milestones.
- Add regression coverage and documentation distinguishing synthetic events, recorded handoff validity and real-host certification.
- GitHub topic metadata correction and real-host interoperability signoff still require authorized GitHub settings and running installed host apps.

- Add conditional user-prompt hook reminders without retaining the user's input.
- Expand CLI-driven synthetic handoff tests and add live-host field validation instructions.
- Update the hosted website content to include Relay v0.6 and Evidence Intelligence v0.5 development previews.
- Keep v0.4 as the latest official release pending observed real-host handoff tests.

## [0.6.0b1] — MirrorMap Relay (development preview; no official GitHub Release)

### Added
- Opt-in, project-filtered Codex/Claude Code/Cursor hook configuration previews, installs and removals.
- Privacy-preserving SQLite session recorder with Git fingerprints, pending-tool tracking and bounded local event hash chains.
- CLI session list, inspect, verify, structured notes, checkpoint and read-only resume summaries, plus explicit cross-agent session adoption after safety checks.
- Two allowlist-filtered MCP tools for session discovery and checkpoint recovery.
- Agent skill instructions, detailed Relay guide and synthetic interruption, privacy, tamper, installation and MCP regression tests.

### Honest limitations
- Hook support is based on documented lifecycle schemas; not all host versions or crash scenarios are live-tested.
- Skill installation alone does not start recording. User must apply/trust hooks and install the Python CLI separately.
- No hidden model thoughts or transcript recovery, automatic execution, cross-device sync, provenance authentication, or distributed session locks.
- Sessions are local to the OS user and auto-tracking does not guarantee semantic task details unless milestones are recorded.

## [0.4.0] — 2026-11-08 — Evidence Atlas (beta)

### Added
- Automatic read-only collection of **existing JUnit XML** reports, with bounded parsing and SHA-256 provenance.
- Explicitly reviewed testcase-to-acceptance-criterion mappings; missing mappings never become verified evidence.
- Interactive, standalone three-lane graph in `dashboard.html` with search, status filters, zoom, keyboard selection, and evidence details.
- New `projectmirror evidence` command to import reports into an existing audit folder.
- Optional `junit` and `test-map` inputs for the reusable GitHub Action.
- Reproducible JUnit fixture, documentation and regression tests.

### Safety
- No tests executed by the importer or dashboard.
- Mapping revision equality and valid criterion IDs required to promote evidence.
- No remote scripts, telemetry, network dependency or code edits.
- XML DTDs/entities rejected, size and count limits imposed, raw tracebacks excluded.

## [0.3.0] — 2026-11-08 — Route Atlas (beta)

### Added
- Conservative source-only candidate-route discovery for Next.js App/Pages conventions and FastAPI literal route decorators, with evidence locators and explicit uncertainty labels.
- `mirrormap routes` / `python -m projectmirror routes` command for JSON route inventories without executing the project.
- Reusable `action.yml` composite GitHub Action, a PR workflow example, and documentation for read-only CI audit artifacts.
- Automated tests for supported route patterns, false-positive controls, and basic CLI use.

### Limitations
- Route candidates are **not** verified HTTP endpoints and do not prove successful deployments, authentication, or correct behavior.
- The composite action generates reports but does not import test evidence automatically or modify pull requests.
- No hosted dashboard, automatic browser tests, or production-release claims are implied.

# v0.2.0 — Evidence Atlas

- Added guided one-command audits with five clearly scoped modes.
- Added offline HTML reports, local MCP integration, Python SDK, candidate links, drift and PR views.
- Added non-overwriting skill installer, help guides, CI example and distinct MirrorMap brand design.
- Kept the evidence and user approval safety boundaries unchanged.

# Changelog

## [0.5.0b1] — 2026-11-15 — Evidence Intelligence (development preview, not a GitHub Release)

### Added
- Feature evidence passports (source hashes, imported verification records, revision freshness and explicit confidence limits).
- Read-only Unknown Resolution investigations, assumption-debt and per-dimension readiness outputs.
- Explicit specification-conflict declarations and acceptance-criterion collisions, with human-review tasks instead of silent resolution.
- Limited change-impact previews based only on reviewed source links; optional imported behavior-journey steps.
- Non-authorizing approval drafts and SHA-256 audit handoff verification.
- Local fixture-level evaluation metrics, dedicated JSON schema contracts, tests and offline dashboard links to intelligence reports.

### Safety and compatibility
- No application/test execution or code edits; evidence and approval claims remain host-verifiable only.
- An audit now rejects nonempty output directories to prevent accidentally reusing stale evidence. Use a fresh `--out` for each run.
- This is a source branch preview, **not** an official v0.5 GitHub Release. Advanced integrations remain in `docs/ROADMAP_NEXT.md`.


All notable changes are documented here. This project is in early beta; no production-stability guarantee is implied.

## [0.1.0] — 2026-11-08

### Added
- Portable Agent Skills `SKILL.md` with independent intent/implementation/verification maps.
- Dependency-free Python CLI for requirement import, structural repository indexing, evidence-linked comparisons, reports, remediation proposals, Mermaid visualization, and snapshots.
- Explicit read-only audit boundary and documented external approval model.
- Approval receipt **metadata consistency** checker (not an authorization or signature system).
- Portable JSON Schema documents and reviewed example fixtures.
- Regression tests and GitHub Actions Python matrix.
- Accessible project banner, detailed README, contribution/security guidance, and publication checklist.

### Known limitations
- Full semantic mapping and runtime test execution require external tools and reviewed evidence.
- JS/TS scanning uses export heuristics, not a full language parser.
- Structural source indexing is not evidence that a user-visible feature works.
- The CLI never makes changes to the audited project, including after plan approval.
