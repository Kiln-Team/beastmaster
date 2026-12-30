"""The packs ship their textures as finished blocks: PNG levels would be encoded on every player's PC each
time the mods are applied (about 1.3 s a texture, minutes for all of them), and take twice the download."""
import json
import re
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKS = ROOT / "tools" / "models" / "packs"
sys.path.insert(0, str(ROOT / "tools" / "models"))
import own_skeleton as osk  # noqa: E402
import serpent_clips as sc  # noqa: E402


LIONS = ("wilds_lion", "wilds_lion_white", "wilds_lion_dark", "wilds_lion_silver")  # one body, made from a detailed sculpt


def fit_folder(animal):
    """fit2: the lioness with a smooth throat and strokes of fur in her coat."""
    return "fit2" if animal == "lioness" else "fit"


def detailed_names(animal):
    """The grown animals that wear detailed/<animal>/fit."""
    coats = {"bear": ("", "_black", "_snow", "_cinnamon", "_honey"), "lioness": ("", "_white", "_dark", "_silver"),
             "panther": ("", "_black", "_golden", "_snow", "_tiger", "_smoke")}[animal]
    return (["beastmaster_bear"] if animal == "bear" else []) + [f"wilds_{animal}{c}" for c in coats]


class Textures(unittest.TestCase):
    def test_flat_maps_have_a_size_the_game_has_in_every_format(self):
        """The game holds 128 texture shapes (size, format, levels) and fills 109 itself; past 128 it crashes before the main
        menu. 64 is no size of its BC6H and BC7_unorm textures, 256 is one of every format."""
        for f in sorted(PACKS.glob("*.json")):
            sizes = {int(n) for n in re.findall(r'"flat_size": *(\d+)', f.read_text(encoding="utf-8"))}
            self.assertLessEqual(sizes, {256}, f.name)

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
                    # bodies139: those of cat_paws, the lioness with a smooth throat, the lynx with a short tail
                    remade = Path(c["glb"]).stem in ("lynx", "lynx_cub")
                    # fromsculpt: the lion of 60,000 triangles, in four coats
                    detailed = c["name"] in LIONS
                    # detailed/<animal>/fit (the lioness: fit2): the grown bears, lionesses and panthers of 60,000 triangles
                    fit = next((k for k in ("bear", "lioness", "panther") if c["name"] in detailed_names(k)), None)
                    if fit:
                        self.assertTrue(c["glb"].endswith(f"/detailed/{fit}/{fit_folder(fit)}/{fit}_fit.glb"), c["name"])
                    self.assertEqual(Path(c["glb"]).parent.name, fit_folder(fit) if fit else "cub" if c["name"].startswith("wilds_bear_young") else "cub3" if c["name"].startswith("wilds_lioness_young") else "armour" if name == "beastmaster_armour" else "bodies139" if remade else "fromsculpt" if detailed else "sunmane" if c["name"] == "wilds_legend_sunmane" else "cat_paws", c["name"])
                    self.assertEqual(Path(c["glb"]).stem == "lion_fit", detailed, c["name"])
                    self.assertIn("own_proportions", c, c["name"])
                    used.append(c["name"])
        self.assertEqual(len(used), 84)  # 25 grown ones, 20 young, three legends; six bears in three armours, whole and worn

    def test_the_cats_coats_are_the_ones_painted_toward_the_paw(self):
        painted = []
        for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]:
            body = Path(c.get("glb", "")).stem
            # the plain young panther and lion are not painted: a small step in colour is left at their paw (8 to 11 of 255, 23 at most)
            if not c.get("texture") or body not in ("panther_cub", "lynx", "lion", "lioness") or c["name"] in ("wilds_panther_young", "wilds_lion"):
                continue
            # the lynx's picture in mouths2 is that of hind_paws with the line between the lips; sharper: cat_coats.py's
            folder = {"wilds_lynx": "mouths2", "wilds_panther_young_tiger": "cat_paws"}.get(c["name"], "sharper")
            self.assertIn(f"/{folder}/tex/", c["texture"]["albedo_dir"], c["name"])
            painted.append(c["name"])
        self.assertEqual(len(painted), 10)

    def test_sunmane_wears_the_lions_new_body_with_a_relief_of_its_own(self):
        c = next(c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if c["name"] == "wilds_legend_sunmane")
        self.assertTrue(c["glb"].endswith("/lionhd/sunmane/sunmane_fit.glb"), c["glb"])
        self.assertTrue(c["texture"]["albedo_dir"].endswith("/lionhd/sunmane/tex/sunmane_fit"), c["texture"]["albedo_dir"])
        self.assertNotIn("maps_of", c["texture"])  # its horns have a place in all three pictures

    def test_the_lions_four_coats_share_one_body_and_its_relief(self):
        lions = {c["name"]: c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if c["name"] in LIONS}
        self.assertEqual(sorted(lions), sorted(LIONS))
        for name, c in lions.items():
            texture = c["texture"]
            self.assertTrue(texture["albedo_dir"].endswith("/fromsculpt/tex/" + name.replace("wilds_lion", "lion_fit")), name)
            self.assertEqual(texture["size"], 1024, name)
            self.assertEqual(texture.get("maps_of"), None if name == "wilds_lion" else "wilds_lion", name)

    def test_the_aurochs_wears_the_body_whose_legs_stand_on_the_boars_bones(self):
        beasts = json.loads((PACKS / "beastmaster_beasts.json").read_text(encoding="utf-8"))["creatures"]
        aurochs = next(c for c in beasts if c["name"] == "beastmaster_aurochs")
        # bodies144: made from aurochs2/aurochs_2.glb, its legs untouched, with horns that grow out of the head
        self.assertTrue(aurochs["glb"].endswith("/bodies144/aurochs.glb"), aurochs["glb"])
        self.assertTrue(aurochs["texture"]["albedo_dir"].endswith("/aurochs2/tex"), aurochs["texture"]["albedo_dir"])
        self.assertEqual((aurochs["model_guid"][-2:], aurochs["template_guid"][-2:], aurochs["texture"]["material_guid"][-2:]), ("01", "02", "03"))

    def test_every_wolf_hyena_and_jackal_has_the_mouth_with_an_inside(self):
        used = []
        for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]:
            if any(k in c["name"] for k in ("wolf", "hyena", "jackal", "stormcrest")):
                # the models of mouths; the wolves: detailed/wolf (one body for five coats, one for their young, Stormcrest's);
                # bodies143: the hyenas (made from bodies141, no hole at the armpit) and the jackals (grown from bodies140, a
                # shin that does not open; young from bodies141, the tail on its bones), with lids
                wolf = "wolf" in c["name"] or "stormcrest" in c["name"]
                self.assertEqual("/detailed/wolf/" in c["glb"], wolf, c["name"])
                if not wolf:
                    self.assertEqual(Path(c["glb"]).parent.name, "bodies143", c["name"])
                (inside,) = c["more_textures"]
                self.assertEqual(inside["slot"], 1, c["name"])
                self.assertEqual("albedo_dir" in inside, c["name"] == "wilds_wolf")  # the others wear the first wolf's
                used.append(c["name"])
        self.assertEqual(len(used), 27)

    def test_the_elks_tail_stays_low_in_the_run(self):
        elks = [c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if "elk" in c["name"]]
        self.assertEqual([Path(c["glb"]).name for c in elks], ["elk_tail.glb"] * 4)

    def test_no_lynx_has_a_hole(self):
        lynxes = [c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if "lynx" in c["name"]]
        self.assertEqual([c.get("closed") for c in lynxes], [1.0] * 10)

    def test_the_wolfs_five_coats_share_one_detailed_body_and_its_relief(self):
        wolves = {c["name"]: c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if "wolf" in c["name"]}
        self.assertEqual(len(wolves), 10)
        for coat in ("", "_white", "_black", "_red", "_frost"):
            grown, young = wolves["wilds_wolf" + coat], wolves["wilds_wolf_young" + coat]
            self.assertTrue(grown["glb"].endswith("/detailed/wolf/fit/wolf_fit.glb"), coat)
            self.assertTrue(grown["texture"]["albedo_dir"].endswith("/detailed/wolf/fit/tex/wolf_fit" + coat), coat)
            self.assertEqual(grown["texture"].get("maps_of"), "wilds_wolf" if coat else None)
            # the grown wolf's relief would draw its muscles and stern eyes on the pup
            self.assertTrue(young["glb"].endswith("/detailed/wolf/cub/wolf_cub_fit.glb"), coat)
            self.assertTrue(young["texture"]["albedo_dir"].endswith("/detailed/wolf/cub/tex/wolf_cub" + coat), coat)
            self.assertEqual(young["texture"].get("maps_of"), "wilds_wolf_young" if coat else None)
            self.assertNotIn("texture_of", young)

    def test_stormcrest_wears_the_wolfs_new_body_with_a_relief_of_its_own(self):
        c = next(c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if c["name"] == "wilds_legend_stormcrest")
        self.assertTrue(c["glb"].endswith("/detailed/wolf/stormcrest/stormcrest_fit.glb"), c["glb"])
        self.assertTrue(c["texture"]["albedo_dir"].endswith("/detailed/wolf/stormcrest/tex/stormcrest_fit"), c["texture"]["albedo_dir"])
        self.assertNotIn("maps_of", c["texture"])  # its crystals have a place in all three pictures

    def test_every_young_animal_on_the_wolfs_skeleton_has_a_tail_on_its_bones(self):
        """In the older bodies the tail is shorter and its weights are the long tail's: the tip folds inside out."""
        young = {c["name"]: Path(c["glb"]) for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]
                 if "young" in c["name"] and "wolf_01" in c["hierarchy"]}
        self.assertEqual(len(young), 18)
        self.assertEqual({p.parent.name + "/" + p.name for p in young.values()}, {
            "bodies143/fox_cub_pale_lids.glb", "bodies141/fox_cub_lids.glb", "cub/wolf_cub_fit.glb", "bodies143/hyena_cub_lids.glb", "bodies143/jackal_cub_lids.glb"})

    def test_every_wolf_wears_the_detailed_body_also_young_and_in_armour(self):
        """One of the older bodies among them would change shape as it puts its armour on or grows up."""
        used = {}
        for name in ("beastmaster_wilds", "beastmaster_armour"):
            for c in json.loads((PACKS / f"{name}.json").read_text(encoding="utf-8"))["creatures"]:
                if "wolf" in c["name"] or "stormcrest" in c["name"]:
                    body = c["glb"].split("/detailed/wolf/")[-1]
                    used[body] = used.get(body, 0) + 1
        self.assertEqual(used, {"fit/wolf_fit.glb": 5, "cub/wolf_cub_fit.glb": 5, "stormcrest/stormcrest_fit.glb": 1,
                                "armour/wolf_fit_hide.glb": 8, "armour/wolf_fit_bone.glb": 8, "armour/wolf_fit_metal.glb": 8})

    def test_the_armoured_wolves_coats_share_the_relief_of_the_white_one(self):
        """The armour pack can be there without the wilds pack, so one of its own wolves brings the maps."""
        wolves = {c["name"]: c for c in json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"]}
        self.assertNotIn("maps_of", wolves["wolf_white_hide"]["texture"])
        for coat in ("black", "red", "frost"):
            self.assertEqual(wolves[f"wolf_{coat}_hide"]["texture"]["maps_of"], "wolf_white_hide", coat)
        for coat in ("white", "black", "red", "frost"):
            self.assertEqual(wolves[f"wolf_{coat}_hide"]["texture"]["size"], 1024, coat)

    def test_goat_ram_and_deer_can_close_their_eyes(self):
        lids = [Path(c["glb"]).name for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if c["glb"].endswith("_lids.glb")]
        hoofed = [n for n in lids if not n.startswith(("fox", "wolf", "legend_stormcrest", "hyena", "jackal"))]
        self.assertEqual({n: hoofed.count(n) for n in hoofed}, {"goat_lids.glb": 4, "ram_lids.glb": 4, "deer_lids.glb": 4})

    def test_every_fox_can_close_its_eyes(self):
        """Two lids: the red and the shadow fox have their eye at the same place in the picture; the arctic, silver and sand
        fox have it elsewhere, and one wider lid reaches over all three."""
        foxes = {c["name"]: Path(c["glb"]).name for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if "fox" in c["name"]}
        want = {"wilds_fox" + coat: "fox_lids.glb" for coat in ("", "_shadow")} | {"wilds_fox_" + coat: "fox_pale_lids.glb" for coat in ("arctic", "silver", "sand")}
        want |= {"wilds_fox_young" + n[len("wilds_fox"):]: g.replace("fox_", "fox_cub_") for n, g in want.items()}
        self.assertEqual(foxes, want)

    def test_every_hyena_and_jackal_can_close_its_eyes(self):
        """One lid for all four coats of each, the young ones too."""
        used = {}
        for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]:
            if "hyena" in c["name"] or "jackal" in c["name"]:
                used.setdefault(Path(c["glb"]).name, []).append("young" in c["name"])
        self.assertEqual(used, {"hyena_lids.glb": [False] * 4, "hyena_cub_lids.glb": [True] * 4, "jackal_lids.glb": [False] * 4, "jackal_cub_lids.glb": [True] * 4})

    def test_every_fox_has_the_body_whose_fur_lies_flat_round_the_front_legs(self):
        """bodies141 (bodies143 is made from it): the older bodies turn the chest's and armpit's fur inside out when a front leg folds."""
        foxes = [c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"] if "fox" in c["name"]]
        self.assertEqual(len(foxes), 10)
        self.assertEqual({Path(c["glb"]).parent.name for c in foxes}, {"bodies141", "bodies143"})

    def test_a_wolf_in_armour_has_the_mouth_too_model_and_texture_together(self):
        wolves = [c for c in json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"] if "wolf" in c["name"]]
        self.assertEqual(len(wolves), 24)
        for c in wolves:
            self.assertIn("/detailed/wolf/armour/", c["glb"], c["name"])
            for t in c["more_textures"]:
                if "albedo_dir" in t and "maps_of" not in t:
                    if "_metal" in c["name"]:  # iron.py's: metal_wolf's plates made anew, its mouth as it was
                        self.assertIn(t["albedo_dir"].split("/")[-1], ("metal_wolf_iron", "wolf_metal_worn_iron"), c["name"])
                    else:
                        self.assertIn("/mouths/tex/", t["albedo_dir"], c["name"])
        self.assertEqual(sum("albedo_dir" in t for c in wolves for t in c["more_textures"]), 6)  # three whole, three worn

    def test_a_bear_in_armour_wears_the_body_no_fur_shows_through(self):
        bears = [c for c in json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"] if "bear" in c["name"]]
        self.assertEqual(len(bears), 36)
        for c in bears:  # detailed/bear/armour: the armour laid on the bear of 60,000 triangles
            kind = c["name"].removesuffix("_worn").rsplit("_", 1)[1]
            self.assertTrue(c["glb"].endswith(f"/detailed/bear/armour/bear_fit_{kind}.glb"), c["name"])
            own = [t for t in c["more_textures"] if "albedo_dir" in t]  # the armour's picture, the first bear's in each state
            self.assertEqual([Path(t["albedo_dir"]).parts[-3:-1] for t in own],
                             [("armour", "tex")] if c["name"] in (f"bear_{kind}", f"bear_{kind}_worn") else [], c["name"])
        coats = {c["name"]: c["texture"] for c in bears if "texture" in c}
        self.assertEqual({n: (Path(t["albedo_dir"]).parts[-3:], t["size"], t.get("maps_of")) for n, t in coats.items()},
                         {f"bear{k}_hide": (("fit", "tex", f"bear_fit{k}"), 1024, "bear_hide" if k else None)
                          for k in ("", "_black", "_snow", "_cinnamon", "_honey")})

    def test_every_grown_bear_lioness_and_panther_has_the_detailed_body_and_the_relief_of_its_fur(self):
        """<animal>_fit holds the first coat's colours with a normal and a material map; the other coats share those maps."""
        for pack, animal, first, coats in (("bear", "bear", "beastmaster_bear", 1), ("wilds", "bear", "wilds_bear", 5),
                                           ("wilds", "lioness", "wilds_lioness", 4), ("wilds", "panther", "wilds_panther", 6)):
            all_ = json.loads((PACKS / f"beastmaster_{pack}.json").read_text(encoding="utf-8"))["creatures"]
            own = {c["name"]: c for c in all_ if c["name"] in detailed_names(animal)}
            self.assertEqual(len(own), coats, pack)
            for name, c in own.items():
                coat = name[len(first):]
                self.assertTrue(c["glb"].endswith(f"/detailed/{animal}/{fit_folder(animal)}/{animal}_fit.glb"), name)
                self.assertTrue(c["texture"]["albedo_dir"].endswith(f"/detailed/{animal}/{fit_folder(animal)}/tex/{animal}_fit{coat}"), name)
                self.assertEqual((c["texture"]["size"], c["texture"]["slot"]), (1024, 1), name)
                self.assertEqual(c["texture"].get("maps_of"), first if coat else None, name)
                self.assertEqual([t["slot"] for t in c["more_textures"]], [0], name)  # the mouth

    def test_the_young_bear_has_a_body_and_pictures_of_its_own_the_young_lioness_wears_the_grown_ones(self):
        cs = {c["name"]: c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]}
        for animal, folder in (("bear", "cub"), ("lioness", "cub3")):
            first = f"wilds_{animal}_young"
            for coat in (n[len(f"wilds_{animal}"):] for n in detailed_names(animal) if n.startswith("wilds_")):
                c = cs[first + coat]
                self.assertTrue(c["glb"].endswith(f"/detailed/{animal}/{folder}/{animal}_cub_fit.glb"), c["name"])
                if animal == "bear":
                    self.assertNotIn("texture_of", c)
                    self.assertTrue(c["texture"]["albedo_dir"].endswith(f"/detailed/{animal}/{folder}/tex/{animal}_cub{coat}"), c["name"])
                    self.assertEqual((c["texture"]["size"], c["texture"]["slot"]), (1024, 1), c["name"])
                    self.assertEqual(c["texture"].get("maps_of"), first if coat else None, c["name"])
                else:
                    self.assertNotIn("texture", c)
                    self.assertEqual(c["texture_of"], "wilds_lioness" + coat)
                self.assertEqual([t["slot"] for t in c["more_textures"]], [0], c["name"])  # the mouth
            self.assertEqual(sum(n.startswith(first) for n in cs), 5 if animal == "bear" else 4)

    def test_the_bison_has_a_body_and_pictures_of_its_own(self):
        cs = {c["name"]: c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]}
        first = "wilds_bison"
        self.assertEqual({n for n in cs if n.startswith(first)}, {first, first + "_white", first + "_black"})
        for coat in ("", "_white", "_black"):
            c = cs[first + coat]
            self.assertTrue(c["glb"].endswith("/detailed/bison/fit/bison_fit.glb"), c["name"])
            self.assertTrue(c["texture"]["albedo_dir"].endswith(f"/detailed/bison/fit/tex/bison_fit{coat}"), c["name"])
            self.assertEqual((c["texture"]["size"], c["texture"]["slot"]), (1024, 0), c["name"])
            self.assertEqual(c["texture"].get("maps_of"), first if coat else None, c["name"])

    def test_the_musk_ox_has_a_body_and_pictures_of_its_own(self):
        """All three coats wear the detailed body; the white and the dark one share the first one's relief."""
        cs = {c["name"]: c for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]}
        first = "wilds_muskox"
        self.assertEqual({n for n in cs if n.startswith(first)}, {first, first + "_white", first + "_dark"})
        for coat in ("", "_white", "_dark"):
            c = cs[first + coat]
            self.assertTrue(c["glb"].endswith("/detailed/muskox/fit/muskox_fit.glb"), c["name"])
            self.assertTrue(c["texture"]["albedo_dir"].endswith(f"/detailed/muskox/fit/tex/muskox_fit{coat}"), c["name"])
            self.assertEqual((c["texture"]["size"], c["texture"]["slot"]), (1024, 0), c["name"])
            self.assertEqual(c["texture"].get("maps_of"), first if coat else None, c["name"])

    def test_the_shaggy_animals_have_the_relief_of_their_fur(self):
        """<animal>_relief holds the animal's colours with a normal and a material map; its other coats share those maps."""
        cs = {c["name"]: c["texture"] for c in json.loads((PACKS / "beastmaster_wilds.json").read_text(encoding="utf-8"))["creatures"]
              if "texture" in c}
        coats = {"llama": [], "packllama": [], "legend_mossback": []}
        for animal, others in coats.items():
            first = "wilds_" + animal
            self.assertEqual(cs[first]["albedo_dir"], f"../../../analysis/models/wilds/tex/{animal}_relief")
            self.assertEqual({n for n in cs if n.startswith(first + "_")}, {f"{first}_{c}" for c in others}, animal)
            for c in others:
                self.assertEqual(cs[f"{first}_{c}"].get("maps_of"), first)

    def test_better_armour_steadies_the_beast(self):
        """Hide: a light hit no longer interrupts it. Bone: nor a medium one. Metal: a heavy one only as long as a medium
        one did. Worn armour steadies it like the next one down."""
        overlay = ("a6a6ee90-df38-40ee-8e58-fd144e6aef84", "00000000-0000-0000-0000-000000000000")  # flinches, goes on
        short = ("00000000-0000-0000-0000-000000000000", "068c2b50-ca02-45d9-b918-5c16fd06e04b")  # the game's stagger
        want = [{}, {"Light": overlay}, {"Light": overlay, "Medium": overlay}, {"Light": overlay, "Medium": overlay, "Heavy": short}]
        for c in json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"]:
            name = c["name"].removesuffix("_worn")
            tier = ("hide", "bone", "metal").index(name.rsplit("_", 1)[1]) + 1 - c["name"].endswith("_worn")
            fields = {f"hitReaction{hit}.{field}": v for hit, both in want[tier].items()
                      for field, v in zip(("hitReactionOverlay", "hitSequence"), both)}
            self.assertEqual(c.get("template_set", {}).get("HitReactionBehavior", {}), fields, c["name"])

    def test_a_worn_body_is_the_whole_one_with_new_colours_only(self):
        pack = json.loads((PACKS / "beastmaster_armour.json").read_text(encoding="utf-8"))["creatures"]
        whole = {c["name"]: c for c in pack if not c["name"].endswith("_worn")}
        worn = {c["name"].removesuffix("_worn"): c for c in pack if c["name"].endswith("_worn")}
        self.assertEqual(list(whole), list(worn))
        painted = set()
        for name, w in worn.items():
            c = whole[name]
            for k in set(c) - {"name", "template_name", "model_guid", "template_guid", "texture", "texture_of", "more_textures", "own_proportions", "template_set"}:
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
                    # the white one in armour: the same colours beside its own copy of the maps
                    coats.setdefault(coat, set()).add(Path(c["texture"]["albedo_dir"]).name.removesuffix("_maps"))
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
            camel = Path(c["glb"]).stem == "camel"  # made from the one of mouths3
            self.assertEqual(folder == "bodies142b" and camel, c["name"] == "wilds_camel", c["name"])
            bear = "bear" in c["name"] or "mossback" in c["name"]
            cat = folder == "bodies139" and Path(c["glb"]).stem in ("lioness", "lioness_cub", "lynx", "lynx_cub")
            self.assertEqual((folder in ("mouths2", "cat_paws", "fromsculpt", "sunmane") or c["name"] in detailed_names("lioness") + detailed_names("panther") or c["name"].startswith("wilds_lioness_young") or cat or Path(c["glb"]).stem in ("fox_lids", "fox_cub_lids", "fox_pale_lids", "fox_cub_pale_lids", "lizard")) and not bear, kind is not None, c["name"])
            if kind == "lizard":  # one material: the mouth is in the lizard's own picture, in every coat
                self.assertNotIn("more_textures", c)
                self.assertRegex(c["texture"]["albedo_dir"], "/mouths2/tex/lizard$|/sharper/tex/lizard_[a-z]+$")
                self.assertEqual(Path(c["glb"]).name, "lizard.glb")  # shut in the crocodile's walk and run
            elif kind:
                (inside,) = c["more_textures"]
                self.assertEqual(inside["slot"], 1 if kind == "fox" else 0, c["name"])  # a cat's skin wears slot 1
                self.assertEqual("albedo_dir" in inside, c["name"] in ("wilds_fox", "wilds_panther"), c["name"])
            if kind:
                used.append(c["name"])
        self.assertEqual(len(used), 50)


