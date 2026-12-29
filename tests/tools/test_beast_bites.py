"""tools/models/packs/beastmaster_bites.lua (boars, aurochs and Shroud Boars bite foes on two legs) against
beast_bites_spec.lua."""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
PACKS = REPO / "tools" / "models" / "packs"
SCRIPT = PACKS / "beastmaster_bites.lua"


class BeastBitesTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_the_bites_script(self):
        spec = REPO / "tests" / "tools" / "beast_bites_spec.lua"
        out = subprocess.run(["lua", str(spec), str(SCRIPT)], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_the_wilds_pack_runs_it(self):
        pack = json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))
        self.assertIn("beastmaster_bites.lua", pack.get("content_scripts", []))

    def test_the_aurochs_has_the_boars_attacks(self):
        beasts = json.loads((PACKS / "beastmaster_beasts.json").read_text(encoding="utf-8"))
        aurochs = next(c for c in beasts["creatures"] if c["name"] == "beastmaster_aurochs")
        self.assertEqual(aurochs["source_template"], "Enemy_Wildbeast_Boar")
        self.assertNotIn("attacks", aurochs)

    def test_the_copies_guids_never_change(self):
        self.assertEqual(re.findall(r'\] = "([0-9a-f-]{36})"', SCRIPT.read_text(encoding="utf-8")), COPIES)

    def test_the_script_never_touches_package(self):
        # EML's Lua has require but no global package table
        self.assertNotIn("package", SCRIPT.read_text(encoding="utf-8"))


COPIES = [
    "29e7531b-00ba-4775-9e19-a60df72d7ca8",
    "1a7db237-d6ac-4f93-a83b-e84a4e4862f1",
    "0fb09c9e-d79c-418d-96ff-7968621b3e52",
    "c73412ac-fba6-40c4-9727-b3d951b7c0fa",
    "ce64ad9f-0c85-443c-bddb-de686fa7f950",
    "6805edd8-e8b8-4eed-888c-1f04e957d7f7",
]


if __name__ == "__main__":
    unittest.main()
