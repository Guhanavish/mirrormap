#!/usr/bin/env python3
"""Run the MirrorMap engine from any coding agent, whatever its working directory.

    python3 scripts/mirrormap.py relay catchup --project .
    python3 scripts/mirrormap.py --launcher-info        # report which engine was found, run nothing

Takes the same arguments as `python -m projectmirror`. It looks for the engine in this order:
an engine recorded by MirrorMap's own installer, the `projectmirror` package importable by this
interpreter, a `mirrormap` executable on PATH, then a MirrorMap source checkout containing this skill.
Nothing inside the current directory is ever run, so auditing an untrusted project cannot execute its code.
It never installs or downloads anything. Exit status 3 means no engine was found.
Standard library only.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

INSTALL_HELP = """\
MirrorMap engine not found. This skill folder holds instructions and this launcher, not the engine.
Install it with one of:
  python3 -m pip install --upgrade https://github.com/Guhanavish/mirrormap/archive/refs/heads/main.zip
  standalone build (no Python needed): https://github.com/Guhanavish/mirrormap/releases/tag/installer-preview-1
Without the engine you can still follow SKILL.md by hand; label every result as unverified.
"""


def _recorded_engines() -> list[list[str]]:
    """Engines written by `mirrormap setup`. Treated as data: only an absolute path to an executable file runs."""
    try:
        record = json.loads((Path.home() / ".mirrormap" / "installation.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    found = []
    for entry in record.get("entries", []) if isinstance(record, dict) else []:
        engine = entry.get("engine") if isinstance(entry, dict) else None
        if (isinstance(engine, list) and engine and all(isinstance(x, str) for x in engine)
                and Path(engine[0]).is_absolute() and Path(engine[0]).is_file()
                and os.access(engine[0], os.X_OK) and engine not in found):
            found.append(engine)
    return found


# Runs the engine without putting the current directory (the project being audited) on sys.path,
# and without trusting PYTHONPATH: the only import root is the one this launcher chose.
_RUNNER = ("import sys, runpy; sys.path.insert(0, sys.argv[1]); sys.argv = ['projectmirror'] + sys.argv[2:]; "
           "runpy.run_module('projectmirror', run_name='__main__', alter_sys=True)")


def _python_engine(root: Path) -> list[str]:
    return [sys.executable, "-I", "-c", _RUNNER, str(root)]


def _is_mirrormap_checkout(root: Path) -> bool:
    """A real MirrorMap source checkout, not an arbitrary project that happens to have a `projectmirror` folder."""
    try:
        return ((root / "projectmirror" / "__init__.py").is_file()
                and (root / "skills" / "mirrormap" / "SKILL.md").is_file()
                and 'name = "projectmirror-skill"' in (root / "pyproject.toml").read_text(encoding="utf-8"))
    except OSError:
        return False


def _outside_cwd(path: Path) -> bool:
    try:
        return path.resolve() != Path.cwd().resolve() and Path.cwd().resolve() not in path.resolve().parents
    except OSError:
        return False


def candidates() -> list[list[str]]:
    """Engine commands, best first. Anything inside the current directory is never run."""
    found: list[list[str]] = []
    found.extend(_recorded_engines())              # what `mirrormap setup` (and your hooks) already use
    try:
        spec = importlib.util.find_spec("projectmirror")
    except (ImportError, ValueError):
        spec = None
    if spec and spec.origin:
        root = Path(spec.origin).resolve().parent.parent
        if _outside_cwd(root):
            found.append(_python_engine(root))
    os.environ.setdefault("NoDefaultCurrentDirectoryInExePath", "1")   # Windows: do not search the cwd
    exe = shutil.which("mirrormap")
    if exe and _outside_cwd(Path(exe)):
        found.append([exe])
    checkout = Path(__file__).resolve().parents[3]
    if _is_mirrormap_checkout(checkout) and _outside_cwd(checkout):
        found.append(_python_engine(checkout))
    return found


def main(argv: list[str]) -> int:
    options = candidates()
    if argv[:1] == ["--launcher-info"]:
        print(json.dumps({"found": bool(options), "engine": options[0] if options else None,
                          "alternatives": options[1:],
                          "python": sys.executable}, indent=2))
        return 0 if options else 3
    for command in options:
        try:
            return subprocess.run(command + argv).returncode
        except OSError:
            continue          # this candidate could not even start; try the next one
    sys.stderr.write(INSTALL_HELP)
    return 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
