import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_world_catalog", ROOT / "scripts" / "validate_world_catalog.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class WorldCatalogTests(unittest.TestCase):
    def test_empty_catalog_is_valid(self):
        self.assertEqual([], MODULE.validate_catalog({"schemaVersion": 1, "worlds": []}))

    def test_valid_world_entry(self):
        world = {
            "id": "sample-city-01", "title": "Sample City", "category": "city",
            "description": "A test entry", "downloadUrl": "https://downloads.example.org/city.mcworld",
            "creator": "Creator", "sourceUrl": "https://example.org/project",
            "license": "Redistribution permitted", "fileFormat": "mcworld",
            "fileSizeBytes": 12345, "sha256": "a" * 64
        }
        self.assertEqual([], MODULE.validate_catalog({"schemaVersion": 1, "worlds": [world]}))

    def test_rejects_http_and_missing_attribution(self):
        world = {
            "id": "sample-city-01", "title": "Sample City", "category": "city",
            "description": "A test entry", "downloadUrl": "http://example.org/city.mcworld",
            "creator": "", "sourceUrl": "https://example.org/project",
            "license": "", "fileFormat": "mcworld"
        }
        errors = MODULE.validate_catalog({"schemaVersion": 1, "worlds": [world]})
        self.assertTrue(any("HTTPS" in error for error in errors))
        self.assertTrue(any(".creator" in error for error in errors))
        self.assertTrue(any(".license" in error for error in errors))

    def test_rejects_duplicate_ids(self):
        world = {
            "id": "same-id", "title": "City", "category": "city", "description": "",
            "downloadUrl": "https://example.org/a.mcworld", "creator": "A",
            "sourceUrl": "https://example.org", "license": "CC BY",
            "fileFormat": "mcworld"
        }
        errors = MODULE.validate_catalog({"schemaVersion": 1, "worlds": [world, dict(world)]})
        self.assertTrue(any("duplicated" in error for error in errors))

    def test_rejects_unsupported_format(self):
        world = {
            "id": "sample-world", "title": "World", "category": "city", "description": "",
            "downloadUrl": "https://example.org/world.zip", "creator": "A",
            "sourceUrl": "https://example.org", "license": "Permission granted",
            "fileFormat": "zip"
        }
        self.assertTrue(any("fileFormat" in error for error in MODULE.validate_catalog(
            {"schemaVersion": 1, "worlds": [world]})))


if __name__ == "__main__":
    unittest.main()
