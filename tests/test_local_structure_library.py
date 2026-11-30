import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_local_structure_library", ROOT / "scripts" / "validate_local_structure_library.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LocalStructureLibraryTests(unittest.TestCase):
    def test_empty_library_is_valid(self):
        self.assertEqual([], MODULE.validate_manifest({"schemaVersion": 1, "structures": []}))

    def test_valid_user_structure(self):
        entry = {
            "id": "my-castle-01",
            "title": "My Castle",
            "category": "castle",
            "file": "my-castle-01.mcstructure",
            "fileSizeBytes": 4096,
            "importedAt": "2026-12-01T12:00:00Z",
        }
        self.assertEqual([], MODULE.validate_manifest({"schemaVersion": 1, "structures": [entry]}))

    def test_rejects_parent_traversal(self):
        entry = {
            "id": "my-castle-01", "title": "My Castle", "category": "castle",
            "file": "../outside.mcstructure", "fileSizeBytes": 4096,
            "importedAt": "2026-12-01T12:00:00Z",
        }
        self.assertTrue(any("safe relative" in e for e in MODULE.validate_manifest(
            {"schemaVersion": 1, "structures": [entry]})))

    def test_rejects_duplicate_ids(self):
        entry = {
            "id": "same-entry", "title": "Build", "category": "other",
            "file": "same-entry.mcstructure", "fileSizeBytes": 1,
            "importedAt": "2026-12-01T12:00:00Z",
        }
        self.assertTrue(any("duplicated" in e for e in MODULE.validate_manifest(
            {"schemaVersion": 1, "structures": [entry, dict(entry)]})))

    def test_rejects_invalid_size_and_extension(self):
        entry = {
            "id": "my-build-01", "title": "Build", "category": "other",
            "file": "build.zip", "fileSizeBytes": 0,
            "importedAt": "2026-12-01T12:00:00Z",
        }
        errors = MODULE.validate_manifest({"schemaVersion": 1, "structures": [entry]})
        self.assertTrue(any("mcstructure" in e for e in errors))
        self.assertTrue(any("positive integer" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