class SnakesSleep(unittest.TestCase):
    """The snakes play a copy of the wolf's graph. Its sleep is a state of its own: down once, asleep (a loop), up."""
    ROLES = {"2ecd740f-f26d-469f-8a33-33a5ca953f54": "sleep_start", "facc6c58-47c8-43dd-98af-854435054b66": "sleep",
             "0e0ed7a6-5c09-4314-8945-4a9fe89425d4": "sleep_end"}
    # the snakes' spine: metres behind the head's joint, the axis' height over the ground, the skin's half width
    BODY = [(0.0, .043, .060), (.1, .040, .057), (.3, .041, .060), (.5, .046, .069), (.7, .054, .079), (.9, .061, .090),
            (1.1, .067, .099), (1.3, .072, .107), (1.6, .078, .114), (1.88, .080, .117), (2.3, .081, .118), (2.72, .078, .114),
            (3.0, .072, .105), (3.32, .064, .092), (3.63, .054, .077), (3.95, .042, .059), (4.27, .028, .039), (4.584, .014, .019),
            (4.742, .004, .005)]

    @classmethod
    def setUpClass(cls):
        pack = json.loads((PACKS / "beastmaster_beasts.json").read_text(encoding="utf-8"))
        cls.snakes = [c["new_skeleton"] for c in pack["creatures"] if "snake" in c["name"]]
        clips = cls.snakes[0]["clips"]
        front, back = [k / 10 for k in range(16, -1, -1)], [1.6 + k * .1571 for k in range(21)]
        at = lambda i, s: sc.curve([[b[0], b[i]] for b in cls.BODY])(s)
        one, still = (1.0, 1.0, 1.0), (0.0, 0.0, 0.0, 1.0)
        names, parents, rest = ["root"], [None], [(still, (0.0, 0.0, 0.0), one)]
        for chain, name in ((front, "neck"), (back, "back")):
            for i, s in enumerate(chain):
                parents.append(len(names) - 1 if i else (0 if name == "neck" else 1))
                names.append("hub" if name == "neck" and i == 0 else "head" if name == "neck" and s == 0 else
                             "back_%02d" % i if name == "back" else "neck_%02d" % round(s * 10))
                last = chain[i - 1] if i else (0.0 if name == "neck" else 1.6)
                y = at(1, s) - (at(1, last) if i or name == "back" else 0.0)
                rest.append((still, (0.0, y, (last - s) if i or name == "back" else 0.0), one))
        for n in ["jaw", "fangs"] + ["breath_%d" % i for i in range(10)]:
            names.append(n)
            parents.append(names.index("head"))
            rest.append((still, (0.0, 0.0, 0.0), one))
        cls.sk = {"names": names, "parents": parents, "rest": rest}
        spec = lambda n: {**clips[n]["serpent"], "tail": "back_20", "layers": []}
        cls.frames = {n: sc.poses(cls.sk, spec(n), 10)[0] for n in cls.ROLES.values()}
        cls.frames["idle"] = sc.poses(cls.sk, spec("idle"), 10)[0]
        cls.width = staticmethod(lambda s: at(2, s) if s >= 0 else .108)
        cls.high = staticmethod(lambda s: at(1, s) if s >= 0 else .043)

    def body(self, frame):
        """[(s, (x, y, z))] every 5 cm along the body and the skull (0.34 m in front of the spine)."""
        w = osk.world(frame, self.sk["parents"])
        rig = sc.Rig(self.sk, "head", "hub", "back_20")
        pts = [(s, w[j][1]) for s, j in zip(rig.s, rig.joints)]
        ahead = osk.qrot(w[rig.joints[0]][0], (0.0, 0.0, 1.0))
        out = [(-d, tuple(p + d * a for p, a in zip(pts[0][1], ahead))) for d in (.3, .25, .2, .15, .1, .05)]
        for (a, p), (b, q) in zip(pts, pts[1:]):
            n = max(1, int(round((b - a) / .05)))
            out += [(a + (b - a) * k / n, tuple(u + (v - u) * k / n for u, v in zip(p, q))) for k in range(n)]
        return out

    def test_every_snake_has_a_sleep_in_the_places_of_the_wolfs(self):
        self.assertEqual(len(self.snakes), 4)
        for ns in self.snakes:
            for guid, clip in self.ROLES.items():
                self.assertEqual(ns["roles"][guid], clip)
                self.assertEqual(ns["clips"][clip], self.snakes[0]["clips"][clip])
            self.assertEqual([r for r in ns["roles"].values() if r.startswith("sleep")].__len__(), 3)
        self.assertTrue(self.snakes[0]["clips"]["sleep"]["serpent"]["loop"])

    def test_it_goes_from_lying_to_its_coil_and_back_without_a_jump(self):
        far = lambda a, b: max(math.dist(p[1], q[1]) for p, q in zip(self.body(a), self.body(b)))
        f = self.frames
        for a, b in ((f["idle"][0], f["sleep_start"][0]), (f["sleep_start"][-1], f["sleep"][0]), (f["sleep"][0], f["sleep"][-1]),
                     (f["sleep"][0], f["sleep_end"][0]), (f["sleep_end"][-1], f["idle"][0])):
            self.assertLess(far(a, b), .015)

    def test_asleep_it_is_a_flat_coil_of_about_two_turns_with_the_head_on_top(self):
        for frame in self.frames["sleep"]:
            body = self.body(frame)
            xs, zs = [p[0] for _, p in body], [p[2] for _, p in body]
            self.assertLess(max(max(xs) - min(xs), max(zs) - min(zs)), 1.0)
            turned, way = 0.0, None
            for (a, p), (_, q) in zip(body, body[1:]):
                now = math.atan2(p[0] - q[0], p[2] - q[2])
                turned += 0.0 if way is None else (now - way + math.pi) % (2 * math.pi) - math.pi
                way = now
            self.assertTrue(1.8 < abs(turned) / (2 * math.pi) < 2.8, turned)
            for s, p in body:
                if s > .7:
                    self.assertAlmostEqual(p[1], self.high(s), delta=.004)  # on the ground
            self.assertGreater(min(p[1] for s, p in body if s < .1), .16)  # the head on the rings

    def test_no_part_of_it_goes_through_another_and_none_into_the_ground(self):
        for name in self.ROLES.values():
            for i, frame in enumerate(self.frames[name]):
                body = self.body(frame)
                for k, (s, p) in enumerate(body):
                    self.assertGreater(p[1], self.high(s) - .004, (name, i, s))
                    for t, q in body[k + 1:]:
                        if t - s < .42:
                            continue
                        side = math.hypot(p[0] - q[0], p[2] - q[2]) / (self.width(s) + self.width(t))
                        up = p[1] - q[1]
                        touch = self.high(s) + 1.29 * self.high(t) if up > 0 else 1.29 * self.high(s) + self.high(t)
                        self.assertGreater(math.hypot(side, up / touch), .97, (name, i, s, t))


if __name__ == "__main__":
    unittest.main()
