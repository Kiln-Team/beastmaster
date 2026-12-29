"""tools/models/lid_motion.py: lid joints that the game's clips leave still shut the eyes in the sleep, and in no other clip."""
import json
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "models"))
sys.path.insert(0, HERE)
import joint_animation as ja  # noqa: E402
import lid_motion as lm  # noqa: E402
import own_creature as oc  # noqa: E402
import own_skeleton as osk  # noqa: E402
import test_own_creature as toc  # noqa: E402
from test_own_creature import PARENTS, REST, STAND, WALK  # noqa: E402

SLEEP = "dddddddd-0000-4000-8000-000000000004"
LID, HEAD = 5, 4   # the fixture's joint 5 hangs on joint 4: that one plays the head
CFG = {"joints": {str(LID): {"move": [0.0, 0.0, -0.02], "turn": [90.0, 0.0, 0.0], "about": [0.3, 0.4, -0.5]}},
       "clips": {SLEEP: [[0.1, 0.0], [0.2, 1.0]]}}


def place(q, t, p):
    return tuple(a + b for a, b in zip(osk.qrot(q, p), t))


class Share(unittest.TestCase):
    def test_it_holds_before_the_first_time_and_after_the_last_and_eases_between(self):
        a = [[1.0, 0.0], [2.0, 1.0]]
        self.assertEqual([lm.share(a, t) for t in (0.0, 1.0, 1.5, 2.0, 9.0)], [0.0, 0.0, 0.5, 1.0, 1.0])
        self.assertLess(lm.share(a, 1.1), 0.05)
        self.assertEqual(lm.share([[0, 1]], 3.0), 1)

    def test_what_is_wrong_is_said(self):
        good = {"joints": {"5": {"move": [0, 0, 1]}}, "clips": {SLEEP: [[0, 1]]}}
        lm.check(good, PARENTS)
        for bad, word in (({"joints": {}}, "joints"), ({"joints": {"77": {"move": [0, 0, 1]}}}, "77"),
                          ({"joints": {"0": {"move": [0, 0, 1]}}}, "0"), ({"joints": {"5": {}}}, "move"),
                          ({"joints": {"5": {"turn": [9, 0, 0]}}}, "about"), ({"joints": {"5": {"mvoe": [0, 0, 1]}}}, "mvoe"),
                          ({"clips": {}}, "clips"), ({"clips": {"sleep": [[0, 1]]}}, "sleep"),
                          ({"clips": {SLEEP: [[1, 0], [0.5, 1]]}}, "times"), ({"clips": {SLEEP: [[0, 1.5]]}}, "share")):
            with self.subTest(bad=bad), self.assertRaises(SystemExit) as e:
                lm.check(dict(good, **bad), PARENTS)
            self.assertIn(word, str(e.exception))


class Build(toc.Fixture):
    def setUp(self):
        super().setUp()
        self.poses = [[(toc.turn((0, 1, 0), 0.02 * f) if j == HEAD else q, t, s) for j, (q, t, s) in enumerate(REST)]
                      for f in range(31)]
        with open(os.path.join(self.dir.name, "beast_%s.json" % SLEEP), "w", encoding="utf-8") as f:
            json.dump(toc.clip(self.poses, loop=False), f)

    def built(self, **more):
        return {c["source"]: c for c in oc.build(dict(self.cfg, **more), toc.hierarchy())["clips"]}

    def test_only_the_named_clips_and_joints_change_and_the_guids_stay(self):
        old, new = self.built(), self.built(lids=CFG)
        self.assertEqual({k: c["guid"] for k, c in old.items()}, {k: c["guid"] for k, c in new.items()})
        self.assertEqual(old[STAND], new[STAND])
        self.assertEqual(old[WALK], new[WALK])
        self.assertNotEqual(old[SLEEP], new[SLEEP])
        bind = oc.build(self.cfg, toc.hierarchy())["bind"]
        for f in range(31):
            a, b = (ja.sample(x[SLEEP]["clip"], f, bind) for x in (old, new))
            for j in range(len(REST)):
                same = all(abs(x - y) < 2e-3 for u, v in zip(a[j], b[j]) for x, y in zip(u, v))
                self.assertEqual(same, j != LID or f <= 6, (f, j))

    def test_the_lid_is_turned_about_the_place_and_moved_against_the_head(self):
        """Shut, a place on the lid lies where the turn and the way put it on the standing head, and goes with the head."""
        cfg = dict(self.cfg, sidecar="game", reference_clip="rest", lids=CFG)
        got = {c["source"]: c for c in oc.build(cfg, toc.hierarchy())["clips"]}
        pose = osk.world(ja.sample(got[SLEEP]["clip"], 25, REST), PARENTS)
        rest = osk.world(REST, PARENTS)
        p = (0.31, 0.45, -0.52)
        local = osk.qrot(osk.qconj(rest[LID][0]), tuple(a - b for a, b in zip(p, rest[LID][1])))
        there = place(pose[LID][0], pose[LID][1], local)
        q = CFG["joints"][str(LID)]
        x, y, z = (a - b for a, b in zip(p, q["about"]))
        shut = tuple(a + b + c for a, b, c in zip((x, -z, y), q["about"], q["move"]))  # 90 degrees about x
        turned = osk.qmul(pose[HEAD][0], osk.qconj(rest[HEAD][0]))
        want = place(turned, pose[HEAD][1], tuple(a - b for a, b in zip(shut, rest[HEAD][1])))
        for a, b in zip(there, want):
            self.assertAlmostEqual(a, b, delta=3e-4)

    def test_on_the_game_skeleton_every_other_clip_stays_the_games(self):
        """Nothing but the lids is the creature's own there: the graph copy keeps the game's clips, not copies of them."""
        cfg = dict(self.cfg, sidecar="game", reference_clip="rest")
        self.assertEqual(len(oc.build(cfg, toc.hierarchy())["clips"]), 3)
        self.assertEqual([c["source"] for c in oc.build(dict(cfg, lids=CFG), toc.hierarchy())["clips"]], [SLEEP])

    def test_joints_that_are_held_still_can_be_lids(self):
        with open(self.side, encoding="utf-8") as f:
            side = json.load(f)
        side["motion"] = {"still": [LID], "legs": []}
        with open(self.side, "w", encoding="utf-8") as f:
            json.dump(side, f)
        old, new = self.built(), self.built(lids=CFG)
        bind = oc.build(self.cfg, toc.hierarchy())["bind"]
        self.assertAlmostEqual(abs(ja.sample(old[SLEEP]["clip"], 25, bind)[LID][0][3]), 1.0, places=6)
        self.assertAlmostEqual(abs(ja.sample(new[SLEEP]["clip"], 25, bind)[LID][0][3]), math.cos(math.pi / 4), places=3)

    def test_a_clip_that_is_not_there_is_said(self):
        with self.assertRaises(SystemExit) as e:
            self.built(lids=dict(CFG, clips={"eeeeeeee-0000-4000-8000-000000000005": [[0, 1]]}))
        self.assertIn("eeeeeeee", str(e.exception))


if __name__ == "__main__":
    unittest.main()
