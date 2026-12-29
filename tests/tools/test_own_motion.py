"""tools/models/own_motion.py: legs that fold otherwise than the game creature's, the hooves where its feet go."""
import json
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "models"))
sys.path.insert(0, HERE)
import own_creature as oc  # noqa: E402
import own_motion as om  # noqa: E402
import own_skeleton as osk  # noqa: E402
import joint_animation as ja  # noqa: E402
import test_own_creature as toc  # noqa: E402

I, ONE = (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0)
# root, body, front leg (shoulder, elbow, wrist, toe), hind leg (hip, knee, ankle, toe), head; y up, z ahead
PARENTS = [None, 0, 1, 2, 3, 4, 1, 6, 7, 8, 1]
GAME = [(0, 0, 0), (0, 1, 0), (0, .8, .4), (0, .45, .25), (0, .1, .4), (0, 0, .5), (0, .8, -.4), (0, .5, -.3),
        (0, .2, -.5), (0, 0, -.4), (0, 1.3, .5)]
OWN = list(GAME)
OWN[3], OWN[4], OWN[5] = (0, .42, .42), (0, .1, .4), (0, .03, .45)  # a knee that goes forward


def bind_of(places):
    rest = [(I, (0.0, 0.0, 0.0), ONE)] * len(places)
    return osk.rest_from_world(rest, PARENTS, places)


REF, BIND = bind_of(GAME), bind_of(OWN)


def leg(**keys):
    return dict({"bones": [2, 3, 4], "bend": [0, 0, 1], "below": [[4, 0.8]], "hoof": 5, "slide": 0.0,
                 "sole": [[0, 0, .4], [0, 0, .5]], "foot": 5, "pad": [[0, 0, .45], [0, 0, .55]], "tilt": 60}, **keys)


def about_x(rad):
    return (math.sin(rad / 2), 0.0, 0.0, math.cos(rad / 2))


def posed(turns, body=(0.0, 0.0, 0.0)):
    out = []
    for j, (q, t, s) in enumerate(REF):
        if j == 1:
            t = tuple(a + b for a, b in zip(t, body))
        out.append((turns.get(j, q), t, s))
    return out


def sole(pose, points=((0, 0, .4), (0, 0, .5))):
    q, p, _ = osk.world(pose, PARENTS)[5]
    return [om.add(p, osk.qrot(q, om.sub(x, OWN[5]))) for x in points]


