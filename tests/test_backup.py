import os
from unittest.mock import patch
from kit.db import home
from tests.base import Case


class Backup(Case):
    def test_roundtrip(self):
        archive, dest = home() / "save.db", home() / "restored"
        self.cli("target", "研究室")
        self.cli("backup", str(archive))
        self.cli("backup", str(archive), code=1)
        self.cli("backup", str(archive), "--restore-to", str(dest))
        self.cli("backup", str(archive), "--restore-to", str(dest), code=1)
        with patch.dict(os.environ, KIT_HOME=str(dest)):
            self.assertIn("研究室", self.cli("target"))
        archive.write_bytes(b"bad data")
        self.cli("backup", str(archive), "--restore-to", str(dest)+"2", code=1)
