import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEXTURE_TOOL = ROOT / "research" / "legacy-tools" / "xbox360-2013" / "targeted-texture-extractor"


class RepositoryContractTests(unittest.TestCase):
    def test_game_metadata_is_judgment_xbox360(self) -> None:
        metadata = json.loads((ROOT / "game.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["id"], "gears-of-war-judgment")
        self.assertEqual([item["id"] for item in metadata["platforms"]], ["xbox360-2013"])
        self.assertEqual(metadata["platforms"][0]["anchorMap"], "MP_Skyline")

    def test_claim_ids_match_file_names(self) -> None:
        claims = list((ROOT / "evidence" / "claims").glob("*.json"))
        self.assertEqual(len(claims), 5)
        for path in claims:
            claim = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(path.stem, claim["id"])

    def test_migration_manifest_has_expected_imports(self) -> None:
        manifest = json.loads(
            (ROOT / "inventory" / "legacy-migration.json").read_text(encoding="utf-8")
        )
        kinds = [item["kind"] for item in manifest["items"]]
        self.assertEqual(kinds.count("legacy-database"), 1)
        self.assertEqual(kinds.count("legacy-tool"), 1)
        self.assertEqual(kinds.count("legacy-texture-tool"), 17)
        self.assertEqual(kinds.count("legacy-report"), 12)
        self.assertEqual(len(manifest["externalOnly"]), 6)

    def test_mp_skyline_manifest_matches_proven_package(self) -> None:
        version = json.loads((TEXTURE_TOOL / "VERSION.json").read_text(encoding="utf-8"))
        manifest = json.loads(
            (TEXTURE_TOOL / "MP_Skyline_TEXTURE_MIP_MANIFEST.json").read_text(encoding="utf-8")
        )
        proof = json.loads((TEXTURE_TOOL / "PROVEN_TEST_RESULTS.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["source_sha256"], version["known_package_sha256"])
        self.assertEqual(proof["package"]["sha256"], version["known_package_sha256"])
        self.assertEqual(proof["package"]["version"], 846)
        self.assertEqual(proof["package"]["compressed_chunks"], 55)
        self.assertEqual(len(manifest["textures"]), 256)

    def test_jack_build_remains_distinct_from_retail(self) -> None:
        summary = json.loads(
            (ROOT / "evidence" / "legacy-reports" / "xbox360-2013" / "jack-build" / "jack_initial_crack_summary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(summary["BuildProperties"]["changelistBuiltFrom"], "183825")
        self.assertEqual(summary["CookedPackageCount"], 1288)
        self.assertEqual(summary["RetailComparison"]["RetailPackageCount"], 1474)


if __name__ == "__main__":
    unittest.main()
