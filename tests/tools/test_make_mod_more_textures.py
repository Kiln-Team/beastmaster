"""make_mod's "more_textures": textures of our own for more material slots of a creature (armour over a coat); a pack
without them is written as before."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "models"))
import make_mod  # noqa: E402

MOCK = os.path.join(HERE, "..", "..", "tools", "models", "mock_eml.lua")
PNG16 = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR\x00\x00\x00\x10\x00\x00\x00\x10"
WOLF = {"name": "wolf", "model_guid": "m-1", "template_guid": "t-1", "source_model_guid": "src-model",
        "source_template": "Enemy_Wildbeast_wolf_earlygame", "template_name": "Wolf"}
STUB_DATA = """return {debugName = "wolf", boundingBox = {}, boundingSphere = {}, positionScale = {},
  positionOffset = {}, wholeModelRadius = 0.5, meshes = {{}}, lods = {{}}, skinningMap = {1}, jointCount = 1,
  indexData = {}, meshletData = {}, vertexData = {}, skinningData = {}, blendShapeData = {}}
"""
BOTH = [{"material": 0}, {"material": 1}]


class MoreTextures(unittest.TestCase):
    def temp(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        return d

    def maps(self, *kinds):
        d = self.temp()
        for k in kinds:
            with open(os.path.join(d, k + "_mip00.png"), "wb") as f:
                f.write(PNG16)
        return d

    def wolf(self, *more, **keys):
        return dict(WOLF, texture={"albedo_dir": self.maps("albedo"), "slot": 0, "flat_size": 4, "material_guid": "coat"},
                    more_textures=list(more), **keys)

    def armour(self, **keys):
        return dict({"albedo_dir": self.maps("albedo", "normal"), "slot": 1, "flat_size": 4, "material_guid": "armour"}, **keys)

    def test_each_is_written_under_the_creatures_name_and_its_slot(self):
        src, armour = self.temp(), self.armour()
        del armour["material_guid"]
        entries, added = make_mod.more_textures(self.wolf(armour), src, lambda p: p, BOTH)
        self.assertTrue(added)
        self.assertEqual(entries, [{"name": "wolf_slot1", "texture": {
            "slot": 1, "material_guid": armour["material_guid"], "flat_size": 4, "maps": ["normal"]}}])
        self.assertEqual(sorted(os.listdir(src)), ["wolf_slot1_albedo.lua", "wolf_slot1_normal.lua"])

    def test_a_slot_has_one_owner_and_is_drawn(self):
        def refused(c, groups=BOTH):
            with self.assertRaises(SystemExit) as e:
                make_mod.more_textures(c, self.temp(), lambda p: p, groups)
            return str(e.exception)
        self.assertIn("slot 0", refused(self.wolf(self.armour(slot=0))))
        self.assertIn("slot 1", refused(self.wolf(self.armour(), self.armour())))
        self.assertIn("slot 1", refused(self.wolf(self.armour(), materials={"1": "11111111-2222-3333-4444-555555555555"})))
        self.assertIn("slot", refused(self.wolf({"albedo_dir": "x"})))
        self.assertIn("draws only", refused(self.wolf(self.armour()), [{"material": 0}]))

    def test_the_files_of_a_slot_no_longer_textured_go(self):
        src = self.temp()
        for f in ("wolf_albedo.lua", "wolf_slot1_albedo.lua", "wolf_slot2_albedo.lua"):
            open(os.path.join(src, f), "w").close()
        make_mod.remove_stale(src, make_mod.module_names({"creatures": [self.wolf(self.armour())]}))
        self.assertEqual(sorted(os.listdir(src)), ["wolf_albedo.lua", "wolf_slot1_albedo.lua"])

    def test_a_slot_can_wear_an_earlier_creatures_texture(self):
        first = self.wolf(self.armour())
        coat = dict(self.wolf({"slot": 1, "texture_of": "wolf"}), name="wolf_black")
        src = self.temp()
        entries, added = make_mod.more_textures(coat, src, lambda p: p, BOTH, [first, coat])
        self.assertFalse(added)
        self.assertEqual(entries, [{"wears": {"slot": 1, "material_guid": "armour"}}])
        self.assertEqual(os.listdir(src), [])
        self.assertEqual(make_mod.module_names({"creatures": [first, coat]}), {"wolf", "wolf_slot1", "wolf_black"})
        lone = dict(self.wolf({"slot": 1, "texture_of": "wolf"}), name="wolf_red")
        plain = self.wolf()
        for creatures, c in (([lone, first], lone), ([plain, lone], lone),          # a later one; one without it
                             ([first, coat, dict(lone, more_textures=[{"slot": 1, "texture_of": "wolf_black"}])], None)):
            with self.assertRaises(SystemExit):
                make_mod.more_textures(c or creatures[-1], src, lambda p: p, BOTH, creatures)
        both = self.wolf(self.armour(texture_of="wolf"))
        with self.assertRaises(SystemExit):
            make_mod.more_textures(dict(both, name="x"), src, lambda p: p, BOTH, [first, both])

    def scripts(self, d, c, listing):
        make_mod.write_scripts(d, {"id": "test_pack", "title": "Test", "creatures": [c]}, listing)
        with open(os.path.join(d, "mod.lua"), encoding="utf-8") as f:
            return f.read()

    def test_a_pack_without_them_gets_mod_lua_as_it_was(self):
        c = self.wolf()
        del c["more_textures"]
        self.assertEqual(self.scripts(self.temp(), c, [make_mod.listing_entry(c)]),
                         make_mod.MOD_LUA % {"title": "Test", "id": "test_pack"})

    def test_blocks_and_an_emissive_map_of_the_second_texture_bring_their_code(self):
        c = self.wolf(self.armour(blocks=True))
        entry = dict(make_mod.listing_entry(c), more_textures=[{"name": "wolf_slot1", "texture": {"slot": 1}}])
        text = self.scripts(self.temp(), c, [entry])
        self.assertIn("local function write_raw_texture", text)
        self.assertNotIn("emissive_source", text)
        entry["more_textures"][0]["texture"]["maps"] = ["emissive"]
        self.assertIn("emissive_source", self.scripts(self.temp(), c, [entry]))

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_both_slots_wear_ours_in_the_mock(self):
        d, c = self.temp(), self.wolf(self.armour())
        entry = make_mod.listing_entry(c)
        entry["texture"], _ = make_mod.texture_entry(c, d, lambda p: p, BOTH)
        entry["more_textures"], _ = make_mod.more_textures(c, d, lambda p: p, BOTH)
        self.scripts(d, c, [entry])
        for name, text in (("data", STUB_DATA), ("blob", 'return "blob"\n')):
            with open(os.path.join(d, "wolf_%s.lua" % name), "w", encoding="ascii", newline="\n") as f:
                f.write(text)
        out = subprocess.run(["lua", MOCK, d], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("wolf: material coat: albedo BC7_srgb_block; flat normal", out.stdout)
        self.assertIn("wolf: material armour: albedo BC7_srgb_block; normal BC5_unorm_block; flat material", out.stdout)
        self.assertNotIn("failed", out.stdout)

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_the_shared_slot_in_the_mock(self):
        d, c = self.temp(), self.wolf(self.armour())
        coat = dict(self.wolf({"slot": 1, "texture_of": "wolf"}), name="black", model_guid="m-2", template_guid="t-2")
        coat["texture"] = dict(coat["texture"], material_guid="coat-2")
        listing = []
        for x in (c, coat):
            e = make_mod.listing_entry(x)
            e["texture"], _ = make_mod.texture_entry(x, d, lambda p: p, BOTH)
            e["more_textures"], _ = make_mod.more_textures(x, d, lambda p: p, BOTH, [c, coat])
            listing.append(e)
        listing[1]["geometry"] = "wolf"
        self.scripts(d, c, listing)
        for name, text in (("data", STUB_DATA), ("blob", 'return "blob"\n')):
            with open(os.path.join(d, "wolf_%s.lua" % name), "w", encoding="ascii", newline="\n") as f:
                f.write(text)
        out = subprocess.run(["lua", MOCK, d], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("black: slot 1 wears armour", out.stdout)
        self.assertEqual(out.stdout.count("keen::RenderMaterialResource armour"), 1)
        self.assertNotIn("failed", out.stdout)

    def worn(self, **keys):
        """The first wolf in the same armour, worn: colours of its own, the other maps are the first one's."""
        t = dict({"slot": 1, "albedo_dir": self.maps("albedo"), "maps_of": "wolf", "material_guid": "worn"}, **keys)
        return dict(self.wolf(t), name="wolf_worn", model_guid="m-3", template_guid="t-3")

    def test_new_colours_can_share_an_earlier_creatures_other_maps(self):
        first, worn, src = self.wolf(self.armour()), self.worn(), self.temp()
        entries, added = make_mod.more_textures(worn, src, lambda p: p, BOTH, [first, worn])
        self.assertFalse(added)
        self.assertEqual(entries, [{"name": "wolf_worn_slot1",
                                    "texture": {"slot": 1, "material_guid": "worn", "maps_of": "armour"}}])
        self.assertEqual(os.listdir(src), ["wolf_worn_slot1_albedo.lua"])

    def test_the_first_texture_of_a_creature_can_share_them_too(self):
        first, src = self.wolf(self.armour()), self.temp()
        c = dict(WOLF, name="wolf_new", texture={"slot": 1, "albedo_dir": self.maps("albedo"), "maps_of": "wolf",
                                                 "material_guid": "new"})
        entry, _ = make_mod.texture_entry(c, src, lambda p: p, BOTH, [first, c])
        self.assertEqual(entry, {"slot": 1, "material_guid": "new", "maps_of": "armour"})

    def test_shared_maps_are_refused_where_they_would_be_stored_twice_or_are_not_there(self):
        first, src = self.wolf(self.armour()), self.temp()

        def refused(c, creatures):
            with self.assertRaises(SystemExit) as e:
                make_mod.more_textures(c, src, lambda p: p, BOTH, creatures)
            return str(e.exception)
        for c in (self.worn(albedo_dir=self.maps("albedo", "normal")), self.worn(albedo_dir=self.maps("albedo", "emissive")),
                  self.worn(emissive_float="glow.npy")):
            self.assertIn("maps_of", refused(c, [first, c]))
        self.assertEqual(os.listdir(src), [])
        c = self.worn()
        self.assertIn("no earlier creature", refused(c, [c, first]))
        self.assertIn("no earlier creature", refused(c, [self.wolf(), c]))
        chain = dict(self.worn(maps_of="wolf_worn"), name="third")  # what a worn one shares is the first one's: name that
        self.assertIn("has shared maps itself", refused(chain, [first, c, chain]))

    def test_a_texture_can_start_from_a_smaller_level(self):
        d, src = self.temp(), self.temp()
        for n, side in enumerate((32, 16, 8)):
            with open(os.path.join(d, "albedo_mip%02d.png" % n), "wb") as f:
                f.write(PNG16[:16] + bytes([0, 0, 0, side]) * 2)
        make_mod.write_maps(src, "wolf", d, size=16)
        with open(os.path.join(src, "wolf_albedo.lua"), encoding="ascii") as f:
            self.assertIn("2 PNG levels", f.read())
        with self.assertRaises(SystemExit) as e:
            make_mod.write_maps(src, "wolf", d, size=64)
        self.assertIn("64", str(e.exception))

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_shared_maps_in_the_mock(self):
        for blocks in (False, True):
            d, c, worn = self.temp(), self.wolf(self.armour()), self.worn()
            if blocks:  # a pack with block textures brings its code too
                c["texture"]["blocks"] = False
            listing = []
            for x in (c, worn):
                e = make_mod.listing_entry(x)
                e["texture"], _ = make_mod.texture_entry(x, d, lambda p: p, BOTH)
                e["more_textures"], _ = make_mod.more_textures(x, d, lambda p: p, BOTH, [c, worn])
                listing.append(e)
            listing[1]["texture"]["material_guid"] = "coat-2"
            listing[1]["geometry"] = "wolf"
            pack = {"id": "test_pack", "title": "Test", "creatures": [c, worn]}
            if blocks:
                c["texture"]["blocks"] = True
            make_mod.write_scripts(d, pack, listing)
            for name, text in (("data", STUB_DATA), ("blob", 'return "blob"\n')):
                with open(os.path.join(d, "wolf_%s.lua" % name), "w", encoding="ascii", newline="\n") as f:
                    f.write(text)
            out = subprocess.run(["lua", MOCK, d], capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("wolf_worn: material worn: albedo BC7_srgb_block; normal, material, height of armour", out.stdout)
            self.assertNotIn("failed", out.stdout)


if __name__ == "__main__":
    unittest.main()
