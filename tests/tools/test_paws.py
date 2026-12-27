"""tools/models/paw_motion.py and paw_check.py: front paws that roll, and the check that finds paws that do not."""
import json
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "models"))
import joint_animation as ja  # noqa: E402
import own_creature as oc  # noqa: E402
import own_skeleton as osk  # noqa: E402
import paw_check as pc  # noqa: E402
import paw_motion as pm  # noqa: E402

I, ONE = (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0)
N = 84
LEFT, RIGHT = pm.LEGS
FRAMES = 40


def skeleton():
    """A skeleton with the sabretooth's front legs and hind feet at their joint numbers; toes hang in the rest pose."""
    parents, rest = [None] + [0] * (N - 1), [(I, (0.0, 0.0, 0.0), ONE)] * N

    def joint(j, parent, at):
        parents[j], rest[j] = parent, (I, at, ONE)

    for leg, x in ((LEFT, 0.2), (RIGHT, -0.2)):
        a, e, h = leg["chain"]
        joint(a, 0, (x, 1.0, 0.45))
        joint(e, a, (0.0, -0.4, -0.05))
        joint(h, e, (0.0, -0.32, 0.05))
        for (k, t), side in zip(leg["toes"], (0.0, -0.06, 0.06)):
            joint(k, h, (side, -0.188, 0.0))
            joint(t, k, (0.0, -0.12, 0.0))
    for (ankle, ball), x in zip(pc.HIND, (0.2, -0.2)):
        joint(ankle, 0, (x, 0.15, -0.6))
        joint(ball, ankle, (0.0, -0.08, 0.1))
    return rest, parents


REST, PARENTS = skeleton()


def walk(loop=True):
    """The knuckle walker's step: the leg swings, the hand buckles under it, and the toes keep still against the hand."""
    out = []
    for f in range(FRAMES + 1):
        p = [tuple(j) for j in REST]
        for leg, start in ((LEFT, 0.0), (RIGHT, math.pi)):
            t = 2 * math.pi * f / FRAMES + start
            a, e, h = leg["chain"]
            lift = max(0.0, math.sin(t))
            for j, turn in ((a, 18 * math.cos(t) - 14 * lift), (e, 40 * lift), (h, 15 + 62 * lift)):
                p[j] = (pm.turn(pm.X, turn), REST[j][1], ONE)
        out.append(p)
    return out


def box(x, z0, z1, wide, y0=0.0, y1=0.09, steps=8):
    return [(x + side * wide / 2, y, z0 + (z1 - z0) * k / steps) for k in range(steps + 1) for side in (-1, -0.5, 0, 0.5, 1)
            for y in (y0, y1)]


def body(pose, bind, wide=0.24):
    """Vertex groups of paws standing flat in `pose`: bind(leg, u) -> [(joint, weight)] for a corner u ahead of the knuckle."""
    rw, w = osk.world(REST, PARENTS), osk.world(pose, PARENTS)
    pos, skin = [], []
    for leg in pm.LEGS:
        k = w[leg["toes"][0][0]][1]
        for p in box(k[0], k[2] - 0.06, k[2] + 0.2, wide):
            js = bind(leg, p[2] - k[2])
            j = max(js, key=lambda x: x[1])[0]
            q = osk.qmul(w[j][0], osk.qconj(rw[j][0]))
            back = osk.qrot(osk.qconj(q), pc.sub(p, w[j][1]))
            pos.append(tuple(a + b for a, b in zip(back, rw[j][1])))
            skin.append(([x for x, _ in js], [v for _, v in js]))
    for (ankle, _), x in zip(pc.HIND, (0.2, -0.2)):
        for p in box(x, -0.65, -0.4, 0.21):
            pos.append(p)
            skin.append(([ankle], [1.0]))
    return [{"pos": pos, "skin": skin, "lods": [[]]}]


def block(leg, u):
    """The old panther's paw: all of it on the hand."""
    return [(leg["chain"][2], 1.0)]


def toed(leg, u):
    k, t = leg["toes"][0]
    return [(leg["chain"][2] if u < -0.02 else k if u < 0.07 else t, 1.0)]


def clip(poses, loop=True):
    return ja.encode(poses, REST, fps=60, loop=loop, hierarchy_hash=ja.hierarchy_hash(list(range(100, 100 + N))))


STILL = [REST] * 11


def rolled(poses, loop=True, **settings):
    return pm.apply(poses, REST, PARENTS, loop, settings)


