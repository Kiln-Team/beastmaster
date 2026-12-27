"""The packs ship their textures as finished blocks: PNG levels would be encoded on every player's PC each
time the mods are applied (about 1.3 s a texture, minutes for all of them), and take twice the download."""
import json
import unittest
from pathlib import Path

PACKS = Path(__file__).resolve().parents[2] / "tools" / "models" / "packs"


class Textures(unittest.TestCase):
    def test_every_texture_is_written_as_blocks(self):
        for name in ("beastmaster_armour", "beastmaster_bear", "beastmaster_beasts", "beastmaster_wilds"):
            pack = json.loads((PACKS / f"{name}.json").read_text(encoding="utf-8"))
            textures = {c["name"]: c["texture"] for k in ("creatures", "props") for c in pack.get(k, ()) if "texture" in c}
            textures |= {f"{c['name']} slot {t['slot']}": t for c in pack.get("creatures", ()) for t in c.get("more_textures", ())
                         if "texture_of" not in t}
            self.assertTrue(textures, name)
            self.assertEqual([n for n, t in textures.items() if t.get("blocks") is not True], [], name)

    def test_the_beastmaster_packs_are_binary(self):
        for name in ("beastmaster_armour", "beastmaster_bear", "beastmaster_beasts", "beastmaster_wilds"):
            pack = json.loads((PACKS / f"{name}.json").read_text(encoding="utf-8"))
            self.assertIs(pack.get("binary"), True, name)

    def test_everything_on_the_sabretooth_has_front_paws_that_roll(self):
        used = []
        for name in ("beastmaster_armour", "beastmaster_bear", "beastmaster_wilds"):
            for c in json.loads((PACKS / f"{name}.json").read_text(encoding="utf-8"))["creatures"]:
                if "sabretooth" in c["source_model_json"]:
                    # cat_paws: the models with a mouth and, in armour, those with no fur through it, their paws bound to roll
                    self.assertEqual(Path(c["glb"]).parent.name, "cat_paws", c["name"])
                    self.assertIn("own_proportions", c, c["name"])
                    used.append(c["name"])
        self.assertEqual(len(used), 84)  # 25 grown ones, 20 young, three legends; six bears in three armours, whole and worn

    def test_the_cats_coats_are_the_ones_painted_toward_the_paw(self):
        painted = []
        for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]:
            body = Path(c.get("glb", "")).stem
            # the plain panther and lion are not painted: a small step in colour is left at their paw (8 to 11 of 255, 23 at most)
            if not c.get("texture") or body not in ("panther", "lynx", "lion", "lioness") or c["name"] in ("wilds_panther", "wilds_lion"):
                continue
            # the lynx's picture in mouths2 is that of hind_paws with the line between the lips; sharper: cat_coats.py's
            folder = {"wilds_lynx": "mouths2", "wilds_lioness": "hind_paws", "wilds_panther_tiger": "cat_paws"}.get(c["name"], "sharper")
            self.assertIn(f"/{folder}/tex/", c["texture"]["albedo_dir"], c["name"])
            painted.append(c["name"])
        self.assertEqual(len(painted), 17)

    def test_the_aurochs_wears_the_body_whose_legs_stand_on_the_boars_bones(self):
        beasts = json.loads((PACKS / "beastmaster_beasts.json").read_text(encoding="utf-8"))["creatures"]
        aurochs = next(c for c in beasts if c["name"] == "beastmaster_aurochs")
        self.assertTrue(aurochs["glb"].endswith("/aurochs2/aurochs_2.glb"), aurochs["glb"])
        self.assertTrue(aurochs["texture"]["albedo_dir"].endswith("/aurochs2/tex"), aurochs["texture"]["albedo_dir"])
        self.assertEqual((aurochs["model_guid"][-2:], aurochs["template_guid"][-2:], aurochs["texture"]["material_guid"][-2:]), ("01", "02", "03"))

    def test_every_wolf_hyena_and_jackal_has_the_mouth_with_an_inside(self):
        used = []
        for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]:
            if any(k in c["name"] for k in ("wolf", "hyena", "jackal", "stormcrest")):
                self.assertEqual(Path(c["glb"]).parent.name, "mouths", c["name"])
                (inside,) = c["more_textures"]
                self.assertEqual(inside["slot"], 1, c["name"])
                self.assertEqual("albedo_dir" in inside, c["name"] == "wilds_wolf")  # the others wear the first wolf's
                used.append(c["name"])
        self.assertEqual(len(used), 27)

    def test_a_wolf_in_armour_has_the_mouth_too_model_and_texture_together(self):
        wolves = [c for c in json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"] if "wolf" in c["name"]]
        self.assertEqual(len(wolves), 24)
        for c in wolves:
            self.assertEqual(Path(c["glb"]).parent.name, "mouths", c["name"])
            for t in c["more_textures"]:
                if "albedo_dir" in t and "maps_of" not in t:
                    self.assertIn("/mouths/tex/", t["albedo_dir"], c["name"])
        self.assertEqual(sum("albedo_dir" in t for c in wolves for t in c["more_textures"]), 6)  # three whole, three worn

    def test_a_bear_in_armour_wears_the_body_no_fur_shows_through(self):
        bears = [c for c in json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"] if "bear" in c["name"]]
        self.assertEqual(len(bears), 36)
        for c in bears:  # cat_paws/bear_*.glb: those of mouths, with paws that roll
            self.assertEqual(Path(c["glb"]).name, f"bear_{c['name'].removesuffix('_worn').rsplit('_', 1)[1]}.glb", c["name"])

    def test_a_worn_body_is_the_whole_one_with_new_colours_only(self):
        pack = json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"]
        whole = {c["name"]: c for c in pack if not c["name"].endswith("_worn")}
        worn = {c["name"].removesuffix("_worn"): c for c in pack if c["name"].endswith("_worn")}
        self.assertEqual(list(whole), list(worn))
        painted = set()
        for name, w in worn.items():
            c = whole[name]
            for k in set(c) - {"name", "template_name", "model_guid", "template_guid", "texture", "texture_of", "more_textures", "own_proportions"}:
                self.assertEqual(w[k], c[k], name)  # the same mesh, skeleton and scale: make_mod writes the mesh once
            self.assertNotIn("texture", w, name)
            self.assertEqual(w["texture_of"], c.get("texture_of", name))
            (theirs,), (ours,) = c["more_textures"], w["more_textures"]
            self.assertEqual(ours["slot"], theirs["slot"], name)
            if "albedo_dir" in theirs:
                self.assertEqual((ours["maps_of"], ours["size"]), (name, 512))
                painted.add(ours["albedo_dir"])
            else:
                self.assertEqual(ours, {"slot": theirs["slot"], "texture_of": theirs["texture_of"] + "_worn"})
        self.assertEqual(len(painted), 6)
        guids = [t[k] for c in pack for t in (c, c.get("texture", {}), *c["more_textures"])
                 for k in ("model_guid", "template_guid", "material_guid") if k in t]
        self.assertEqual(len(guids), len(set(guids)))

    def test_a_wolf_in_armour_has_the_coat_it_has_without(self):
        coats = {}
        for name in ("beastmaster_wilds", "beastmaster_armour"):
            for c in json.loads((PACKS / f"{name}.json").read_text(encoding="utf-8"))["creatures"]:
                if "wolf" in c["name"] and "young" not in c["name"] and "texture" in c:
                    coat = c["name"].replace("wilds_", "").replace("_hide", "")
                    coats.setdefault(coat, set()).add(c["texture"]["albedo_dir"])
        self.assertIn("wolf_white", coats)
        for coat, folders in coats.items():
            self.assertEqual(len(folders), 1, coat)

    def test_a_beast_that_runs_slower_than_its_game_creature_still_plays_its_run(self):
        """The game plays the run from 0.99 x ClientLocomotion's runSpeed on: one slowed without it only ever walks."""
        slowed = []
        for path in sorted(PACKS.glob("beastmaster_*.json")):
            for c in json.loads(path.read_text(encoding="utf-8")).get("creatures", ()):
                own = c.get("template_set", {})
                run = own.get("Movement", {}).get("dataStorage[4]", {"mul": 1})["mul"]
                limit = own.get("ClientLocomotion", {}).get("runSpeed", {"mul": 1})["mul"]
                if run < 1:
                    slowed.append(c["name"])
                self.assertLessEqual(limit, run, c["name"])
        self.assertEqual(len(slowed), 4)  # the four snakes

    def test_big_beasts_go_as_fast_as_their_feet_nearly(self):
        """Their body moves faster than the game creature's (walk, run): its clips step further on a bigger body."""
        paces = {}
        for name in ("beastmaster_beasts", "beastmaster_wilds"):
            for c in json.loads((PACKS / f"{name}.json").read_text(encoding="utf-8"))["creatures"]:
                m = c.get("template_set", {}).get("Movement", {})
                walk, run = ({m.get(f"dataStorage[{i}]", {"mul": 1})["mul"] for i in ii} for ii in ((2, 3, 6, 8), (4, 5, 9)))
                if "snake" not in c["name"]:
                    self.assertEqual((len(walk), len(run)), (1, 1), c["name"])
                    paces[c["name"]] = (*walk, *run)
        fast = {n: p for n, p in paces.items() if max(p) > 1}
        for name, pace in {"beastmaster_aurochs": (1.1, 1), "wilds_elk": (1.3, 1.15), "wilds_elk_white": (1.45, 1.27),
                           "wilds_elk_dark": (1.45, 1.27), "wilds_elk_grey": (1.45, 1.27), "wilds_legend_sunmane": (1.2, 1.05),
                           "wilds_legend_thornveil": (1.15, 1)}.items():
            self.assertEqual(fast[name], pace, name)
        self.assertEqual(fast["wilds_legend_mossback"], (1.4, 1.15))  # no faster: a player has to get away from it

    def test_every_cat_fox_and_monitor_lizard_has_the_mouth_with_an_inside(self):
        used = []
        for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]:
            kind = next((k for k in ("fox", "panther", "lynx", "lion", "lizard", "sunmane", "thornveil") if k in c["name"]), None)
            # cat_paws: the cats' models of mouths2, and of mouths3 (the lion and Sunmane: the head at the height of its joint, so
            # that the whole jaw opens), with paws that roll; the bears there have no mouth with an inside
            folder = Path(c["glb"]).parent.name
            self.assertEqual(folder == "mouths3", c["name"] == "wilds_camel", c["name"])
            bear = "bear" in c["name"] or "mossback" in c["name"]
            self.assertEqual(folder in ("mouths2", "cat_paws") and not bear, kind is not None, c["name"])
            if kind == "lizard":  # one material: the mouth is in the lizard's own picture, in every coat
                self.assertNotIn("more_textures", c)
                self.assertRegex(c["texture"]["albedo_dir"], "/mouths2/tex/lizard$|/sharper/tex/lizard_[a-z]+$")
                self.assertEqual(Path(c["glb"]).name, "lizard_2.glb")  # shut in the crocodile's walk and run
            elif kind:
                (inside,) = c["more_textures"]
                self.assertEqual(inside["slot"], 1 if kind == "fox" else 0, c["name"])  # a cat's skin wears slot 1
                self.assertEqual("albedo_dir" in inside, c["name"] in ("wilds_fox", "wilds_panther"), c["name"])
            if kind:
                used.append(c["name"])
        self.assertEqual(len(used), 50)


if __name__ == "__main__":
    unittest.main()
