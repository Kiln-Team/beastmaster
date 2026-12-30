"""mods/beastmaster/species_wilds.lua (the wilds pack's beasts and the game creatures they replace) against the pack,
tools/models/packs/beastmaster_wilds.json: the GUIDs and scales are the pack's, never made up."""
import json
import pathlib
import shutil
import subprocess
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]

DUMP = r"""
package.path = FOLDER .. "/?.lua;" .. package.path
local w = require("species_wilds")
for _, b in ipairs(w.beasts) do
  print(string.format("beast %s %s %s %.4f %s", b.id, b.creature, b.template, b.scale, tostring(b.wilds)))
end
for _, k in ipairs(w.kinds) do
  print(string.format("kind %s %s %s %s", k.id, k.graph, k.faction, k.model))
  for _, label in ipairs({ "animals", "coats", "legends" }) do
    for _, e in ipairs(k[label] or {}) do print(string.format("pool %s %s %s %s", k.id, label, e.name, e.template)) end
  end
end
local sp = require("species")
for _, s in ipairs(sp.list) do
  print(string.format("species %s %s", s.id, s.colour_of or s.rare_of or "-"))
  if s.legend then print(string.format("legend %s %s", s.id, s.creature)) end
  if s.bred then print(string.format("bred %s %s", s.id, s.creature)) end
  if s.young then print(string.format("young %s %s %s", s.id, tostring(s.creature), s.young)) end
  for tier, t in pairs(s.armoured or {}) do print(string.format("armoured %s %s %d %s", s.id, tostring(s.creature), tier, t)) end
  for tier, t in pairs(s.worn or {}) do print(string.format("worn %s %s %d %s", s.id, tostring(s.creature), tier, t)) end
  if s.wilds then print(string.format("also %s %s %s %s", s.id, s.template, s.graph, tostring(s.also))) end
  if s.carrier then print(string.format("carrier %s %s %.4f %s", s.id, s.template, s.scale, tostring(s.harness))) end
end
"""


def pack_creatures(name="beastmaster_wilds"):
    pack = json.loads((REPO / "tools" / "models" / "packs" / f"{name}.json").read_text(encoding="utf-8"))
    out = {}
    for c in pack["creatures"]:
        scale = 1.0
        for t in c.get("template_add", []):
            if t.get("type") == "ScaleComponent":
                scale = t["value"]["uniformScale"]
        out[c["name"]] = (c["template_guid"], scale)
    return out


@unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
class SpeciesWildsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = (REPO / "mods" / "beastmaster").as_posix()
        code = 'FOLDER = "%s"\n' % folder + DUMP
        out = subprocess.run(["lua", "-e", code], capture_output=True, text=True, timeout=60,
                             stdin=subprocess.DEVNULL)
        if out.returncode != 0:
            raise AssertionError(out.stdout + out.stderr)
        cls.lines = [line.split() for line in out.stdout.splitlines()]
        cls.pack = pack_creatures()

    def test_every_beast_is_a_pack_creature_with_its_template_and_scale(self):
        beasts = [line for line in self.lines if line[0] == "beast"]
        self.assertEqual(len(beasts), 45)  # 20, 9 bred coats, 4 legends, and the lion, lioness, hyena and jackal with two coats each
        for _, sid, creature, template, scale, wilds in beasts:
            with self.subTest(beast=sid):
                self.assertIn(creature, self.pack)
                self.assertEqual(template, self.pack[creature][0])
                self.assertAlmostEqual(float(scale), self.pack[creature][1], places=4)
                self.assertEqual(wilds, "true")

    def test_a_beast_names_the_graph_copy_its_pack_gives_it_and_the_games_beside_it(self):
        """`graph` the game's (its ability, pack tactic and lunge go by it, and an old pack runs it), `also` the copy."""
        pack = json.loads((REPO / "tools" / "models" / "packs" / "beastmaster_wilds.json").read_text(encoding="utf-8"))
        first = {c["name"]: c["own_proportions"] for c in pack["creatures"] if "of" not in c.get("own_proportions", {"of": 0})}
        def copy(c):
            own = c.get("own_proportions")
            return c.get("clip_speeds") or own and dict(first[own.get("of") or c["name"]], **own)
        cfg = {c["template_guid"]: copy(c) for c in pack["creatures"]}
        young = {line[1]: line[3] for line in self.lines if line[0] == "young"}
        copies = set()
        for _, sid, template, graph, also in (line for line in self.lines if line[0] == "also"):
            for t in [template] + ([young[sid]] if sid in young else []):
                with self.subTest(beast=sid, template=t):
                    if cfg[t]:
                        self.assertEqual((graph, also), (cfg[t]["graph"], cfg[t]["graph_guid"]))
                        copies.add(also)
                    else:
                        self.assertEqual(also, "nil")
        self.assertEqual(len(copies), 5)  # the jackals', the foxes', the lynxes', the cats', the bears'
        tuned = {c["name"]: c["clip_speeds"]["graph_guid"] for c in pack["creatures"] if "clip_speeds" in c}
        self.assertEqual((len(tuned), len(set(tuned.values()))), (27, 6))  # with the lizards', the camel's, the pack llama's, the antelopes'

    def test_every_bear_is_known_on_every_graph_it_ran_and_runs(self):
        """A bear runs the game's graph (packs before the rolling paws), its pack's copy, or in armour the armour pack's."""
        def graph(name):
            pack = json.loads((REPO / "tools" / "models" / "packs" / f"beastmaster_{name}.json").read_text(encoding="utf-8"))
            return next(c["own_proportions"]["graph_guid"] for c in pack["creatures"] if c.get("own_proportions", {}).get("paws") and
                        "bear" in c["name"])
        game, bear, wild, armour = "9c1b120e-4901-495c-9cc0-5de134fbe140", graph("bear"), graph("wilds"), graph("armour")
        self.assertEqual(len({game, bear, wild, armour}), 4)
        code = """package.path = "%s/?.lua;" .. package.path
local sp = require("species")
for g in ("%s"):gmatch("%%S+") do
  local s = sp.of(g:upper(), 6, 1.4, true)
  io.write(s and s.id or "none")
  for _, id in ipairs({ "bear", "brown_bear", "honey_bear", "mossback", "lion", "tiger", "lynx" }) do
    io.write(" ", sp.by_id(id) and tostring(sp.runs(sp.by_id(id), g)) or id)
  end
  io.write("\\n")
end""" % ((REPO / "mods" / "beastmaster").as_posix(), " ".join((game, bear, wild, armour)))
        out = subprocess.run(["lua", "-e", code], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        self.assertEqual([line.split() for line in out.stdout.splitlines()],
                         [["bear"] + ["true"] * 7, ["bear", "true"] + ["false"] * 6,
                          ["none", "false", "true", "true", "true", "false", "false", "false"],
                          ["bear", "true", "true", "true", "false", "false", "false", "false"]], out.stderr)

    def test_every_cat_and_bear_shares_its_kinds_skeleton_and_clips(self):
        """Two sets of clips in the wilds pack, one in the armour pack: coats, young ones and legends name the first."""
        for name, sets, count in (("wilds", 2, 47), ("armour", 1, 36), ("bear", 1, 1)):
            pack = json.loads((REPO / "tools" / "models" / "packs" / f"beastmaster_{name}.json").read_text(encoding="utf-8"))
            ours = [c for c in pack["creatures"] if "sabretooth" in c["source_model_json"]]
            first = {c["name"]: c["own_proportions"] for c in ours if c["own_proportions"].get("paws")}
            with self.subTest(pack=name):
                self.assertEqual((len(ours), len(first)), (count, sets))
                self.assertTrue(all(c["name"] in first or c["own_proportions"]["of"] in first for c in ours))

    def test_the_mules_share_one_skeleton_and_only_the_pack_mule_wears_gear(self):
        """A mule does not stand as the cat-deer does: own proportions, stored once for the four of them."""
        pack = json.loads((REPO / "tools" / "models" / "packs" / "beastmaster_wilds.json").read_text(encoding="utf-8"))
        mules = {c["name"]: c for c in pack["creatures"] if c["name"] in ("wilds_mule", "wilds_mule_grey", "wilds_mule_black",
                                                                       "wilds_packmule")}
        first = mules["wilds_mule"]
        self.assertEqual(len(mules), 4)
        wild = [c for n, c in mules.items() if n != "wilds_packmule"]
        self.assertEqual({pathlib.PurePosixPath(c["glb"]).name for c in wild}, {"mule.glb"})  # no gear on a wild one
        self.assertEqual(pathlib.PurePosixPath(mules["wilds_packmule"]["glb"]).name, "packmule.glb")
        self.assertEqual({pathlib.PurePosixPath(c["texture"]["albedo_dir"]).name for c in wild},
                         {"wild_mule", "wild_mule_grey", "wild_mule_black"})
        games = {c["clip_speeds"]["graph_guid"] for c in pack["creatures"] if "clip_speeds" in c}
        for name, c in mules.items():
            with self.subTest(mule=name):
                self.assertNotIn("clip_speeds", c)
                own = c["own_proportions"]
                self.assertNotIn(own.get("graph_guid"), games)  # a graph copy on another skeleton
                if c is not first:
                    self.assertEqual(own["of"], "wilds_mule")
        self.assertNotEqual(mules["wilds_packmule"]["own_proportions"]["graph_guid"], first["own_proportions"]["graph_guid"])

    def test_the_oldest_animals_wear_the_mended_bodies(self):
        """All coats of a kind share one body, and the mules' knees fold outwards when they lie."""
        pack = json.loads((REPO / "tools" / "models" / "packs" / "beastmaster_wilds.json").read_text(encoding="utf-8"))
        glbs = {c["name"]: pathlib.PurePosixPath(c["glb"]).parts[-2:] for c in pack["creatures"]}
        for name in ("antelope", "camel", "lizard", "mule", "packllama", "packmule"):
            ours = {g for n, g in glbs.items() if n.startswith("wilds_" + name)}
            folder = "bodies143" if name == "bison" else "bodies142b"  # bodies143: the bison with two horns
            self.assertEqual(ours, {(folder, name + ".glb")})
        side = next(c for c in pack["creatures"] if c["name"] == "wilds_mule")["own_proportions"]["sidecar"]
        self.assertEqual(pathlib.PurePosixPath(side).parts[-2:], ("bodies143", "mule_own3.json"))
        path = REPO / "tools" / "models" / "packs" / side
        if not path.exists():
            self.skipTest("the bodies are not in the public repository")
        legs = json.loads(path.read_text(encoding="utf-8"))["motion"]["legs"]
        self.assertEqual([leg["lying"][0] for leg in legs if "lying" in leg], [-1, 1])
        self.assertTrue(all(leg["lying"][2] < 0 for leg in legs if "lying" in leg))  # and backwards: no knee on the back

    def test_a_beast_on_a_graph_copy_of_its_own_is_no_other_kind(self):
        """`also`: the pack's own copy of the game's graph. By graph and size a wilds beast is nothing (replace.lua knows
        them), on the copy as on the game's graph; another beast on that graph at another size still is what it is."""
        code = """package.path = "%s/?.lua;" .. package.path
local w = require("species_wilds")
local fox
for _, b in ipairs(w.beasts) do if b.id == "fox" then fox = b end end
fox.also = "c0b1"
local sp = require("species")
sp.list[#sp.list + 1] = { id = "other", name = "Other", graph = "c0b1", factions = { [6] = true } }
local function of(graph, scale, has) local s = sp.of(graph, 6, scale, has) return s and s.id or "none" end
print(of(fox.graph, fox.scale, true), of("C0B1", fox.scale, true), of("C0B1", fox.scale * sp.ALPHA, true), of("C0B1", 1, false))
""" % (REPO / "mods" / "beastmaster").as_posix()
        out = subprocess.run(["lua", "-e", code], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        self.assertEqual(out.stdout.split(), ["none", "none", "none", "other"], out.stderr)

    def test_every_beast_has_a_young_one_in_its_own_coat(self):
        pack = json.loads((REPO / "tools" / "models" / "packs" / "beastmaster_wilds.json").read_text(encoding="utf-8"))
        by_template = {c["template_guid"]: c for c in pack["creatures"]}
        young = {line[1]: line[2:] for line in self.lines if line[0] == "young"}
        legends = {line[1] for line in self.lines if line[0] == "legend"}
        self.assertEqual(len(legends), 4)  # none of them is ever young
        self.assertEqual(set(young), {line[1] for line in self.lines if line[0] == "beast"} - legends | {"wolf"})
        for sid, (creature, template) in young.items():
            with self.subTest(beast=sid):
                c = by_template[template]
                self.assertIn("_young", c["name"])
                grown = "wilds_wolf" if sid == "wolf" else creature.replace("wilds_lion_", "wilds_lioness_")
                grown = "wilds_lioness" if grown == "wilds_lion" else grown
                if "texture" in c:  # pictures of its own, painted for this coat
                    kind, _, coat = c["name"].removeprefix("wilds_").partition("_young")
                    folder = pathlib.PurePosixPath(c["texture"]["albedo_dir"]).name
                    self.assertIn(folder, (kind + coat, kind + "_cub" + coat))
                    self.assertEqual(grown, "wilds_" + kind + coat)
                else:
                    self.assertEqual(c["texture_of"], grown)
                self.assertEqual(self.pack[c["name"]][1], self.pack[grown][1])

    def test_the_armoured_bodies_are_those_of_the_armour_pack_and_the_other_way_round(self):
        tiers = {1: "hide", 2: "bone", 3: "metal"}
        listed = {}
        for look, sid, creature, tier, template in (line for line in self.lines if line[0] in ("armoured", "worn")):
            with self.subTest(beast=sid, tier=tier, look=look):
                self.assertNotIn(template, listed)  # each coat has a body of its own
                name = "beastmaster_bear" if sid == "bear" else creature.removeprefix("wilds_")
                listed[template] = f"{name}_{tiers[int(tier)]}" + ("_worn" if look == "worn" else "")
        self.assertEqual(listed, {t: name for name, (t, _) in pack_creatures("beastmaster_armour").items()})

    def test_an_armoured_body_is_its_plain_creature_with_armour_on(self):
        def read(name):
            path = REPO / "tools" / "models" / "packs" / f"{name}.json"
            return json.loads(path.read_text(encoding="utf-8"))["creatures"]
        plain = {c["name"]: c for c in read("beastmaster_wilds") + read("beastmaster_bear")}
        bodies = {c["name"]: c for c in read("beastmaster_armour")}
        guids = [c[k] for c in plain.values() for k in ("template_guid", "model_guid")]
        for c in bodies.values():
            with self.subTest(name=c["name"]):
                name = c["name"].removesuffix("_worn").rsplit("_", 1)[0]
                p = plain[name if name == "beastmaster_bear" else "wilds_" + name]
                for k in ("source_model_guid", "source_model_json", "source_template", "hierarchy", "template_add"):
                    self.assertEqual(c[k], p[k])  # the same skeleton, clips, graph and scale
                if "bear" in name:  # the same paws, on this pack's own copies
                    paws = lambda c, all_: (c if "paws" in c["own_proportions"] else all_[c["own_proportions"]["of"]])["own_proportions"]["paws"]
                    self.assertEqual(paws(c, bodies), paws(p, plain))
                coat = (bodies[c["texture_of"]] if "texture_of" in c else c)["texture"]
                self.assertEqual(coat["slot"], p["texture"]["slot"])
                if "texture" in c:
                    # the same coat; a "_maps" folder holds that coat's colours with the maps of the first animal
                    of = lambda d: pathlib.PurePosixPath(d).name
                    self.assertEqual(of(coat["albedo_dir"]).removesuffix("_maps"), of(p["texture"]["albedo_dir"]))
                self.assertNotIn(coat["slot"], [t["slot"] for t in c["more_textures"]])
                guids += [c["template_guid"], c["model_guid"]]
        self.assertEqual(len(guids), len(set(guids)))

    def test_a_bred_coat_is_never_met_in_the_wild(self):
        bred = {line[1]: line[2] for line in self.lines if line[0] == "bred"}
        self.assertEqual(len(bred), 9)
        self.assertFalse(set(bred.values()) & {line[3] for line in self.lines if line[0] == "pool"})

    def test_every_pool_entry_is_a_pack_creature_with_its_template(self):
        pools = [line for line in self.lines if line[0] == "pool"]
        self.assertGreater(len(pools), 30)
        for _, kind, label, name, template in pools:
            with self.subTest(kind=kind, name=name):
                self.assertIn(name, self.pack)
                self.assertEqual(template, self.pack[name][0])

    def test_the_llama_and_the_plain_wolf_never_replace_a_game_creature(self):
        names = {line[3] for line in self.lines if line[0] == "pool"}
        self.assertNotIn("wilds_llama", names)
        self.assertNotIn("wilds_camel", names)  # a pack beast, never wild
        self.assertNotIn("wilds_wolf", names)

    def test_the_game_kinds(self):
        kinds = {line[1] for line in self.lines if line[0] == "pool"}
        self.assertEqual(kinds, {"wolf", "sabretooth", "snow_sabretooth", "goat", "mountain_goat", "yak", "catdeer",
                                 "crocodile", "scorpion", "fire_scorpion"})

    def test_the_desert_animals_live_where_the_desert_scorpions_do(self):
        # the lion, lioness and hyena take the place of the game's desert scorpions, and of no wolf or sabretooth
        kinds = {}
        for line in self.lines:
            if line[0] == "pool":
                kinds.setdefault(line[3], set()).add(line[1])
        for name in ("wilds_lion", "wilds_lion_white", "wilds_lion_dark", "wilds_lioness", "wilds_lioness_white",
                     "wilds_lioness_dark", "wilds_hyena", "wilds_hyena_brown", "wilds_hyena_pale"):
            with self.subTest(name=name):
                self.assertEqual(kinds.get(name), {"scorpion", "fire_scorpion"})

    def test_each_desert_scorpion_model_has_a_kind(self):
        # a hosted game names the model, and a model no kind has is another creature: both of the game's scorpions
        # (Enemy_Wildbeast_Scorpion_hook 008cb5a3, Enemy_Wildbeast_Scorpion_Fire ace9ce59) need their own kind
        models = {line[4] for line in self.lines if line[0] == "kind" and line[2] == "65266acc-2b4b-4dc6-b7f6-d833efdea7e7"}
        self.assertEqual(models, {"008cb5a3-aa21-4932-a77b-14017e6089ff", "ace9ce59-fd58-4f12-b05d-2209db6cbf70"})

    def test_the_wild_ox_stands_in_for_the_yak(self):
        pools = {line[3]: line[1] for line in self.lines if line[0] == "pool"}
        for name in ("wilds_ox", "wilds_ox_white", "wilds_ox_black", "wilds_ox_red"):
            with self.subTest(name=name):
                self.assertEqual(pools.get(name), "yak")


    def test_the_second_set_stands_in_for_the_game_creatures_it_was_fitted_on(self):
        pools = {}  # the first kind each creature stands in for (the fire scorpion shares the scorpion's pool)
        for line in self.lines:
            if line[0] == "pool":
                pools.setdefault(line[3], (line[1], line[2]))
        want = {
            "wilds_hyena": ("scorpion", "animals"), "wilds_hyena_brown": ("scorpion", "coats"),
            "wilds_hyena_pale": ("scorpion", "coats"), "wilds_jackal": ("wolf", "animals"),
            "wilds_jackal_dark": ("wolf", "coats"), "wilds_jackal_silver": ("wolf", "coats"),
            "wilds_lion": ("scorpion", "animals"), "wilds_lion_white": ("scorpion", "coats"),
            "wilds_lion_dark": ("scorpion", "coats"),
            "wilds_ibex": ("goat", "animals"), "wilds_ibex_white": ("goat", "coats"),
            "wilds_ibex_dark": ("goat", "coats"),
            "wilds_bison": ("yak", "animals"), "wilds_bison_white": ("yak", "coats"),
            "wilds_bison_black": ("yak", "coats"), "wilds_muskox": ("yak", "animals"),
            "wilds_antelope": ("catdeer", "animals"), "wilds_antelope_sable": ("catdeer", "coats"),
            "wilds_antelope_white": ("catdeer", "coats"), "wilds_mule": ("catdeer", "animals"),
            "wilds_mule_grey": ("catdeer", "coats"), "wilds_mule_black": ("catdeer", "coats"),
            "wilds_lizard": ("crocodile", "animals"),
            "wilds_muskox_white": ("yak", "coats"), "wilds_muskox_dark": ("yak", "coats"),
            "wilds_lizard_green": ("crocodile", "coats"), "wilds_lizard_sand": ("crocodile", "coats"),
            "wilds_lizard_black": ("crocodile", "coats"),
            "wilds_lioness": ("scorpion", "animals"), "wilds_lioness_white": ("scorpion", "coats"),
            "wilds_lioness_dark": ("scorpion", "coats"),
        }
        for name, where in want.items():
            with self.subTest(name=name):
                self.assertEqual(pools.get(name), where)


    def test_the_pack_beasts_are_the_pack_creatures_with_their_template_and_size(self):
        carriers = {line[1]: line[2:] for line in self.lines if line[0] == "carrier"}
        want = {"packllama": ("wilds_packllama", "Item_Beastmaster_Llama_Harness"),
                "packcamel": ("wilds_camel", "Item_Beastmaster_Camel_Saddle"),
                "packmule": ("wilds_packmule", "Item_Beastmaster_Mule_Harness")}
        self.assertEqual(set(carriers), set(want))
        for sid, (creature, harness) in want.items():
            with self.subTest(carrier=sid):
                template, scale, item = carriers[sid]
                self.assertEqual(template, self.pack[creature][0])
                self.assertAlmostEqual(float(scale), self.pack[creature][1], places=4)
                self.assertEqual(item, harness)

    def test_the_portraits_players_need_most_come_first(self):
        # Kiln draws the first 32 pictures of all mods' lists together (native/plugins/emf/src/api_portraits.cpp, wanted())
        def portraits(mod):
            return json.loads(mod.read_text(encoding="utf-8")).get("portraits", [])

        mods = REPO / "mods"
        ours = [p["key"].removeprefix("beastmaster.") for p in portraits(mods / "beastmaster" / "mod.json")]
        others = sum(len(portraits(m)) for m in mods.glob("*/mod.json") if m.parent.name != "beastmaster")
        species = {line[1]: line[2] for line in self.lines if line[0] == "species"}
        self.assertEqual(sorted(ours), sorted(species))
        legends = [line[1] for line in self.lines if line[0] == "legend"]
        bred = {line[1] for line in self.lines if line[0] == "bred"}
        families = {sid for sid, of in species.items() if of == "-"}
        self.assertEqual(len(legends), 4)
        first = len(legends) + len(families)  # the brown bear is a family of its own here
        self.assertEqual(set(legends) | families, set(ours[:first]))
        # then the coats of the animals met most: the snow's and the snakes' come most often, and wolves live near the start
        coats = ["snow_bear", "snow_leopard", "snow_lynx", "crimson_snake", "white_wolf", "black_wolf", "red_wolf",
                 "arctic_fox"]
        self.assertEqual(ours[first:first + len(coats)], coats)
        self.assertLessEqual(first + len(coats), 32 - others)
        self.assertEqual(set(ours[-len(bred):]), bred)


if __name__ == "__main__":
    unittest.main()
