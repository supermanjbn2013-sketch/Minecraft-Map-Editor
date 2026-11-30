import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_mcworld.py"
SPEC = importlib.util.spec_from_file_location("validate_mcworld", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class McworldArchiveTests(unittest.TestCase):
    def make_archive(self, root: Path, entries: dict[str, bytes]) -> Path:
        path = root / "fixture.mcworld"
        with zipfile.ZipFile(path, "w") as archive:
            for name, data in entries.items():
                archive.writestr(name, data)
        return path

    def test_accepts_world_files_at_archive_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_archive(Path(tmp), {
                "level.dat": b"level",
                "db/CURRENT": b"MANIFEST-000001\n",
                "db/MANIFEST-000001": b"manifest",
                "db/000001.ldb": b"records",
            })
            self.assertEqual(MODULE.validate(str(path)), 0)

    def test_rejects_extra_enclosing_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_archive(Path(tmp), {
                "World/level.dat": b"level",
                "World/db/CURRENT": b"MANIFEST-000001\n",
                "World/db/MANIFEST-000001": b"manifest",
            })
            self.assertEqual(MODULE.validate(str(path)), 1)

    def test_rejects_missing_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_archive(Path(tmp), {
                "level.dat": b"level",
                "db/CURRENT": b"MANIFEST-000001\n",
            })
            self.assertEqual(MODULE.validate(str(path)), 1)

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_archive(Path(tmp), {
                "../outside.txt": b"bad",
                "level.dat": b"level",
                "db/CURRENT": b"MANIFEST-000001\n",
                "db/MANIFEST-000001": b"manifest",
            })
            self.assertEqual(MODULE.validate(str(path)), 1)


if __name__ == "__main__":
    unittest.main()
