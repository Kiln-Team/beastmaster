"""Front paws in the clips a creature will play (make_mod.py runs it on a creature with "paws"): the paw's size against
the hind paw's, and in every looped clip with steps what a stiff paw does: toes that point up while the paw carries
weight, toes that go into the ground, toes that never bend against the hand; and paws that come down on their toes.

  python paw_check.py <creature.glb> <game skeleton.hierarchy.json> "<clips>/sabretooth_*.json"
measures any model on the sabretooth's skeleton in the game's own clips.
"""
import glob
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import joint_animation as ja  # noqa: E402
import own_skeleton as osk  # noqa: E402
import paw_motion  # noqa: E402
from own_motion import dot, sub, unit  # noqa: E402

HIND = ((72, 73), (82, 83))   # ankle and ball of the hind feet
LOW = 0.16                    # metres over the ground that count as the paw, standing
SIZE = (0.95, 1.35)           # the front paw's width by the hind paw's
UP = 20.0                     # degrees the toes may point up under weight
SINK = 0.035                  # metres the toes may go into the ground
BEND = 30.0                   # degrees the toes must turn against the hand over a step
LAND = 20.0                   # degrees the toes may point down over the last tenth of the cycle before the paw lands


def under(parents, tops):
    """The joints at and below `tops`."""
    on = set(tops)
    for j, p in enumerate(parents):   # parents come first
        if p in on:
            on.add(j)
    return on


def verts(groups, joints, share=0.5):
    """[(position, [(joint, weight)])] of the corners that follow `joints` by more than `share`."""
    out = []
    for g in groups:
        for p, (js, ws) in zip(g["pos"], g["skin"]):
            if sum(w for j, w in zip(js, ws) if j in joints) > share:
                out.append((tuple(p), list(zip(js, ws))))
    return out


def movers(pose, rest_world, parents, joints):
    """{joint: (turn, place)} that carry a point of the rest pose into the pose."""
    w = osk.world(pose, parents)
    out = {}
    for j in joints:
        q = osk.qmul(w[j][0], osk.qconj(rest_world[j][0]))
        k = [a / b for a, b in zip(w[j][2], rest_world[j][2])]
        s = sum(k) / 3
        at = osk.qrot(q, tuple(c * s for c in rest_world[j][1]))
        out[j] = (q, s, sub(w[j][1], at))
    return out


def put(points, mv):
    out = []
    for p, js in points:
        x = [0.0, 0.0, 0.0]
        for j, w in js:
            q, s, t = mv[j]
            r = osk.qrot(q, tuple(c * s for c in p))
            for k in range(3):
                x[k] += w * (r[k] + t[k])
        out.append(tuple(x))
    return out


def used(points):
    return {j for _, js in points for j, _ in js}


def width(points, forward):
    """Across the way the paw points, of the part near the ground."""
    side = unit((forward[2], 0.0, -forward[0]))
    at = [dot(p, side) for p in points if p[1] < LOW]
    return max(at) - min(at) if at else 0.0


def pitch(d):
    """Degrees a direction points up."""
    return math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))