class Fit(unittest.TestCase):
    def near(self, a, b, delta=1e-6):
        for x, y in zip(a, b):
            self.assertAlmostEqual(x, y, delta=delta)

    def test_the_standing_game_creature_gives_the_standing_creature(self):
        got = osk.world(om.fit(REF, REF, BIND, PARENTS, {"legs": [leg()]}), PARENTS)
        for g, want in zip(got, OWN):
            self.near(g[1], want, 2e-3)

    def test_without_legs_and_gains_it_is_the_plain_retarget(self):
        pose = posed({2: about_x(.4), 7: about_x(-.3), 10: about_x(.5)}, (0, -.1, .05))
        for a, b in zip(om.fit(pose, REF, BIND, PARENTS, {"legs": []}), osk.retarget(pose, REF, BIND, PARENTS)):
            self.near(a[1], b[1])
            self.assertAlmostEqual(abs(sum(x * y for x, y in zip(a[0], b[0]))), 1.0, places=9)

    def test_the_hoof_goes_as_far_as_the_games_foot_and_bones_keep_their_length(self):
        pose = posed({2: about_x(-.2), 3: about_x(.5), 4: about_x(-.3)}, (0, -.03, 0))
        toe0, toe = osk.world(REF, PARENTS)[5], osk.world(pose, PARENTS)[5]
        pad = [om.add(toe[1], osk.qrot(toe[0], om.sub(p, toe0[1]))) for p in ((0, 0, .45), (0, 0, .55))]
        misses = []
        got = om.fit(pose, REF, BIND, PARENTS, {"legs": [leg()]}, misses)
        self.assertEqual(misses, [0.0])
        have = sole(got)
        self.assertAlmostEqual(sum(p[2] for p in have) / 2 - .45, sum(p[2] for p in pad) / 2 - .5, places=6)
        self.assertAlmostEqual(min(p[1] for p in have), max(0.0, min(p[1] for p in pad)), places=6)
        w = [x[1] for x in osk.world(got, PARENTS)]
        for a, b in ((2, 3), (3, 4), (4, 5)):
            self.assertAlmostEqual(om.length(om.sub(w[a], w[b])), om.length(om.sub(OWN[a], OWN[b])), places=6)

    def test_the_knee_goes_forward_when_the_body_comes_down(self):
        w = [x[1] for x in osk.world(om.fit(posed({2: about_x(.45), 3: about_x(-.9), 4: about_x(.45)}, (0, -.15, 0)), REF,
                                             BIND, PARENTS, {"legs": [leg()]}), PARENTS)]
        middle = (w[2][2] + w[4][2]) / 2
        self.assertGreater(w[3][2], middle + .05)

    def test_out_of_reach_the_foot_stays_behind_and_it_is_told(self):
        misses = []
        om.fit(posed({}, (0, .3, 0)), REF, BIND, PARENTS, {"legs": [leg(foot=5)]}, misses)
        self.assertAlmostEqual(misses[0], 0.0, places=3)  # the game's foot goes up with the body
        turned = posed({2: about_x(-1.2)})
        om.fit(turned, REF, BIND, PARENTS, {"legs": [leg(lift=0.0)]}, misses)
        self.assertGreater(misses[1], 0.0)

    def test_a_gain_scales_a_joints_turn_against_its_parent(self):
        got = om.fit(posed({10: about_x(.8)}), REF, BIND, PARENTS, {"legs": [], "gain": {"10": .5}})
        self.near(got[10][0], about_x(.4))

    def test_a_joint_without_skin_can_keep_its_rest_pose(self):
        pose = posed({1: about_x(.2), 10: about_x(.8)})
        got = om.fit(pose, REF, BIND, PARENTS, {"legs": [], "still": [10]})
        self.assertEqual(got[10], BIND[10])
        self.assertNotEqual(got[1], BIND[1])

    def test_lying_down_the_trunk_stays_over_the_ground(self):
        motion = {"legs": [], "body": 1, "touch": [[1, [0, .7, 0]]]}
        w = osk.world(om.fit(posed({}, (0, -.9, 0)), REF, BIND, PARENTS, motion), PARENTS)
        self.assertAlmostEqual(w[1][1][1], .3, places=6)  # .3 above its lowest point, which lies on the ground
        w = osk.world(om.fit(posed({}, (0, -.2, 0)), REF, BIND, PARENTS, motion), PARENTS)
        self.assertAlmostEqual(w[1][1][1], .8, places=6)

    def test_a_long_muzzle_stays_over_the_ground_and_turns_no_further_than_it_must(self):
        points = [(0, 1.2, 1.1), (.05, 1.25, 1.1)]
        motion = {"legs": [], "head": {"joint": 10, "points": points}}

        def low(pose, m):
            q, p, _ = osk.world(om.fit(pose, REF, BIND, PARENTS, m), PARENTS)[10]
            return min(om.add(p, osk.qrot(q, om.sub(x, OWN[10])))[1] for x in points)
        down = posed({10: about_x(.8)}, (0, -.9, 0))
        self.assertLess(low(down, {"legs": []}), -.1)
        self.assertAlmostEqual(low(down, motion), 0.0, places=5)
        up = posed({10: about_x(.3)})  # nothing under the ground: nothing changes
        self.assertEqual(om.fit(up, REF, BIND, PARENTS, motion), om.fit(up, REF, BIND, PARENTS, {"legs": []}))

    def test_a_leg_that_lies_folds_outwards_and_a_standing_one_does_not(self):
        plain, lying = {"legs": [leg()]}, {"legs": [leg(lying=[1, 0, 0])]}
        for down in (0.0, -.15):  # the shoulder still over 3/4 of its height
            pose = posed({}, (0, down, 0))
            for a, b in zip(om.fit(pose, REF, BIND, PARENTS, plain), om.fit(pose, REF, BIND, PARENTS, lying)):
                self.near(a[0], b[0])
                self.near(a[1], b[1])
        pose = posed({}, (0, -.5, 0))
        a = osk.world(om.fit(pose, REF, BIND, PARENTS, plain), PARENTS)
        b = osk.world(om.fit(pose, REF, BIND, PARENTS, lying), PARENTS)
        self.assertAlmostEqual(a[3][1][0], 0, delta=1e-6)
        self.assertGreater(b[3][1][0], .15)
        self.assertLess(b[3][1][1], a[3][1][1] + 1e-6)
        self.near(b[5][1], a[5][1], 1e-6)  # the hoof stays where it was

    def test_a_clip_from_standing_starts_with_the_creatures_own_stance(self):
        stand = posed({2: about_x(.15)})
        motion = {"legs": [leg(ahead=.1, slide=.1)]}
        still = om.still_feet([stand, REF], stand, REF, PARENTS, motion)
        self.near([sum(p[2] for p in sole(om.fit(stand, REF, BIND, PARENTS, motion, still=still))) / 2], [.45])
        walk = posed({2: about_x(-.6)})
        self.assertIsNone(om.still_feet([walk, walk], stand, REF, PARENTS, motion))
        a = sole(om.fit(REF, REF, BIND, PARENTS, motion))
        self.near([sum(p[2] for p in a) / 2], [.55])


class Build(toc.Fixture):
    def test_the_sidecars_motion_is_used_for_every_clip(self):
        plain = oc.build(self.cfg, toc.hierarchy())["clips"]
        with open(self.side, encoding="utf-8") as f:
            side = json.load(f)
        side["motion"] = {"legs": [], "gain": {"4": 0.0, "8": 0.0}}
        with open(self.side, "w", encoding="utf-8") as f:
            json.dump(side, f)
        built = oc.build(dict(self.cfg, stand_clip=self.cfg["reference_clip"]), toc.hierarchy())
        self.assertEqual([c["guid"] for c in built["clips"]], [c["guid"] for c in plain])
        walk = next(c["clip"] for c in built["clips"] if c["source"] == toc.WALK)
        self.assertLess(abs(ja.sample(walk, 5, built["bind"])[4][0][0]), 1e-3)
        self.assertGreater(abs(ja.sample(next(c["clip"] for c in plain if c["source"] == toc.WALK), 5, built["bind"])[4][0][0]), .1)


if __name__ == "__main__":
    unittest.main()
