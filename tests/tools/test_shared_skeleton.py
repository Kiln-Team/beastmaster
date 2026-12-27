"""make_mod's own_proportions "of" and "speeds": colour versions of a creature on a skeleton of its own store the model,
the skeleton and the clips once, and each may play them at its own pace; other packs are written as before."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "models"))
sys.path.insert(0, HERE)
import make_mod  # noqa: E402
import test_models_encode as tme  # noqa: E402

BLACK = "44444444-4444-4444-8444-444444444445"
WALK = "aaaaaaaa-0000-4000-8000-000000000001"
OWN = {"sidecar": "own.json", "skeleton_guid": "22222222-2222-4222-8222-222222222222", "reference_clip": "rest",
       "clips": "beast_*.json", "graph": "33333333-3333-4333-8333-333333333333",
       "graph_guid": "44444444-4444-4444-8444-444444444444"}


def pack(second):
    bear = dict(tme.BEAR, own_proportions=dict(OWN), hierarchy="h", glb="a.glb", source_model_json="s")
    return [bear, dict(bear, name="black", model_guid="m-2", template_guid="t-2", template_name="Black", own_proportions=second)]


class SharedSkeleton(unittest.TestCase):
    def test_the_model_is_shared_with_the_one_it_names_only(self):
        self.assertEqual(make_mod.shared_geometry(pack({"of": "beast_bear", "graph_guid": BLACK})), {"black": "beast_bear"})
        self.assertEqual(make_mod.shared_geometry(pack(dict(OWN))), {})
        # the same model file on the game's skeleton is stored on its own: its joints stand elsewhere
        plain = pack({"of": "beast_bear"})
        del plain[1]["own_proportions"]
        self.assertEqual(make_mod.shared_geometry(plain), {})

    def test_the_listing(self):
        filled = make_mod.with_shared_skeletons(pack({"of": "beast_bear", "graph_guid": BLACK, "speeds": {WALK.upper(): 1.2}}))
        first, second = (make_mod.listing_entry(c) for c in filled)
        self.assertEqual(second["skeleton"], {"guid": OWN["skeleton_guid"], "of": "beast_bear"})
        self.assertEqual(second["animation"], {"graph": OWN["graph"], "graph_guid": BLACK, "own_speeds": {WALK: 1.2}})
        self.assertNotIn("own_speeds", first["animation"])

    def test_what_is_wrong_is_said(self):
        with self.assertRaises(SystemExit) as e:
            [make_mod.listing_entry(c) for c in make_mod.with_shared_skeletons(pack({"of": "nobody", "graph_guid": BLACK}))]
        self.assertIn("nobody" if "nobody" in str(e.exception) else "no earlier creature", str(e.exception))
        two = make_mod.with_shared_skeletons(pack({"of": "beast_bear", "speeds": {WALK: 1.2}}))
        with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit) as e:
            make_mod.write_scripts(d, {"id": "t"}, [make_mod.listing_entry(c) for c in two])
        self.assertIn("graph copy", str(e.exception))

    def run_two(self, second, **env):
        d, src = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        self.addCleanup(shutil.rmtree, src, True)
        tme.MakeModTests.own_mod(self, d, src)  # the first one's files
        listing = [make_mod.listing_entry(c) for c in make_mod.with_shared_skeletons(pack(second))]
        listing[1]["geometry"] = "beast_bear"
        make_mod.write_scripts(d, {"id": "test_pack", "title": "Test"}, listing)
        out = subprocess.run(["lua", os.path.join(HERE, "..", "..", "tools", "models", "mock_eml.lua"), d], capture_output=True,
                             text=True, timeout=60, env=dict(os.environ, **env))
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_one_skeleton_and_one_set_of_clips_two_graphs(self):
        text = self.run_two({"of": "beast_bear", "graph_guid": BLACK, "speeds": {WALK: 1.2}})
        self.assertNotIn("not added", text)
        self.assertEqual(text.count("clip copy "), 2)
        self.assertEqual(text.count("skeleton 22222222-2222-4222-8222-222222222222 joints"), 1)
        for g in (OWN["graph_guid"], BLACK):
            self.assertIn("graph %s hierarchy 22222222-2222-4222-8222-222222222222 ours 4 left 1" % g, text)
        for m in ("m-1", "m-2"):
            self.assertIn("model %s hierarchy 22222222-2222-4222-8222-222222222222" % m, text)
        self.assertIn("template Black keen::ecs::AnimationGraphResourceComponent2 animationGraph " + BLACK, text)
        self.assertEqual(sum("graph %s node" % BLACK in x and x.endswith("speed 1.2") for x in text.splitlines()), 2)
        self.assertFalse(any("graph %s node" % OWN["graph_guid"] in x and x.endswith("speed 1.2") for x in text.splitlines()))

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_the_same_graph_copy_is_made_once(self):
        text = self.run_two({"of": "beast_bear"})
        self.assertNotIn("not added", text)
        self.assertEqual(text.count("clip references ours"), 1)
        self.assertIn("template Black keen::ecs::AnimationGraphResourceComponent2 animationGraph " + OWN["graph_guid"], text)

    @unittest.skipUnless(shutil.which("lua"), "needs lua 5.4 on PATH")
    def test_a_speed_the_game_sets_itself_leaves_only_that_one_out(self):
        text = self.run_two({"of": "beast_bear", "graph_guid": BLACK, "speeds": {WALK: 1.2}}, MOCK_SPEED_INPUT="1")
        self.assertIn("black: not added", text)
        self.assertIn("template Beast_Bear ", text)


if __name__ == "__main__":
    unittest.main()