def slope(points):
    """The direction from the middle of the rear third to that of the front third of points sorted from back to front."""
    n = max(1, len(points) // 3)
    mid = [tuple(sum(p[k] for p in part) / len(part) for k in range(3)) for part in (points[:n], points[-n:])]
    return unit(sub(mid[1], mid[0]))


def aim(points, mv, stood, forward):
    """Where `forward`, the way the paw points while it stands, has turned to with the joints that carry the points."""
    out = [0.0, 0.0, 0.0]
    for _, js in points:
        for j, w in js:
            d = osk.qrot(osk.qmul(mv[j][0], osk.qconj(stood[j][0])), forward)
            out = [o + w * c for o, c in zip(out, d)]
    return unit(out)


def measure(groups, rest, parents, clips, stand=None, every=2):
    """{"size", "up", "sink", "bend", "land"}: clips = [(name, clip, loop)] as joint_animation decodes; the worst of both sides.
    stand: the pose the sizes are taken in (the first frame of the first clip without steps, when not given)."""
    rw = osk.world(rest, parents)
    n = len(rest)
    legs = []
    for leg in paw_motion.LEGS:
        h, mid = leg["chain"][2], leg["toes"][0][0]
        paw = verts(groups, under(parents, [h]) & set(range(n)))
        if not paw:
            raise ValueError("no skin follows the front paw (joint %d)" % h)
        legs.append([h, mid, paw, None, None, None, None])
    steps, still = [], None
    for name, clip, loop in clips:
        if not loop:
            continue
        poses = [ja.sample(clip, f, rest) for f in range(0, clip["frameCount"], every)]
        if all(abs(s) < 0.01 for _, _, scale in poses[0] for s in scale):
            continue
        ws = [osk.world(p, parents) for p in poses]
        high = [max(w[leg[1]][1][1] for w in ws) - min(w[leg[1]][1][1] for w in ws) for leg in legs]
        if min(high) > 0.08:
            steps.append((name, poses, ws))
        elif still is None or max(high) < still[0]:
            still = (max(high), poses[0])
    if stand is None:
        stand = still[1] if still else rest
    sw = osk.world(stand, parents)
    front, hind = [], []
    for leg in legs:
        h, mid, paw = leg[:3]
        pts = put(paw, movers(stand, rw, parents, used(paw)))
        f = osk.qrot(osk.qmul(sw[h][0], osk.qconj(rw[h][0])), (0.0, 0.0, 1.0))
        f = unit((f[0], 0.0, f[2]))
        front.append(width(pts, f))
        # the sole's front half, from behind the knuckle to the toes, standing
        ground = min(p[1] for p in pts)
        order = sorted((dot(sub(p, sw[mid][1]), f), i) for i, p in enumerate(pts) if p[1] < ground + 0.05)
        leg[3] = [paw[i] for _, i in order if _ > 0.0] or [paw[i] for _, i in order]
        leg[4] = [paw[i] for _, i in order[-max(3, len(order) // 6):]]
        leg[5], leg[6] = f, movers(stand, rw, parents, used(leg[4]))
    for ankle, ball in HIND:
        foot = verts(groups, under(parents, [ankle]))
        if foot:
            hind.append(width(put(foot, movers(stand, rw, parents, used(foot))),
                              unit((lambda d: (d[0], 0.0, d[2]))(sub(sw[ball][1], sw[ankle][1])))))
    out = {"size": max(front) / max(hind) if hind and max(hind) > 0 else 1.0, "up": 0.0, "sink": 0.0, "bend": 180.0, "land": 90.0,
           "clips": [s[0] for s in steps]}
    for name, poses, ws in steps:
        for h, mid, _, sole, toes, ahead, stood in legs:
            bends, lines, loads = [], [], []
            for pose, w in zip(poses, ws):
                mv = movers(pose, rw, parents, used(sole) | used(toes) | {h})
                line = slope(put(sole, mv))
                toe = aim(toes, mv, stood, ahead)
                back = osk.qrot(osk.qconj(mv[h][0]), toe)
                bends.append(math.degrees(math.atan2(back[1], back[2])))
                d = unit(sub(w[mid][1], w[h][1]))
                lines.append(pitch(toe))
                loads.append(paw_motion.load(w[mid][1], d, paw_motion.SET))
                if loads[-1] > 0.5:
                    out["up"] = max(out["up"], pitch(line))
                    low = put(toes, mv)
                    out["sink"] = max(out["sink"], -min(p[1] for p in low))
            if len(ws) > 2:                       # a loop's last pose is its first again
                lines, loads = lines[:-1], loads[:-1]
            air = paw_motion.swings(loads, True)
            for i, (_, b) in enumerate(air):
                cycle = (air[(i + 1) % len(air)][1] - b) % len(loads) if len(air) > 1 else len(loads)
                for k in range(int(math.ceil(b - cycle / 10)), int(b) + 1):
                    out["land"] = min(out["land"], lines[k % len(lines)])
            turns = [(b - bends[0] + 180.0) % 360.0 - 180.0 for b in bends]
            out["bend"] = min(out["bend"], max(turns) - min(turns))
    if not steps:
        out["bend"] = None
    return out


def faults(m):
    """What is wrong with measured paws, as sentences."""
    out = []
    if not SIZE[0] <= m["size"] <= SIZE[1]:
        out.append("the front paws are %.2f times as wide as the hind paws (%.2f to %.2f)" % ((m["size"],) + SIZE))
    if m["up"] > UP:
        out.append("the toes point %.0f degrees up under weight (%.0f at most)" % (m["up"], UP))
    if m["sink"] > SINK:
        out.append("the toes go %.1f cm into the ground (%.1f at most)" % (m["sink"] * 100, SINK * 100))
    if m["bend"] is not None and m["bend"] < BEND:
        out.append("the toes turn only %.0f degrees against the hand over a step (%.0f at least)" % (m["bend"], BEND))
    if m["land"] < -LAND:
        out.append("the paw lands toes first: they point %.0f degrees down before it (%.0f at most)" % (-m["land"], LAND))
    return out


def check(name, groups, built, hier):
    """ValueError when a creature's front paws have a fault in its own clips (own_creature.build's result)."""
    _, parents = osk.rest_of(hier)
    m = measure(groups, built["bind"], parents,
                [(c["source"], c["clip"], c["clip"]["flags"] == 1) for c in built["clips"]])
    bad = faults(m)
    if bad:
        raise ValueError("%s: front paws: %s" % (name, "; ".join(bad)))
    return m


def main(argv):
    import gltf_in
    glb, hierarchy, clips = argv
    with open(hierarchy, encoding="utf-8") as f:
        hier = json.load(f)
    groups, _ = gltf_in.load_groups(glb, hier)
    rest, parents = osk.rest_of(hier)
    loaded = []
    for p in sorted(glob.glob(clips)):
        with open(p, encoding="utf-8") as f:
            c = json.load(f)
        loaded.append((os.path.basename(p), c, c["flags"] == 1))
    m = measure(groups, rest, parents, loaded)
    print("%s: size %.2f, toes up %.0f, into the ground %.1f cm, bend %s, toes at landing %+.0f (%d clips with steps)"
          % (os.path.basename(glb), m["size"], m["up"], m["sink"] * 100,
             "-" if m["bend"] is None else "%.0f" % m["bend"], m["land"], len(m["clips"])))
    for x in faults(m):
        print("  " + x)
    return 1 if faults(m) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
