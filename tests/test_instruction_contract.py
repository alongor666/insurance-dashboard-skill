#!/usr/bin/env python3
"""指令契约与仓内引用完整性校验测试。"""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent


class TestInstructionContract(unittest.TestCase):
    def test_skill_frontmatter_present_and_complete(self):
        content = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n", content, flags=re.DOTALL)
        self.assertIsNotNone(match, "SKILL.md 缺少 YAML frontmatter")
        fm = match.group(1)
        self.assertRegex(fm, r"^name:\s+\S+", "frontmatter 缺少 name")
        self.assertRegex(fm, r"(?m)^description:\s+\S+", "frontmatter 缺少 description")

    def test_all_referenced_local_paths_exist(self):
        docs = [REPO_ROOT / "SKILL.md", REPO_ROOT / "README.md"]
        docs.extend(sorted((REPO_ROOT / "references").glob("*.md")))

        pattern = re.compile(r"(?:scripts|references|assets)/[A-Za-z0-9_.\-]+\.(?:py|md|json)")
        missing = []
        for doc in docs:
            text = doc.read_text(encoding="utf-8")
            for rel_path in sorted(set(pattern.findall(text))):
                if not (REPO_ROOT / rel_path).exists():
                    missing.append(f"{doc.relative_to(REPO_ROOT)} -> {rel_path}")

        self.assertEqual(missing, [], f"文档存在失效本地引用: {missing}")

    def test_documented_cli_flags_match_script_help(self):
        gen_help = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "generate_dashboard.py"), "--help"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        for flag in ("--input", "--mode", "--output", "--validate-only"):
            self.assertIn(flag, gen_help)

        multi_help = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "multi_week_analyzer.py"), "--help"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        for flag in ("--output", "--validate-only"):
            self.assertIn(flag, multi_help)

    def test_gitignore_and_github_guide_do_not_conflict_on_csv_privacy(self):
        gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("*.csv", gitignore)
        gh_guide = (REPO_ROOT / "references" / "github-integration.md").read_text(encoding="utf-8")
        self.assertNotIn('git lfs track "*.csv"', gh_guide)
        self.assertNotIn("/mnt/skills/user/", gh_guide)

    def test_themes_json_is_valid(self):
        data = json.loads((REPO_ROOT / "assets" / "themes.json").read_text(encoding="utf-8"))
        self.assertIn("themes", data)
        self.assertIn("chart_palettes", data)
        self.assertIn("mckinsey", data["themes"])
        self.assertIn("apple", data["themes"])


if __name__ == "__main__":
    unittest.main()
