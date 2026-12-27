"""texture_pack: a mod that puts other pictures into another pack's materials, alone, first, last and for another version."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import pytest

np = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "..", "..", "tools", "models")
sys.path.insert(0, MODELS)
import make_mod  # noqa: E402
import texture_blocks  # noqa: E402
import texture_pack  # noqa: E402

WOLF, OTHER = "31846248-78fa-400c-8385-0b47e9ffc9c5", "9f379d82-e862-4884-bb12-6cd1478520de"


def pictures(folder, kind, size, shade):
    os.makedirs(folder, exist_ok=True)
    for level in range(size.bit_length()):
        side = size >> level
        px = np.zeros((side, side, 3), np.uint8)
        px[...] = (shade, side % 251, 60)
        Image.fromarray(px).save(os.path.join(folder, "%s_mip%02d.png" % (kind, level)))


class TexturePack(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        pictures(os.path.join(self.d, "main"), "albedo", 128, 90)
        pictures(os.path.join(self.d, "hd"), "albedo", 256, 90)
        pictures(os.path.join(self.d, "hd"), "normal", 128, 128)
        pictures(os.path.join(self.d, "hd"), "material", 128, 6)
        self.pack = {"id": "hd", "title": "HD", "out": "hd_mod", "description": "x", "after": ["old_name", "beasts"], "textures": [
            {"name": "wolf", "materials": [WOLF], "albedo_dir": "hd", "normal_dir": "hd", "material_dir": "hd",
             "made_for": {"albedo_dir": "main"}}]}

    def main_mod(self):
        """A pack as make_mod.py's: one creature whose texture has the material WOLF, encoded pictures."""
        src = os.path.join(self.d, "beasts", "src")
        os.makedirs(src)
        entry = {"name": "wolf", "model_guid": "m", "template_guid": "t", "template_name": "Wolf", "source_model_guid": "s",
                 "source_template": "Dog", "texture": {"slot": 0, "material_guid": WOLF, "flat_size": 4}}
        vec = {"x": 0, "y": 0, "z": 0}
        data = {"debugName": "wolf", "boundingBox": {}, "boundingSphere": {"center": vec, "radius": 1}, "positionScale": vec,
                "positionOffset": vec, "wholeModelRadius": 1.0, "meshes": [{}], "lods": [{}], "skinningMap": [1],
                "jointCount": 1}
        with open(os.path.join(src, "wolf_data.lua"), "w") as f:
            f.write("return " + make_mod.lua_value(data))
        with open(os.path.join(src, "wolf_blob.lua"), "w") as f:
            f.write('return "blob"')
        make_mod.write_maps(src, "wolf", os.path.join(self.d, "main"), blocks=True)
        make_mod.write_scripts(src, {"id": "beasts", "creatures": [{"texture": {"blocks": True}}]}, [entry])
        with open(os.path.join(self.d, "beasts", "mod.json"), "w") as f:
            json.dump({"id": "beasts"}, f)
        return src

    def run_both(self, **env):
        src = os.path.join(self.d, "beasts", "src")
        r = subprocess.run(["lua", os.path.join(MODELS, "mock_eml.lua"), src], capture_output=True, text=True,
                           env=dict(os.environ, **env))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout, [line for line in r.stdout.splitlines() if line.startswith("image " + WOLF)]

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_the_pictures_go_into_the_packs_material_whichever_mod_runs_first(self):
        self.main_mod()
        out = texture_pack.build(self.pack, self.d)
        first, images = self.run_both(MOCK_SECOND=out)
        last, same = self.run_both(MOCK_SECOND=out, MOCK_SECOND_LAST="1")
        self.assertIn("1 materials have the HD pictures, 0 are not installed", first)
        self.assertEqual(images, same)
        size = sum(max(256 >> i, 4) ** 2 for i in range(9))
        self.assertIn("albedo_map_0 256x256 levels 9 bytes %d tail 1392 ranges 0+%d 65536+%d 81920+%d"
                      % (size, size, size - 65536, size - 81920), images[0])
        self.assertIn("normal_map_0 128x128", images[1])
        self.assertIn("material_map_0 128x128", images[2])
        self.assertIn("height_map_0 4x4", images[3])       # an image it has nothing for stays the pack's

        def made(text):
            return [line for line in text.splitlines() if line.startswith("  keen::")]
        self.assertEqual(made(first), made(self.run_both()[0]))        # it adds no resource

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_without_the_pack_or_with_other_colours_there_nothing_changes(self):
        self.main_mod()
        out = texture_pack.build(self.pack, self.d)
        text, images = self.run_both(MOCK_SECOND=out, MOCK_SECOND_ALONE="1")
        self.assertIn("0 materials have the HD pictures, 1 are not installed", text)
        self.assertEqual(images, [])
        pictures(os.path.join(self.d, "main"), "albedo", 128, 200)
        out = texture_pack.build(self.pack, self.d)                     # made for colours the installed pack does not have
        text, images = self.run_both(MOCK_SECOND=out)
        self.assertIn("has other colours than these were made for", text)
        self.assertIn("albedo_map_0 128x128", images[0])

    def test_one_picture_is_stored_once_and_mod_json_says_whose_choice_it_is(self):
        self.pack["textures"].append(dict(self.pack["textures"][0], name="wolf_other", materials=[OTHER]))
        out = texture_pack.build(self.pack, self.d)
        self.assertEqual(len(os.listdir(os.path.join(out, "bin"))), 4)
        with open(os.path.join(out, "mod.json"), encoding="utf-8") as f:
            m = json.load(f)
        self.assertEqual((m["side"], m["clients"], m["capabilities"]), ("client", "none", ["patch"]))
        self.assertEqual(sorted(os.listdir(os.path.join(out, "src"))), ["mod.lua", "textures.lua"])

    def test_the_file_is_the_blocks_of_every_level(self):
        out = texture_pack.build(self.pack, self.d)
        name = next(f for f in os.listdir(os.path.join(out, "bin")) if f.startswith("wolf_albedo-"))
        levels, _ = texture_blocks.encode_pngs([os.path.join(self.d, "hd", "albedo_mip%02d.png" % i) for i in range(9)],
                                               "BC7_srgb_block")
        with open(os.path.join(out, "bin", name), "rb") as f:
            self.assertEqual(f.read(), b"".join(levels))

    def test_a_material_named_twice_or_without_pictures_is_refused(self):
        self.pack["textures"].append(dict(self.pack["textures"][0], name="again"))
        with self.assertRaises(SystemExit):
            texture_pack.build(self.pack, self.d)
        self.pack["textures"] = [{"name": "wolf", "materials": [WOLF]}]
        with self.assertRaises(SystemExit):
            texture_pack.build(self.pack, self.d)


if __name__ == "__main__":
    unittest.main()
