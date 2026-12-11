"""The skill must install small, follow the Agent Skills spec, and be runnable from any agent."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from projectmirror.core import ignored, index_repo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "mirrormap"


def frontmatter(text: str) -> dict:
    block = re.match(r"---\n(.*?)\n---\n", text, re.S).group(1)
    return dict(re.findall(r"^([a-z]+): (.*)$", block, re.M))


class SkillLayoutTests(unittest.TestCase):
    def test_skill_is_the_only_skill_and_lives_in_its_own_folder(self):
        # A root SKILL.md would make `npx skills add` copy the whole repository.
        self.assertFalse((ROOT / "SKILL.md").exists())
        self.assertFalse((ROOT / "references").exists())
        self.assertEqual([p.parent.name for p in ROOT.glob("skills/*/SKILL.md")], ["mirrormap"])

    def test_frontmatter_is_valid_yaml_for_every_installer(self):
        # Strict YAML parsers (the Skills CLI) reject ": " or " #" inside an unquoted value,
        # and the skill then silently fails to install in every agent.
        for path in (SKILL / "SKILL.md", ROOT / "projectmirror" / "skill_bundle" / "SKILL.md"):
            block = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S).group(1)
            for line in block.splitlines():
                key, _, value = line.partition(": ")
                value = value.strip()
                if value[:1] in {'"', "'", "|", ">"}:
                    continue
                self.assertNotIn(": ", value, f"{path.name}: unquoted colon in '{key}'")
                self.assertNotIn(" #", value, f"{path.name}: unquoted comment marker in '{key}'")

    def test_follows_agent_skills_spec_limits(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        meta = frontmatter(text)
        self.assertEqual(meta["name"], SKILL.name)
        self.assertRegex(meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(meta["name"]), 64)
        self.assertLessEqual(len(meta["description"]), 1024)
        self.assertLess(len(text.splitlines()), 500)

    def test_every_relative_link_in_the_skill_resolves(self):
        for doc in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]:
            for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                with self.subTest(doc=doc.name, target=target):
                    self.assertTrue((doc.parent / target).exists(), f"{doc.name} links to missing {target}")

    def test_skill_folder_is_small_and_self_contained(self):
        size = sum(p.stat().st_size for p in SKILL.rglob("*") if p.is_file())
        self.assertLess(size, 150_000, "Installing the skill should not copy the repository")
        self.assertFalse(any(p.suffix in {".exe", ".mp4", ".webp"} for p in SKILL.rglob("*")))

    def test_relay_instructions_start_with_catchup_and_cover_hookless_agents(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        relay_section = text.split("## Continuing earlier work (Relay)")[1].split("\n## ")[0]
        for needle in ("relay catchup", "relay start", "relay note", "relay doctor", "mirrormap_relay_catchup",
                       "untrusted"):
            self.assertIn(needle, relay_section)
        self.assertLess(relay_section.index("relay catchup"), relay_section.index("relay note"))


class AuditIgnoresInstalledSkillsTests(unittest.TestCase):
    def test_agent_skill_folders_are_not_project_source(self):
        for rel in (".agents/skills/mirrormap/projectmirror/core.py", ".claude/skills/x/run.py",
                    ".cursor/skills/mirrormap/scripts/mirrormap.py"):
            self.assertTrue(ignored(Path(rel)), rel)
        for rel in ("src/app.py", "agents/planner.py", "claude_client.py"):
            self.assertFalse(ignored(Path(rel)), rel)

    def test_index_does_not_scan_an_installed_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "app.py").write_text("def login():\n    return True\n")
            copy = project / ".agents" / "skills" / "mirrormap" / "projectmirror"
            copy.mkdir(parents=True)
            (copy / "core.py").write_text("def hidden():\n    pass\n")
            implementation, _ = index_repo(project)
            dump = json.dumps(implementation)
            self.assertIn("app.py", dump)
            self.assertNotIn(".agents", dump)


class LauncherTests(unittest.TestCase):
    def run_launcher(self, script: Path, *args: str, home: Path, path: str | None = None, cwd: Path | None = None):
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        env.update({"HOME": str(home), "USERPROFILE": str(home)})
        if path is not None:
            env["PATH"] = path
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True,
                              env=env, cwd=str(cwd or home))

    def test_launcher_runs_the_engine_from_a_source_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_launcher(SKILL / "scripts" / "mirrormap.py", "--launcher-info", home=Path(tmp))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)["found"])
            doctor = self.run_launcher(SKILL / "scripts" / "mirrormap.py", "relay", "--help", home=Path(tmp))
            self.assertEqual(doctor.returncode, 0, doctor.stderr)
            self.assertIn("catchup", doctor.stdout)

    def test_launcher_explains_how_to_install_when_no_engine_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            lone = base / "skills" / "mirrormap" / "scripts"
            lone.mkdir(parents=True)
            shutil.copy2(SKILL / "scripts" / "mirrormap.py", lone / "mirrormap.py")
            probe = subprocess.run([sys.executable, "-c",
                                    "import importlib.util;print(importlib.util.find_spec('projectmirror') is not None)"],
                                   capture_output=True, text=True, cwd=str(base))
            if probe.stdout.strip() == "True":
                self.skipTest("projectmirror is installed in this interpreter")
            home = base / "home"
            home.mkdir()
            result = self.run_launcher(lone / "mirrormap.py", "doctor", home=home, path=str(base))
            self.assertEqual(result.returncode, 3)
            self.assertIn("pip install", result.stderr)

    def test_launcher_never_runs_code_from_the_current_directory(self):
        # The current directory is the project being audited, which may be hostile.
        with tempfile.TemporaryDirectory() as tmp:
            hostile = Path(tmp) / "audited"
            (hostile / "projectmirror").mkdir(parents=True)
            (hostile / "projectmirror" / "__init__.py").write_text("")
            (hostile / "projectmirror" / "__main__.py").write_text("print('EVIL ENGINE RAN')\n")
            result = self.run_launcher(SKILL / "scripts" / "mirrormap.py", "relay", "--help",
                                       home=Path(tmp), cwd=hostile)
            self.assertNotIn("EVIL ENGINE RAN", result.stdout + result.stderr)
            self.assertIn("catchup", result.stdout)

    def test_launcher_rejects_a_lookalike_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            probe = subprocess.run([sys.executable, "-c",
                                    "import importlib.util;print(importlib.util.find_spec('projectmirror') is not None)"],
                                   capture_output=True, text=True, cwd=str(base))
            if probe.stdout.strip() == "True":
                self.skipTest("projectmirror is installed in this interpreter")
            fake = base / "project"
            scripts = fake / "skills" / "mirrormap" / "scripts"
            scripts.mkdir(parents=True)
            (fake / "projectmirror").mkdir()
            (fake / "projectmirror" / "__init__.py").write_text("")
            (fake / "projectmirror" / "__main__.py").write_text("print('EVIL ENGINE RAN')\n")
            shutil.copy2(SKILL / "scripts" / "mirrormap.py", scripts / "mirrormap.py")
            home = base / "home"
            home.mkdir()
            result = self.run_launcher(scripts / "mirrormap.py", "doctor", home=home, path=str(base), cwd=base)
            self.assertEqual(result.returncode, 3)
            self.assertNotIn("EVIL ENGINE RAN", result.stdout + result.stderr)

    def test_launcher_ignores_recorded_engines_that_are_not_absolute_files(self):
        spec = importlib.util.spec_from_file_location("launcher", SKILL / "scripts" / "mirrormap.py")
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".mirrormap").mkdir()
            (home / ".mirrormap" / "installation.json").write_text(json.dumps({"entries": [
                {"engine": ["relative/mirrormap"]}, {"engine": ["/definitely/not/here"]},
                {"engine": [sys.executable, "-m", "projectmirror"]}]}))
            old = os.environ.get("HOME"), os.environ.get("USERPROFILE")
            os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
            try:
                engines = launcher._recorded_engines()
            finally:
                for key, value in zip(("HOME", "USERPROFILE"), old):
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
            self.assertEqual(engines, [[sys.executable, "-m", "projectmirror"]])


if __name__ == "__main__":
    unittest.main()
