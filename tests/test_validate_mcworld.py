import importlib.util
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_mcworld.py"
SPEC = importlib.util.spec_from_file_location("validate_mcworld", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class McworldArchiveTests(unittest.TestCase):
    def test_rejects_embedded_null_in_archive_path(self):
        self.assertTrue(MODULE.is_unsafe_archive_path("db/bad\x00name"))

    def test_rejects_backslash_parent_traversal(self):
        self.assertTrue(MODULE.is_unsafe_archive_path(r"..\outside.txt"))

    def test_accepts_normal_nested_world_path(self):
        self.assertFalse(MODULE.is_unsafe_archive_path("db/000001.ldb"))

    def test_rejects_backslashes_and_drive_prefixes(self):
        self.assertTrue(MODULE.is_unsafe_archive_path(r"db\\file"))
        self.assertTrue(MODULE.is_unsafe_archive_path("C:/outside.txt"))

    def test_rejects_windows_ambiguous_path_components(self):
        self.assertTrue(MODULE.is_unsafe_archive_path("db/name."))
        self.assertTrue(MODULE.is_unsafe_archive_path("db/name "))
        self.assertTrue(MODULE.is_unsafe_archive_path("db//name"))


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

    def test_rejects_windows_drive_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_archive(Path(tmp), {
                "C:/outside.txt": b"bad",
                "level.dat": b"level",
                "db/CURRENT": b"MANIFEST-000001\\n",
                "db/MANIFEST-000001": b"manifest",
            })
            self.assertEqual(MODULE.validate(str(path)), 1)

    def test_rejects_backslash_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_archive(Path(tmp), {
                "..\\\\outside.txt": b"bad",
                "level.dat": b"level",
                "db/CURRENT": b"MANIFEST-000001\\n",
                "db/MANIFEST-000001": b"manifest",
            })
            self.assertEqual(MODULE.validate(str(path)), 1)

    def test_rejects_encrypted_entries_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_archive(Path(tmp), {
                "level.dat": b"level",
                "db/CURRENT": b"MANIFEST-000001\\n",
                "db/MANIFEST-000001": b"manifest",
            })
            data = bytearray(path.read_bytes())
            # Set general-purpose bit 0 in both local-file and central-directory headers.
            for signature, flag_offset in ((bytes.fromhex("504b0304"), 6), (bytes.fromhex("504b0102"), 8)):
                cursor = 0
                while True:
                    index = data.find(signature, cursor)
                    if index < 0:
                        break
                    flags = int.from_bytes(data[index + flag_offset:index + flag_offset + 2], "little")
                    data[index + flag_offset:index + flag_offset + 2] = (flags | 1).to_bytes(2, "little")
                    cursor = index + len(signature)
            path.write_bytes(data)
            self.assertEqual(MODULE.validate(str(path)), 1)

    def test_rejects_symbolic_link_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.mcworld"
            with zipfile.ZipFile(path, "w") as archive:
                for name, data in {
                    "level.dat": b"level",
                    "db/CURRENT": b"MANIFEST-000001\\n",
                    "db/MANIFEST-000001": b"manifest",
                }.items():
                    archive.writestr(name, data)
                link = zipfile.ZipInfo("db/link")
                link.create_system = 3
                link.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(link, "outside.txt")
            self.assertEqual(MODULE.validate(str(path)), 1)


if __name__ == "__main__":
    unittest.main()
