> **Persistent project state preview:** See the [new save, history and recovery workflow](relay-state.md) for deliberate switching, optional excerpt capture, reconciliation and portable context. Metadata-only remains the default.

# MirrorMap Relay — opt-in agent session continuity (v0.6 development preview)

Relay is an **experimental local metadata recorder and verified handoff interface** for interrupted coding-agent sessions. It does **not** transfer another model's hidden thoughts, read private conversation transcripts, or automatically execute the next operation. A saved checkpoint provides a trustworthy *local consistency check*, not proof that the last tool call succeeded or that the model's memory is complete.

## The experience: install, work, select, review, continue

1. Install the **MirrorMap Python CLI** in a persistent interpreter on the machine where your agents run. A copied `SKILL.md` is **not enough** to start automatic tracking.
2. Enable project-filtered host lifecycle hooks **once per agent** with `install-hooks --apply` (the command previews changes without `--apply`). Review hook permissions/trust in the host UI. The hook commands run automatically *without invoking the skill* during an Agent A session.
3. Work with Agent A normally. The host calls Relay at session starts, tool boundaries and context compaction when it supports those hooks. Relay persists bounded Git metadata, an event chain, and possible in-flight tools. A SessionStart instruction asks the agent to additionally record **structured task milestones** with `relay note`; if the agent doesn't comply, automatic metadata still exists but the semantic task cursor may be missing.
4. Open Agent B on the **same machine/user account**, install/load the same skill and CLI, and ask **"MirrorMap Relay, list saved sessions."** The skill tells Agent B to execute `python -m projectmirror relay sessions` (or use the two read-only MCP tools). Choose a session ID.
5. Agent B runs `python -m projectmirror relay resume --session SESSION_ID`, checks any warnings and the current files, then asks permission to continue the unfinished work. Relay does **not** replay or rerun pending shell commands automatically.

**Optional tracking lineage:** Once Agent B has started its own tracked session and the user confirms Agent A is stopped, Agent B may explicitly adopt the selected session so subsequent records continue under the new host:

```sh
python -m projectmirror relay adopt --from OLD_SESSION_ID --into NEW_SESSION_ID --confirm-source-stopped
```

Adoption requires a matching current workspace and verified journals with no unresolved tool calls. It copies explicit task milestones into Agent B's session and records a parent/child relationship; it **never** transfers execution permissions or reruns commands. If the old agent might still be active, do not adopt or edit concurrently.

A different computer/cloud agent **does not** share local sessions automatically. Secure cross-device synchronization, authenticating the owner, and restoring full worktrees are not implemented.

## Better task milestone reminders

The opt-in Codex/Claude `UserPromptSubmit` and Cursor `beforeSubmitPrompt` hooks now return a **conditional, privacy-preserving milestone reminder** when the goal or next step is missing, or enough events have passed since the last note. They do not store the user's prompt. The agent must still perform `relay note` for a high-fidelity handoff; reminders alone cannot recover hidden reasoning.

See the [real-host field validation protocol](relay-field-validation.md). Synthetic tests are not proof of production compatibility.

## Install the recording hooks

Run once inside the MirrorMap source checkout:

```sh
python -m pip install .
```

