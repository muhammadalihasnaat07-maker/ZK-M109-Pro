import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import bootstrap


class SetupTests(unittest.TestCase):
    def test_versions_and_architectures(self):
        for version in (11, 12, 13, 14):
            self.assertTrue(bootstrap.compatible((3, version), 64, "CPython", False))
        for v, bits, free in [(10, 64, False), (15, 64, False), (12, 32, False), (14, 64, True)]:
            self.assertFalse(bootstrap.compatible((3, v), bits, "CPython", free))

    def environment(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = Path(temp.name) / ".venv"
        env.mkdir()
        (env / "pyvenv.cfg").write_text("old")
        return env

    def test_old_environment_preserved(self):
        folder = self.environment()
        with patch("bootstrap.subprocess.check_call") as create:
            bootstrap.create(folder)
            create.assert_called_once()
        backup = folder.with_name(".venv.previous-1")
        self.assertEqual((backup / "pyvenv.cfg").read_text(), "old")

    def test_rollback(self):
        folder = self.environment()

        def fail(cmd):
            folder.mkdir()
            raise OSError("Could not create environment")

        with patch("bootstrap.subprocess.check_call", side_effect=fail):
            with self.assertRaises(OSError):
                bootstrap.create(folder)
        self.assertEqual((folder / "pyvenv.cfg").read_text(), "old")

    def test_no_reinstall(self):
        with (
            patch("bootstrap.subprocess.call", return_value=0),
            patch("bootstrap.subprocess.check_call") as pip,
        ):
            bootstrap.dependencies()
            pip.assert_not_called()
