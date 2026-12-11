# Finding or installing the MirrorMap engine

This skill folder contains instructions and a small launcher, not the engine itself. The engine is the Python package `projectmirror` (or its standalone executable build).

## Launcher

`scripts/mirrormap.py` (relative to this skill) runs the engine for you and takes the same arguments as `python -m projectmirror`:

On Windows replace `python3` with `python` (or `py`).

```bash
python3 scripts/mirrormap.py relay catchup --project .
python3 scripts/mirrormap.py audit /path/to/repo --mode quick
python3 scripts/mirrormap.py --launcher-info      # show which engine it found, run nothing
```

It looks, in order, for: the `projectmirror` package importable by this Python; a `mirrormap` executable on `PATH`; an engine recorded by MirrorMap's own installer in `~/.mirrormap/installation.json`; a source checkout containing this skill. If none exists it exits with status 3 and prints install options. It never installs or downloads anything itself.

## Installation recovery

If the CLI is missing, first check whether the current execution environment has a managed installation in the user's home at `~/.mirrormap/installation.json`. Use its exact engine invocation (absolute native executable or installed Python interpreter) as data, not shell source. Verify it with `installation-doctor`. If a suitable Python is installed, use `python -m projectmirror setup --agent AGENT --project PROJECT` to preview, then apply only after explicit approval. A standalone release is available only after native build verification and publication. Never claim hooks have run just because setup succeeded. If local installation is blocked, explain the environment boundary and offer a skill-only manual audit/continuation brief; do not bypass policies or pretend Relay/BOLT is active.
