#!/usr/bin/env python3
"""Keep the packaged skill copy identical to the canonical skill source.

`skills/mirrormap/` is the skill that `npx skills add` installs and the one to edit.
`projectmirror/skill_bundle/` is the copy shipped inside the Python package and the native
executable, so `mirrormap setup` can install the skill without network access.

    python scripts/sync_skill_bundle.py           # update the packaged copy
    python scripts/sync_skill_bundle.py --check   # exit 1 if it has drifted (used by tests and CI)
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills" / "mirrormap"
BUNDLE = ROOT / "projectmirror" / "skill_bundle"
PATTERNS = ("SKILL.md", "references/*.md", "scripts/*.py")


def files(base: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for pattern in PATTERNS:
        for path in sorted(base.glob(pattern)):
            if path.is_file() and not path.is_symlink():
                found[path.relative_to(base).as_posix()] = path
    return found


def differences() -> list[str]:
    source, bundle = files(SOURCE), files(BUNDLE)
    problems = [f"missing from bundle: {name}" for name in sorted(set(source) - set(bundle))]
    problems += [f"not in source (stale): {name}" for name in sorted(set(bundle) - set(source))]
    problems += [f"differs: {name}" for name in sorted(set(source) & set(bundle))
                 if source[name].read_bytes() != bundle[name].read_bytes()]
    return problems


def main(argv: list[str]) -> int:
    problems = differences()
    if "--check" in argv:
        for line in problems:
            print(line, file=sys.stderr)
        if problems:
            print("Run: python scripts/sync_skill_bundle.py", file=sys.stderr)
        return 1 if problems else 0
    for name, path in files(BUNDLE).items():
        if name not in files(SOURCE):
            path.unlink()
    for name, path in files(SOURCE).items():
        target = BUNDLE / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    print(f"Bundle updated ({len(problems)} difference(s) fixed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
