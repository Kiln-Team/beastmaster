"""make_mod's "packs": packs that became one, the empty ones that go with it, and what its mod.lua does beside a full
old one."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PACKS = REPO / "tools" / "models" / "packs"
sys.path.insert(0, str(REPO / "tools" / "models"))
import make_mod  # noqa: E402

MOCK = str(REPO / "tools" / "models" / "mock_eml.lua")
STUB_DATA = """return {debugName = "x", boundingBox = {}, boundingSphere = {}, positionScale = {}, positionOffset = {},
  wholeModelRadius = 0.5, meshes = {{}}, lods = {{}}, skinningMap = {1}, jointCount = 1, indexData = {}, meshletData = {},
  vertexData = {}, skinningData = {}, blendShapeData = {}}
"""


def load(name):
    return json.loads((PACKS / name).read_text(encoding="utf-8"))


def creature(name):
    return {"name": name, "model_guid": "m-" + name, "template_guid": "t-" + name, "source_model_guid": "src-model",
            "source_template": "Enemy_Wildbeast_wolf_earlygame", "template_name": name.title()}


class Joined(unittest.TestCase):
    def test_beastmasters_animals_are_one_pack_with_every_guid_as_it_was(self):
        wilds = load("beastmaster_wilds.json")
        self.assertEqual(wilds["packs"], ["beastmaster_bear.json", "beastmaster_beasts.json"])
        parts = [load(n) for n in wilds["packs"]] + [wilds]
        whole = make_mod.joined(wilds, load)
        self.assertEqual(whole["id"], "emf_beastmaster_wilds")
        self.assertEqual(whole["creatures"], [c for p in parts for c in p["creatures"]])
        self.assertEqual(len(whole["creatures"]), 133)
        self.assertEqual([p["name"] for p in whole["props"]], ["beastmaster_stable", "beastmaster_large_stable",
                                                               "beastmaster_training_grounds", "beastmaster_breeding_den"])
        self.assertEqual(whole["icons"], parts[1]["icons"])
        self.assertEqual(sorted(whole["content_scripts"]),
                         ["beastmaster_bites.lua", "beastmaster_breaths.lua", "beastmaster_harness.lua",
                          "beastmaster_stable.lua"])
        bear, beasts = whole["old_packs"]
        self.assertEqual(bear, {"id": "emf_beastmaster_bear", "names": ["beastmaster_bear"]})
        self.assertEqual((beasts["id"], len(beasts["names"]), beasts["names"][-1]),
                         ("emf_beastmaster_beasts", 10, "content_beastmaster_stable"))  # not the breaths: they look

    def test_the_guids_of_the_old_packs_never_change(self):
        guids = [(c["name"], c["template_guid"][-4:], c["model_guid"][-4:])
                 for n in ("beastmaster_bear.json", "beastmaster_beasts.json") for c in load(n)["creatures"]]
        self.assertEqual(guids, GUIDS)

    def test_a_pack_without_packs_is_itself(self):
        pack = {"id": "a", "creatures": []}
        self.assertIs(make_mod.joined(pack, None), pack)

    def test_a_name_twice_is_refused(self):
        files = {"b.json": {"id": "b", "creatures": [creature("wolf")]}}
        with self.assertRaises(SystemExit) as e:
            make_mod.joined({"id": "a", "packs": ["b.json"], "creatures": [creature("wolf")]}, files.get)
        self.assertIn("wolf", str(e.exception))

    def test_a_pack_elsewhere_is_refused_and_new_guids_go_into_the_file_they_belong_to(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        with open(os.path.join(d, "a.json"), "w", encoding="utf-8") as f:
            json.dump({"id": "a", "title": "A", "out": "out", "packs": ["../b.json"], "creatures": []}, f)
        out = subprocess.run([sys.executable, str(REPO / "tools" / "models" / "make_mod.py"), os.path.join(d, "a.json")],
                             capture_output=True, text=True, timeout=60)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("beside the pack", out.stderr)


class EmptyPacks(unittest.TestCase):
    def test_an_empty_pack_takes_the_place_of_each_old_one(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        out = subprocess.run([sys.executable, str(REPO / "tools" / "models" / "make_mod.py"),
                              str(PACKS / "beastmaster_wilds.json"), "--empty-packs", d], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(sorted(os.listdir(d)), ["emf_beastmaster_bear", "emf_beastmaster_beasts"])
        for name, file in (("emf_beastmaster_bear", "beastmaster_bear.json"), ("emf_beastmaster_beasts", "beastmaster_beasts.json")):
            old, folder = load(file), Path(d) / name
            m = json.loads((folder / "mod.json").read_text(encoding="utf-8"))
            self.assertEqual((m["id"], m["name"]), (name, old["title"]))  # the launcher takes it for the same mod
            newer, full = ([int(n) for n in v.split(".")] for v in (m["version"], old["version"]))
            self.assertGreater(newer, full)
            self.assertIn("Beastmaster: wilds", m["description"])
            self.assertEqual(sorted(p.name for p in (folder / "src").iterdir()), ["creatures.lua", "mod.lua"])
            self.assertIn("return {}", (folder / "src" / "creatures.lua").read_text(encoding="utf-8"))
            self.assertTrue(all(x.startswith("--") for x in (folder / "src" / "mod.lua").read_text(encoding="utf-8").splitlines()))


@unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
class BesideAnOldPack(unittest.TestCase):
    """The joined pack's mod.lua against the mock, with the old pack full, empty and not there."""

    def run_pack(self, old=None, extra=()):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        src = os.path.join(d, "new", "src")
        os.makedirs(src)
        listing = [make_mod.listing_entry(creature(n)) for n in ("bear", "fox")]
        pack = {"id": "test_pack", "title": "Test", "old_packs": [{"id": "old_bear", "names": ["bear", "content_den"]}]}
        make_mod.write_scripts(src, pack, listing, ["content_den", "content_fur"])
        for n in ("bear", "fox"):
            Path(src, n + "_data.lua").write_text(STUB_DATA, encoding="ascii")
            Path(src, n + "_blob.lua").write_text('return "blob"\n', encoding="ascii")
        for n in ("den", "fur"):
            Path(src, "content_%s.lua" % n).write_text('print("script %s ran")\n' % n, encoding="ascii")
        env = dict(os.environ)
        if old is not None:
            theirs = os.path.join(d, "old")
            os.makedirs(theirs)
            Path(theirs, "creatures.lua").write_text("return " + old + "\n", encoding="ascii")
            env["MOCK_OLD"] = "old_bear=" + theirs
        out = subprocess.run(["lua", MOCK, src], capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout

    def test_alone_and_beside_the_empty_one_it_adds_everything(self):
        for old in (None, "{}"):
            out = self.run_pack(old)
            for line in ("added bear:", "added fox:", "script den ran", "script fur ran"):
                self.assertIn(line, out)
            self.assertNotIn("warning", out)

    def test_beside_a_full_one_it_leaves_out_what_that_adds_and_says_so(self):
        out = self.run_pack('{ { name = "bear" } }')
        self.assertIn("added fox:", out)
        self.assertIn("script fur ran", out)
        self.assertNotIn("added bear:", out)
        self.assertNotIn("script den ran", out)
        self.assertIn("warning:\ttest_pack:\tthe pack old_bear is from an older download and part of this one now: remove it", out)


GUIDS = [("beastmaster_bear", "2f02", "2f01"), ("beastmaster_aurochs", "0f02", "0f01"), ("beastmaster_snake", "1502", "1501"),
         ("beastmaster_crimson_snake", "1512", "1511"), ("beastmaster_golden_snake", "1522", "1521"),
         ("beastmaster_albino_snake", "1532", "1531")]

if __name__ == "__main__":
    unittest.main()