class PawMotion(unittest.TestCase):
    def knuckles(self, poses, leg=LEFT):
        return [osk.world(p, PARENTS)[leg["toes"][0][0]][1] for p in poses]

    def pitch(self, pose, leg=LEFT):
        """Degrees the toes point up."""
        w, rw = osk.world(pose, PARENTS), osk.world(REST, PARENTS)
        k = leg["toes"][0][0]
        q = osk.qmul(osk.qmul(w[k][0], osk.qconj(rw[k][0])), pm.turn(pm.X, -pm.FLAT))
        return pc.pitch(osk.qrot(q, (0.0, 0.0, 1.0)))

    def test_a_standing_paw_lies_flat(self):
        for leg in pm.LEGS:
            self.assertAlmostEqual(self.pitch(rolled(STILL)[5], leg), 0.0, delta=3.0)

    def test_the_knuckle_stays_or_rises(self):
        old = walk()
        for leg in pm.LEGS:
            for a, b in zip(self.knuckles(old, leg), self.knuckles(rolled(old), leg)):
                self.assertAlmostEqual(a[0], b[0], delta=0.02)
                self.assertAlmostEqual(a[2], b[2], delta=0.02)
                self.assertGreater(b[1], a[1] - pm.SET["reach"])  # a level paw is let down as it lands

    def test_the_toes_never_point_up_under_weight(self):
        old = walk()
        for p in rolled(old):
            w = osk.world(p, PARENTS)
            if w[LEFT["toes"][0][0]][1][1] < pm.SET["stand"] + 0.02:
                self.assertLess(self.pitch(p), pc.UP)

    def test_a_paw_that_would_land_on_its_toes_is_level_before_it_lands(self):
        old, new = walk(), rolled(walk())
        rw = osk.world(REST, PARENTS)
        for leg in pm.LEGS:
            h, k = leg["chain"][2], leg["toes"][0][0]

            def at(poses):
                loads, rise = [], []
                for p in poses[:-1]:
                    w = osk.world(p, PARENTS)
                    turns = [osk.qmul(osk.qmul(w[j][0], osk.qconj(rw[j][0])), pm.turn(pm.X, -pm.FLAT)) for j in leg["toes"][0]]
                    loads.append(pm.load(w[k][1], pm.unit(pm.sub(w[k][1], w[h][1])), pm.SET))
                    rise.append(w[k][1][1] + pm.lowest(turns[0], turns[1], pm.SET["sole"]))
                return pm.swings(loads, True), rise
            (swing,), rise = at(new)
            start, contact = swing
            for f in range(int(contact - FRAMES / 10), int(contact) + 1):
                self.assertTrue(-3.0 < self.pitch(new[f % FRAMES], leg) < 10.0, f)
            for f in range(int(start + 0.4 * (contact - start)), int(start + 0.7 * (contact - start))):
                self.assertGreater(rise[f % FRAMES], 0.03, f)
            without = rolled(old, opens=(5.0, 6.0))                 # never opened: it comes down on its toes
            ((_, down),), _ = at(without)
            self.assertLess(self.pitch(without[int(down - 1) % FRAMES], leg), -20.0)

    def test_a_swing_whose_sole_ends_level_is_left_alone(self):
        loads = [1.0] * 5 + [0.0] * 20 + [1.0] * 5
        self.assertEqual(pm.swings(loads, False), [(4.5, 24.5)])
        lands, over = pm.landing(loads, [-60.0] * 15 + [-5.0] * 15, False, pm.SET)
        self.assertEqual((max(lands), max(over)), (0.0, 0.0))
        lands, over = pm.landing(loads, [-60.0] * 30, False, pm.SET)
        self.assertEqual((lands[8], lands[20], lands[24], lands[29]), (0.0, 1.0, 1.0, lands[29]))
        self.assertLess(lands[29], 1.0)
        self.assertGreater(over[14], 0.04)

    def test_a_swing_over_the_loops_end_is_one_swing(self):
        loads = [0.0] * 6 + [1.0] * 20 + [0.0] * 6
        self.assertEqual(pm.swings(loads, True), [(25.5, 37.5)])
        self.assertEqual(pm.swings(loads, False), [])

    def test_the_toes_stay_on_the_ground_while_the_paw_peels_off(self):
        for up in (0.0, 0.01, 0.02, 0.03, 0.045, 0.06):
            r = pm.peel(up, pm.SET)
            low = pm.lowest(pm.turn(pm.X, r), pm.turn(pm.X, r * (1 - pm.BACK)), pm.SET["sole"])
            self.assertAlmostEqual(pm.SET["stand"] + up + low, -0.007, delta=0.002)
        self.assertGreater(pm.peel(0.06, pm.SET), 30.0)

    def test_a_paw_under_weight_does_not_hover(self):
        """The knuckle a little too high over a standing paw comes down with the leg."""
        high = [[(q, (t[0], t[1] + 0.03, t[2]) if j in (7, 52) else t, s) for j, (q, t, s) in enumerate(p)] for p in STILL]
        self.assertGreater(self.knuckles(high)[5][1], pm.SET["stand"] + 0.02)
        new = rolled(high)[5]
        w, rw = osk.world(new, PARENTS), osk.world(REST, PARENTS)
        turns = [osk.qmul(osk.qmul(w[j][0], osk.qconj(rw[j][0])), pm.turn(pm.X, -pm.FLAT)) for j in LEFT["toes"][0]]
        self.assertAlmostEqual(w[14][1][1] + pm.lowest(turns[0], turns[1], pm.SET["sole"]), 0.0, delta=0.008)

    def test_a_loop_closes_and_moves_without_jumps(self):
        new = rolled(walk())
        k = LEFT["toes"][0][0]
        for j in (7, 8, 10, k):
            for a, b in zip(new[0][j][0], new[-1][j][0]):
                self.assertAlmostEqual(a, b, places=9)
        for a, b in zip(new, new[1:]):
            self.assertGreater(abs(sum(x * y for x, y in zip(a[k][0], b[k][0]))), math.cos(math.radians(20)))

    def test_only_the_front_legs_change(self):
        old, new = walk(), rolled(walk())
        mine = {j for leg in pm.LEGS for j in list(leg["chain"]) + [j for t in leg["toes"] for j in t]}
        for p, q in zip(old, new):
            for j in range(N):
                if j not in mine:
                    self.assertEqual([tuple(x) for x in p[j]], [tuple(x) for x in q[j]])

    def test_a_clip_that_ends_is_taken_too(self):
        self.assertEqual(len(rolled(walk()[:15], loop=False)), 15)


