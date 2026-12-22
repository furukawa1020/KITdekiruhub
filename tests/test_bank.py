from pathlib import Path
from kit.bank import bank
from tests.base import Case


class Catalog(Case):
    def test_filter(self):
        out = self.cli("list", "english", "--find", "Consistent", "--level", "1")
        self.assertIn("warm2", out)
        self.assertNotIn("warm1", out)

    def test_invalid(self):
        path = Path(self.folder) / "x.txt"
        path.write_text("missing", encoding="utf-8")
        with self.assertRaises(ValueError):
            bank([path])
        path.write_text("a|trace|1|2|p|a|h|w\n" * 2, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "重複"):
            bank([path])
