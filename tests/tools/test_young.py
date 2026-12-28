"""tools/models/blender/young.py on the game's wolf: the young tail bends where its bones do. Needs Blender (environment
variable BLENDER, or blender on PATH) and the wolf's glb made by gamegltf.py from a model_survey dump
(analysis/models/game_wolf.glb, not in the repository): skipped without."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
YOUNG = os.path.join(ROOT, "tools", "models", "blender", "young.py")
WOLF = os.path.join(ROOT, "analysis", "models", "game_wolf.glb")
SKELETON = os.path.join(ROOT, "analysis", "model_survey", "dump", "char_enemy_wolf_01.hierarchy.json")
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
TAIL = (57, 58, 59, 60)
sys.path.insert(0, os.path.join(ROOT, "tools", "models"))
import gltf_in  # noqa: E402


def tail(path):
    """[(z, how far along the tail's joints the weights hold it, 0 to 3)] of the corners that hang on the tail alone."""
    with open(SKELETON, encoding="utf-8") as f:
        joints = json.load(f)
    out = []
    for g in gltf_in.load_groups(path, joints)[0]:
        for p, (js, ws) in zip(g["pos"], g["skin"]):
            on = {j: w for j, w in zip(js, ws) if j in TAIL}
            if sum(on.values()) > 0.99 * sum(ws):
                out.append((p[2], sum(TAIL.index(j) * w for j, w in on.items()) / sum(on.values())))
    return out


@unittest.skipUnless(BLENDER and os.path.exists(WOLF), "needs Blender and analysis/models/game_wolf.glb")
class YoungTests(unittest.TestCase):
    def test_a_shorter_tail_has_the_weights_of_the_place_it_ends_up_at(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "young.glb")
            r = subprocess.run([BLENDER, "--background", "--factory-startup", "--python-exit-code", "1", "--python", YOUNG,
                                "--", WOLF, out, "tail=0.7"], capture_output=True, text=True, timeout=600)
            self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-2000:])
            grown, young = tail(WOLF), tail(out)
        self.assertGreater(len(young), 50)
        self.assertGreater(min(z for z, _ in young), min(z for z, _ in grown) + 0.1)  # the tail lies behind, z below 0
        off = []
        for z, at in young:
            there = [a for y, a in grown if abs(y - z) < 0.03]
            if there:
                off.append(abs(at - sum(there) / len(there)))
        self.assertLess(sum(off) / len(off), 0.25)


if __name__ == "__main__":
    unittest.main()