class PawCheck(unittest.TestCase):
    def measure(self, bind, roll, wide=0.24):
        still, step = (rolled(STILL), rolled(walk())) if roll else (STILL, walk())
        return pc.measure(body(still[0], bind, wide), REST, PARENTS,
                          [("idle", clip(still), True), ("walk", clip(step), True)], every=1)

    def test_a_block_on_the_hand_is_refused(self):
        text = "; ".join(pc.faults(self.measure(block, False)))
        self.assertIn("into the ground", text)
        self.assertIn("degrees against the hand", text)

    def test_own_clips_do_not_help_a_block(self):
        self.assertIn("degrees against the hand", "; ".join(pc.faults(self.measure(block, True))))

    def test_bound_toes_that_roll_pass(self):
        m = self.measure(toed, True)
        self.assertEqual(pc.faults(m), [])
        self.assertEqual(m["clips"], ["walk"])

    def test_a_paw_that_comes_down_on_its_toes_is_refused(self):
        still, step = rolled(STILL), rolled(walk(), opens=(5.0, 6.0))
        m = pc.measure(body(still[0], toed), REST, PARENTS, [("idle", clip(still), True), ("walk", clip(step), True)], every=1)
        self.assertEqual(len(pc.faults(m)), 1)
        self.assertIn("lands toes first", pc.faults(m)[0])

    def test_a_paw_twice_the_hind_paws_width_is_refused(self):
        self.assertIn("times as wide", "; ".join(pc.faults(self.measure(toed, True, wide=0.42))))

    def test_a_body_without_front_paws_is_refused(self):
        with self.assertRaises(ValueError):
            pc.measure([{"pos": [(0.0, 0.0, 0.0)], "skin": [([0], [1.0])]}], REST, PARENTS, [])


class OwnClips(unittest.TestCase):
    """own_creature.py's "paws" on the game's own joints."""
    GUID = "bbbbbbbb-0000-4000-8000-000000000002"

    def build(self, **more):
        hier = {"hierarchyId": "11111111-1111-4111-8111-111111111111", "jointCount": N,
                "jointNames": list(range(100, 100 + N)), "jointParentIndices": [65535 if p is None else p for p in PARENTS],
                "defaultPoseJoints": [{"orientation": dict(zip("xyzw", q)), "position": dict(zip("xyz", t)),
                                       "scale": dict(zip("xyz", s))} for q, t, s in REST]}
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "beast_%s.json" % self.GUID), "w", encoding="utf-8") as f:
                json.dump(clip(walk()), f)
            return oc.build(dict({"sidecar": "game", "skeleton_guid": "22222222-2222-4222-8222-222222222222",
                                  "reference_clip": "rest", "clips": os.path.join(d, "*.json")}, **more), hier), hier

    def test_the_games_joints_and_clips_stay_without_paws(self):
        built, _ = self.build()
        self.assertEqual([tuple(j[1]) for j in built["bind"]], [tuple(j[1]) for j in REST])
        for f in (0, 9, 23):
            for a, b in zip(ja.sample(built["clips"][0]["clip"], f, REST), walk()[f]):
                self.assertGreater(abs(sum(x * y for x, y in zip(a[0], b[0]))), 0.99999)

    def test_make_mods_check_refuses_the_block_and_takes_the_toes(self):
        built, hier = self.build(paws=True)
        still = rolled(STILL)[0]
        pc.check("cat", body(still, toed), built, hier)
        with self.assertRaisesRegex(ValueError, "cat: front paws"):
            pc.check("cat", body(still, block), built, hier)


if __name__ == "__main__":
    unittest.main()
