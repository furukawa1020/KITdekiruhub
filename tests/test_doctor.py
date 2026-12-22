from pathlib import Path
from tests.base import Case
from kit.cli import build


class Doctor(Case):
    def test_sanity(self):
        self.assertIn("動作確認 OK", self.cli("doctor"))
        self.cli("custom", "--init")
        self.assertIn("個人教材 1問", self.cli("doctor"))

    def test_documentation(self):
        guide = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
        for name in build()._subparsers._group_actions[0].choices:
            with self.subTest(command=name):
                self.assertIn("kit " + name, guide)

    def test_guide_matches_content(self):
        from kit.bank import bank
        from kit.commands.codebook import CASES
        from kit.commands.doctor import checks
        root = Path(__file__).resolve().parents[1]
        guide = (root / "README.md").read_text(encoding="utf-8")
        english = sum(q.subject == "english" for q in bank().values())
        for token in [f"標準教材は{len(bank())}問", f"英語{english}問",
                      f"{len(CASES)}課題、合計{sum(map(len, CASES.values()))}ケース"]:
            self.assertIn(token, guide)
        for path in ("desktop.png", "editor.png", "english.png"):
            self.assertTrue((root / "docs" / path).read_bytes().startswith(b"\x89PNG"))
        self.assertIn(f"英語 {english}問", " ".join(checks()))