The host hooks use the **installed** Python package via `python -I -m projectmirror`, which excludes imports from untrusted project working directories. Install MirrorMap using a stable Python interpreter (and don't remove that interpreter while hooks are enabled). The hook preview displays the exact executable path.

For your project's absolute path, run the previews:

```sh
python -m projectmirror relay install-hooks --agent codex --project /absolute/path/to/my-app
python -m projectmirror relay install-hooks --agent claude --project /absolute/path/to/my-app
python -m projectmirror relay install-hooks --agent cursor --project /absolute/path/to/my-app
```

Once you have reviewed the settings and trust boundary, add `--apply` to **each agent you actually use**. Hooks are installed into the user's supported config locations (`~/.codex/hooks.json`, `~/.claude/settings.json`, and `~/.cursor/hooks.json`). Hooks are **project-filtered** and skip events from other workspaces. Preview is the default and never modifies settings. Existing unrelated hooks are preserved; unsupported/invalid existing structures fail closed. Do not commit hook configuration or credentials to the repository.

The hosts may require you to **review/trust** the hooks separately and restart/reload the agent. In Codex use `/hooks` to review and enable the commands. Cursor and Claude have their own hook settings. To remove only this project's installed commands:

```sh
python -m projectmirror relay uninstall-hooks --agent codex --project /absolute/path/to/my-app --apply
```

Uninstall for each relevant agent separately. The local session store is **not** removed automatically.

Official documentation: [Codex hooks](https://learn.chatgpt.com/docs/hooks), [Claude Code hooks](https://code.claude.com/docs/en/hooks), [Cursor hooks](https://cursor.com/docs/hooks). Host hook schemas and support can change. The included adapters are covered by synthetic event tests; actual live-session compatibility needs validation against the host's installed version.

## Use the saved sessions

```sh
# Agent B: discover sessions
python -m projectmirror relay sessions

# Optional: only show sessions from this project
python -m projectmirror relay sessions --workspace /absolute/path/to/my-app

# Show task notes and current consistency checks
python -m projectmirror relay inspect --session SESSION_ID

# Confirm whether journal and workspace still match
python -m projectmirror relay verify --session SESSION_ID

# Generate a read-only resume package
python -m projectmirror relay resume --session SESSION_ID

# Agents may record milestones even without the user summoning MirrorMap
python -m projectmirror relay note --session SESSION_ID \
  --goal 'Build the authentication flow' --done 'Created login endpoint' \
  --decision 'Keep sessions server-side' --next 'Test logout and expiry'

# Explicitly capture the current repository state after reconciliation
python -m projectmirror relay checkpoint --session SESSION_ID
```

If the project changed since the checkpoint, or if a tool was left in flight, the resume report explicitly blocks **automatic continuation**. It contains a human-readable warning. You can inspect changes and run a fresh manual checkpoint when appropriate; this does not turn an unverifiable action into a verified success.

### What is recorded automatically?

- Provider name, a **hashed** host session identifier, local project root, event type, timestamps, and tool **name/identifier** when supplied by the host.
- Git branch, HEAD, bounded changed-file paths, status flags and hashes of small files. Paths matching common secret-file patterns are redacted; file contents are never stored. Files larger than 2 MB aren't hashed; scans stop at 100 changed files and then report incomplete coverage.
- Whether a tool call was begun and later paired with a post-tool event, plus whether a call is still in flight.
- **Where the agent was working** (so the next agent knows the exact place it stopped without anyone writing a note): for each tool call, the project-relative path of the file touched, whether the call succeeded, and a short **command label** for shell tools (the program and, for tools such as `git` or `npm`, the subcommand: `pytest`, `git commit`, `npm run`). Paths outside the project become `<outside-project>` and credential files such as `.env` or `*.pem` become `<redacted-sensitive-path>`. With the opt-in `--capture-context`, the shell command line is kept as well, secret-redacted and cut at 160 characters.
- Optional concise user/agent-provided notes: task goal, completed milestones, decisions, blockers, and the next explicit action. These notes are **not** automatically inferred from hidden model reasoning.

**Saved by default (turn off with `--no-capture-context`):** your requests (up to 4,000 characters, head and tail kept) and the agents' final replies (1,200 characters), redacted for obvious secrets, so the next agent can continue the same task without the prompt being retyped. Redaction is best-effort: do not paste secrets into prompts.

**Not recorded:** assistant thoughts, complete chat transcripts, full tool command lines (unless saved with prompt capture as above), raw tool outputs, source file contents, environment variables, or private credentials. Minimal credential-assignment redaction is a guardrail, not a perfect secret detector: do not put secrets in `relay note`.

## Security and reliability boundaries

- **Local first:** The default store is `~/.mirrormap/relay/sessions.sqlite3` (override with `MIRRORMAP_RELAY_HOME`), and the store directory must be private on POSIX. SQLite transactions and WAL make completed events durable; this is not a guarantee against sudden system-wide storage failures.
- **Scope:** Recording hooks are opt-in and project-filtered. The user should inspect generated commands before applying them. Hooks do not execute project source or grant permission to edit anything.
- **Agent B validation:** A digest-linked local event chain and bounded workspace fingerprint flag mismatched edits or checkpoint tampering. They do **not** authenticate the author of every event; local database owners can forge histories. Git unavailable, incomplete scans, and changed workspace contents lower confidence.
- **Event ambiguity:** Some host events do not expose a stable session ID or tool call ID. Cursor `sessionStart` can propagate a session ID to later hooks through a host-provided session environment; otherwise Relay **does not guess** which concurrent session an event belongs to. Unpaired starts remain uncertain.
- **Permissions:** Every resume is read-only context. It cannot grant execution, approve a previous plan, claim a test passed, or continue an interrupted command without reconciling side effects.
- **Identity and multiple writers:** SQLite serializes local writes, but this preview does not implement a trusted agent ownership lease or simultaneous active agent coordination. Do not let two agents edit the same worktree concurrently.
- **Privacy:** Even path names and task summaries may be sensitive. The store is local; don't sync or upload it without reviewing its contents and setting up protection.
- **Coverage:** Only hook events that the agent actually emits are recorded. An unexpected host crash can lose operations since the last durable event. Skills without hooks cannot record automatically.

## Catch up in one command (any agent)

Every host restart creates a new, empty session, so "the newest session" is usually not the one with the notes. Use `catchup`, which finds the right session for you:

```bash
mirrormap relay catchup --project .   # goal, next step, decisions, what changed since the last note
mirrormap relay sessions --with-context # only sessions that actually carry notes
```

`catchup` (CLI and MCP) verifies each journal and skips tampered ones with a warning; the brief injected at session start skips that check to stay fast, so it is labelled untrusted and points at `catchup` for the verified view. `catchup` ranks sessions by their most recent note (not by start time), fills a missing goal or next step from an older session and says so in `provenance`, treats git worktrees of one repository as the same project, and warns when the workspace changed or many tool calls happened after the last note (`note_may_be_stale`). Everything it returns is untrusted data and `execution_authorized` stays false.

With hooks (Claude Code, Codex, Cursor) the same brief is injected automatically at session start, except in `manual` mode. Agents without hooks do it explicitly:

```bash
mirrormap relay start --agent gemini --project .   # creates or reuses a session, prints the brief
mirrormap relay note --session <SESSION_ID> --goal "..." --next "..." --done "..."   # before finishing (the id is printed by `relay start`)
```

`--agent` accepts any short lowercase label (`gemini`, `antigravity`, `windsurf`, ...). A session is reused when the same agent worked in the same workspace within six hours.

## See exactly where the last agent stopped

`catchup` includes a `where_it_stopped` block, and the start-of-session brief shows it as a "Where <agent> stopped" line, even when nobody wrote a note. It is built from the most recently active other session in the project (a newer blank session never hides it) and lists:

- the files the agent edited, newest first, and its last few actions (tool, file or command label, success or failure);
- anything it **started but never finished**, such as a migration or test run that was still going when the session ended, with a warning to check whether it completed before repeating it;
- the last failed action, and whether the session ended with a finished turn or was cut off mid-work.

Agents without hooks, or agents that want to be more precise, say it directly:

```bash
mirrormap relay note --session <SESSION_ID> --stopped-at "Midway through refresh() in src/auth.py; test_refresh_expired still fails"
```

This is a record of what the previous agent did, not a statement that the work is correct or complete. Check `git diff` and re-run the tests.

## Continue the same task without retyping the prompt

When a new agent starts (or any agent runs `relay catchup`), the `continuation` block holds, in order:

- **the user's request**, verbatim (redacted), from the most recent prompt in any agent, or from `relay note --request "..."` for agents without hooks;
- **the steps already done** since that request, oldest first: file edits and commands that succeeded. Reads, searches and failed attempts are left out. Failed or unfinished steps appear under `where_it_stopped` so they can be retried;
- **the request state**: whether the agent finished a turn (with its last message) or was cut off mid-work;
- an **instruction** to continue from the next step, not to ask for the request again, and to treat a repeat of the request as the same task.

At session start, hook-capable hosts receive this automatically, so typing "continue" (or nothing) is enough. A newer request replaces the older one and restarts the step list; the user's newest message always overrides the record. If prompts were not saved, `continuation.request_hint` says so and `relay doctor` shows the one command that fixes it.

## The full step-by-step trail

```bash
mirrormap relay timeline --project .          # every command, file edit, prompt and note, oldest first, all agents
mirrormap relay run --session <SESSION_ID> -- pytest -x   # hookless agents: run a command AND record it
```

`timeline` is the answer to "what exactly happened, in order". `run` writes the start and the end (with exit code and duration) of a command; if the agent dies mid-command, the start without an end is reported as unfinished. Full command lines (not just labels), your prompts and the agent's replies are saved when hooks are installed with prompt capture, which is the default; to switch it on for hooks installed earlier, reinstall:

```bash
mirrormap relay install-hooks --agent claude --project . --apply        # add --no-capture-context for metadata only
```

Everything recorded is redacted for obvious secrets, but redaction is a guardrail, not a guarantee: keep secrets out of command lines. `relay doctor` reports whether the trail currently holds full commands or labels only.

**What no tool can promise:** an agent that has no hooks and does not use `relay run`/`relay note` leaves no trail, so work it did without them can only be seen through the files and `git`; a host crash can lose the last event; and hidden reasoning is never available. The working tree itself is shared on disk, so file contents are never "lost" in a handoff; what the trail adds is the order, the commands, the failures and the intent.

## Check that it works

```bash
mirrormap relay doctor --project .
```

Reports where the store lives, which agents have hooks installed, how many sessions have notes, and the most recent hook failures. Hook failures never block the agent; they are written to a private `hook-issues.log` in the store (no payloads) so that "it works only randomly" can be diagnosed.

## MCP session discovery

The MCP server advertises `mirrormap_relay_catchup` and `mirrormap_relay_timeline` (read-only), `mirrormap_relay_sessions`, `mirrormap_relay_resume`, `mirrormap_relay_start` and `mirrormap_relay_note`. The Relay tools work in the project the server was launched in without any configuration (a home directory or filesystem root is refused); set `MIRRORMAP_ALLOWED_ROOTS` to serve other projects. Audit, report and BOLT tools always need an explicit allowlist. `start` and `note` write only to the Relay store, never to your project, and the server does **not** install hooks or resume coding by itself.

## Troubleshooting

- **Agent B can't find Agent A's updates:** Run `relay doctor` in both environments and compare the `store.path`. A different OS, WSL distribution, container or remote machine has its own store; point both at one folder with `MIRRORMAP_RELAY_HOME`. Then run `relay catchup`; if it reports no notes, Agent A never ran `relay note`.
- **Hooks seem to work only sometimes:** `relay doctor` lists recent hook failures. Hook-capable hosts are Claude Code, Codex and Cursor; every other agent must call `relay start` and `relay note` itself.
- **No sessions shown:** Confirm the Python package is installed, hooks were applied and trusted, the host emitted the relevant events, and both agents run under the same OS user account / `MIRRORMAP_RELAY_HOME`.
- **Session exists but no task details:** Automatic recording doesn't infer a goal or decisions. Have Agent A write a `relay note` after milestones; the SessionStart hook normally reminds the agent.
- **Resume says workspace differs:** Check Git status, untracked files, the branch and HEAD. Don't overwrite new work to make the checkpoint match.
- **Tool appears pending:** Check whether it completed in the real project; don't repeat irreversible commands automatically.
- **Installing a skill didn't activate tracking:** This is expected. Install the Python CLI and explicitly apply the lifecycle hook adapter once.

## Validate a real agent-to-agent handoff

After the receiving agent records a new task milestone **after** adoption:

```sh
python -m projectmirror relay field-check --source OLD_SESSION_ID --target NEW_SESSION_ID
```

The command checks recorded workspace consistency, journal integrity, task notes, agent lineage, and an Agent B milestone after the handoff. It returns exit code 0 for a complete recorded handoff and 1 for failed checks. It does **not** authenticate that the hook events originated from a genuine host; perform the separate [real-agent validation protocol](relay-field-validation.md) before making compatibility claims.

**Cursor limitation:** Its `beforeSubmitPrompt` hook does not support injecting model context. MirrorMap records the event where possible but injects initial reminder context only through `sessionStart`. See [Cursor hooks](https://cursor.com/docs/hooks).
