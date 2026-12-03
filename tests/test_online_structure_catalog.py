import importlib.util, json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("online_structure_validator",ROOT/"scripts"/"validate_online_structure_catalog.py")
MODULE=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(MODULE)
class Tests(unittest.TestCase):
    def test_empty_catalog_is_valid(self):
        MODULE.validate({"schemaVersion":1,"structures":[]})

    def test_bundled_catalog_is_valid_and_populated(self):
        data=json.loads((ROOT/"catalog"/"structures.json").read_text())
        MODULE.validate(data)
        self.assertGreater(len(data["structures"]), 0)
        self.assertTrue(all(item["downloadUrl"].endswith(".mcstructure") for item in data["structures"]))
    def test_valid_entry(self):
        MODULE.validate({"schemaVersion":1,"structures":[{"id":"village-01","title":"Village","creator":"Creator","category":"village","description":"A village","downloadUrl":"https://example.org/village.mcstructure"}]})
    def test_reject_http(self):
        with self.assertRaisesRegex(ValueError,"HTTPS"):
            MODULE.validate({"schemaVersion":1,"structures":[{"id":"x","title":"X","creator":"Y","category":"other","description":"","downloadUrl":"http://example.org/x.mcstructure"}]})
    def test_duplicate_ids(self):
        item={"id":"x","title":"X","creator":"Y","category":"other","description":"","downloadUrl":"https://example.org/x.mcstructure"}
        with self.assertRaisesRegex(ValueError,"duplicate"): MODULE.validate({"schemaVersion":1,"structures":[item,item]})
if __name__=="__main__": unittest.main()
