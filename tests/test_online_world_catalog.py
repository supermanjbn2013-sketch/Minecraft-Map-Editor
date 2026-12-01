import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("catalog_validator", ROOT / "scripts" / "validate_online_world_catalog.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class OnlineWorldCatalogTests(unittest.TestCase):
    def test_initial_catalog_is_valid_and_empty(self):
        data = __import__("json").loads((ROOT / "catalog" / "worlds.json").read_text(encoding="utf-8"))
        MODULE.validate(data)
        self.assertEqual(data["worlds"], [])

    def test_valid_entry(self):
        MODULE.validate({"schemaVersion": 1, "worlds": [{
            "id": "starter-city-01", "title": "Starter City", "creator": "User",
            "category": "city", "description": "Example listing.",
            "downloadUrl": "https://example.org/starter-city.mcworld"
        }]})

    def test_rejects_duplicate_ids(self):
        entry = {"id": "same", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://example.org/a.mcworld"}
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry, dict(entry)]})

    def test_rejects_non_https_download(self):
        entry = {"id": "unsafe", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "http://example.org/a.mcworld"}
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_unsafe_id(self):
        entry = {"id": "../escape", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://example.org/a.mcworld"}
        with self.assertRaisesRegex(ValueError, "safe"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_boolean_schema_version(self):
        with self.assertRaisesRegex(ValueError, "schemaVersion"):
            MODULE.validate({"schemaVersion": True, "worlds": []})

    def test_rejects_non_string_category(self):
        entry = {"id": "bad-category", "title": "A", "creator": "B", "category": [],
                 "description": "", "downloadUrl": "https://example.org/a.mcworld"}
        with self.assertRaisesRegex(ValueError, "category"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_https_url_without_hostname(self):
        entry = {"id": "empty-host", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://:443/world.mcworld"}
        with self.assertRaisesRegex(ValueError, "hostname"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_invalid_https_url_port(self):
        entry = {"id": "bad-port", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://example.org:invalid/world.mcworld"}
        with self.assertRaisesRegex(ValueError, "invalid port"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_unknown_listing_fields(self):
        entry = {"id": "unknown-field", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://example.org/a.mcworld", "extra": "not allowed"}
        with self.assertRaisesRegex(ValueError, "unsupported"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_empty_title(self):
        entry = {"id": "empty-title", "title": " ", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://example.org/a.mcworld"}
        with self.assertRaisesRegex(ValueError, "title"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_oversized_description(self):
        entry = {"id": "long-description", "title": "A", "creator": "B", "category": "other",
                 "description": "x" * 1001, "downloadUrl": "https://example.org/a.mcworld"}
        with self.assertRaisesRegex(ValueError, "description"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_invalid_sha256(self):
        entry = {"id": "bad-sha", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://example.org/a.mcworld", "sha256": "1234"}
        with self.assertRaisesRegex(ValueError, "sha256"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_non_https_preview_image(self):
        entry = {"id": "bad-preview", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://example.org/a.mcworld",
                 "previewImageUrl": "http://example.org/preview.png"}
        with self.assertRaisesRegex(ValueError, "previewImageUrl"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})

    def test_rejects_credentials_in_download_url(self):
        entry = {"id": "credential-url", "title": "A", "creator": "B", "category": "other",
                 "description": "", "downloadUrl": "https://user:pass@example.org/a.mcworld"}
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            MODULE.validate({"schemaVersion": 1, "worlds": [entry]})


if __name__ == "__main__":
    unittest.main()
