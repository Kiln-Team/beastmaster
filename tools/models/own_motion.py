"""A game clip's pose on a creature whose legs are built otherwise than the game creature's (own_creature.py, the
sidecar's "motion"): own_skeleton.retarget turns every joint as the game creature's turned, which suits legs that fold
the same way. A mule's front leg does not fold as a cat's: its knee goes forward where the cat's elbow goes back. Here
the hooves go where the game creature's feet go, and the legs between body and hoof are worked out.

"motion": {
  "gain": {"14": 0.6, ...}     how much of the game's turn against its parent joint a joint makes (1 when left out)
  "still": [20, 21],           joints that carry no skin of the creature: they keep their rest pose (a clip stores
                               nothing for them)
  "sink": 1.0                  how much of the body's way up and down is kept
  "legs": [{
    "lead": 8,                 optional: the shoulder blade, swinging with the leg
    "swing": 0.5,              how far the lead turns to the foot (more when the leg would not reach)
    "bones": [9, 10, 11],      the two bones that are worked out: their upper joint, the one that bends, the lower one
    "bend": [0, 0, 1],         where the middle joint goes when the leg folds (game space, the creature standing)
    "lying": [1, 0, 0],        optional: where it goes when the creature lies: outwards, or a drawn up knee stands above
                               the back. In between while the leg's upper joint is at 3/4 to 1/2 of its standing height
    "below": [[11, 0.8]],      the joints under them down to the hoof, with their share of the foot's turn
    "hoof": 12,                the joint that carries the hoof
    "slide": 0.05,             how far the leg's upper joint may leave its place to reach the foot
    "sole": [[x, y, z], ...],  points of the creature's own sole, standing
    "foot": 12, "pad": [[x, y, z], ...],    the game creature's joint and points of its sole, standing
    "stride": 1.0, "tilt": 60  the share of the foot's way along the ground; the most the hoof turns, in degrees
    "lift": 1.0                the share of the foot's way up
    "ahead": 0.0               in clips that do not start or end standing (a walk): the whole stride this much forward
  }],
  "body": 1, "touch": [[5, [x, y, z]], ...]    optional: points of the creature's trunk (joint, place standing) that stay
                               over the ground when it lies down: joint "body" is raised as far as they need
  "head": {"joint": 18, "points": [[x, y, z], ...]}    optional: points of the creature's head (places standing) that stay
                               over the ground: a longer muzzle than the game creature's would sink in where that one
                               lays its head down. The joint turns up as far as the points need
}

The game creature may stand with one foot before the other. Given its standing pose (`stand`), a clip that starts or
ends in it is played with the hooves where the creature itself stands, all through the clip (still_feet).
"""
import math

import own_skeleton as osk

ONE = (0.0, 0.0, 0.0, 1.0)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(a, k):
    return tuple(x * k for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = length(a)
    return mul(a, 1.0 / n) if n > 1e-9 else (0.0, 0.0, 0.0)


def part(q, k, most=None):
    """A share k of a turn (the short way round), at most `most` degrees."""
    if q[3] < 0:
        q = tuple(-c for c in q)
    s = length(q[:3])
    if s < 1e-9:
        return ONE
    angle = 2 * math.atan2(s, q[3]) * k
    if most is not None:
        angle = max(-math.radians(most), min(math.radians(most), angle))
    f = math.sin(angle / 2) / s
    return (q[0] * f, q[1] * f, q[2] * f, math.cos(angle / 2))


def between(a, b):
    """The shortest turn from direction a to direction b."""
    a, b = unit(a), unit(b)
    d = dot(a, b)
    if d < -0.999999:
        axis = unit(cross(a, (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0)))
        return axis + (0.0,)
    c = cross(a, b)
    q = c + (1.0 + d,)
    n = math.sqrt(sum(x * x for x in q))
    return tuple(x / n for x in q)


def frame_turn(along, side, along2, side2):
    """The turn that takes direction `along` to `along2` and, as near as it can, `side` to `side2`."""
    q = between(along, along2)
    a = unit(along2)
    s = osk.qrot(q, side)
    s, t = unit(sub(s, mul(a, dot(s, a)))), unit(sub(side2, mul(a, dot(side2, a))))
    angle = math.atan2(dot(cross(s, t), a), dot(s, t))
    return osk.qmul(mul(a, math.sin(angle / 2)) + (math.cos(angle / 2),), q)


def pads_of(leg, pose_w, ref_w):
    """Where the points of the game creature's sole are in a pose."""
    j = leg["foot"]
    away = osk.qmul(pose_w[j][0], osk.qconj(ref_w[j][0]))
    return [add(pose_w[j][1], osk.qrot(away, sub(p, ref_w[j][1]))) for p in leg["pad"]]


def middle(points):
    return mul(tuple(sum(p[c] for p in points) for c in range(3)), 1.0 / len(points))


def still_feet(poses, stand, ref, parents, motion, near=0.03):
    """Per leg how far the game creature's standing foot is from its rest place (x, z), for a clip that starts or ends
    standing (every foot within `near` of the standing pose's); None for another clip (a walk)."""
    ref_w, stand_w = osk.world(ref, parents), osk.world(stand, parents)
    want = [middle(pads_of(leg, stand_w, ref_w)) for leg in motion["legs"]]
    for pose in (poses[0], poses[-1]):
        w = osk.world(pose, parents)
        got = [middle(pads_of(leg, w, ref_w)) for leg in motion["legs"]]
        if all(length(sub(a, b)) <= near for a, b in zip(got, want)):
            return [(a[0] - m[0], a[2] - m[2]) for a, m in zip(want, (middle(leg["pad"]) for leg in motion["legs"]))]
    return None


def leg_pose(leg, turn, place, stand, pose_w, ref_w, trunk, shift=(0.0, 0.0), ahead=0.0):
    """Fills turn (world turns against the standing pose) and place (world places) for one leg's joints. Returns how
    far the hoof stayed from where it should be. stand: the creature's standing world pose."""
    P = [w[1] for w in stand]
    foot, hoof = leg["foot"], leg["hoof"]
    away = osk.qmul(pose_w[foot][0], osk.qconj(ref_w[foot][0]))  # how the game's foot turned
    # the hoof turns with it, not further from the body than "tilt"
    rel = part(osk.qmul(osk.qconj(trunk), away), 1.0, leg.get("tilt", 60))
    hoof_turn = osk.qmul(trunk, rel)
    # where the game's foot is: the middle of its sole and its lowest point
    pads = pads_of(leg, pose_w, ref_w)
    mid, mid0 = middle(pads), middle(leg["pad"])
    lift = max(0.0, min(p[1] for p in pads) - min(p[1] for p in leg["pad"])) * leg.get("lift", 1.0)
    sole = leg["sole"]
    own0 = middle(sole)
    stride = leg.get("stride", 1.0)
    goal = (own0[0] + mid[0] - mid0[0] - shift[0], 0.0, own0[2] + (mid[2] - mid0[2] - shift[1]) * stride + ahead)
    # the hoof's joint, so that the middle of the sole is over the goal and its lowest point as high as the game's
    low = min(osk.qrot(hoof_turn, sub(p, P[hoof]))[1] for p in sole)
    m = osk.qrot(hoof_turn, sub(own0, P[hoof]))
    at = (goal[0] - m[0], lift - low + min(p[1] for p in sole), goal[2] - m[2])
    turn[hoof], place[hoof] = hoof_turn, at
    below, last = [], hoof
    for j, share in leg["below"][::-1]:  # from the hoof up
        t = osk.qmul(trunk, part(osk.qmul(osk.qconj(trunk), hoof_turn), share))
        place[j] = sub(place[last], osk.qrot(t, sub(P[last], P[j])))
        turn[j] = t
        below.append((j, last))
        last = j
    a, b, c = leg["bones"]
    aim = place[c] if c in place else at
    l1, l2 = length(sub(P[b], P[a])), length(sub(P[c], P[b]))
    # never quite straight (the knee would jump), but always as long as it stands
    reach = max((l1 + l2) * 0.998, length(sub(P[c], P[a])))
    least = abs(l1 - l2) + 0.02 * (l1 + l2)
    lead = leg.get("lead")
    top = lead if lead is not None else a
    base = place[top]
    slide = leg.get("slide", 0.0)
    miss = 0.0

    def upper(base):
        """The lead's turn and the place of the leg's upper joint, the leg reaching from `base`."""
        if lead is None:
            return None, base
        full = between(osk.qrot(trunk, sub(P[c], P[lead])), sub(aim, base))
        share = leg.get("swing", 0.5)
        while True:
            t = osk.qmul(part(full, share), trunk)
            pa = add(base, osk.qrot(t, sub(P[a], P[lead])))
            if length(sub(aim, pa)) <= reach or share >= 1.0:
                return t, pa
            share = min(1.0, share + 0.05)

    lead_turn, pa = upper(base)
    far = length(sub(aim, pa)) - reach
    if far > 0 and slide > 0:
        base = add(base, mul(unit(sub(aim, base)), min(slide, far)))
        lead_turn, pa = upper(base)
        far = length(sub(aim, pa)) - reach
    if far > 1e-4:  # out of reach: the foot stays behind
        back = mul(unit(sub(pa, aim)), far)
        miss = far
        aim = add(aim, back)
        for j in [hoof] + [j for j, _ in leg["below"]]:
            place[j] = add(place[j], back)
    if lead is not None:
        turn[lead], place[lead] = lead_turn, base
    place[a], place[c] = pa, aim
    d = sub(aim, pa)
    dist = max(least, min(reach, length(d)))
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    # which way it folds: the standing leg's, turned with the body and then with the leg
    along0 = unit(sub(P[c], P[a]))
    bend0 = tuple(leg["bend"])
    if leg.get("lying"):
        sunk = max(0.0, min(1.0, (0.75 - pa[1] / P[a][1]) / 0.25))
        sunk = sunk * sunk * (3 - 2 * sunk)
        bend0 = add(mul(bend0, 1 - sunk), mul(leg["lying"], sunk))
    bend0 = unit(sub(bend0, mul(along0, dot(bend0, along0))))
    t0 = osk.qmul(between(osk.qrot(trunk, along0), d), trunk)
    side = osk.qrot(t0, bend0)
    place[b] = add(pa, add(mul(unit(d), x), mul(side, h)))
    axis0, axis = cross(along0, bend0), cross(unit(d), side)
    turn[a] = frame_turn(sub(P[b], P[a]), axis0, sub(place[b], pa), axis)
    lower = frame_turn(sub(P[c], P[b]), axis0, sub(aim, place[b]), axis)
    turn[b] = lower
    return miss


def over_ground(points, most=math.radians(60)):
    """The least turn that brings every point (seen from the joint; the joint's own height comes with each) over the
    ground: about the level axis across the way to their middle. points: [(offset, height of the joint)]."""
    if min(o[1] + h for o, h in points) >= 0:
        return ONE
    m = middle([o for o, _ in points])
    if math.hypot(m[0], m[2]) < 1e-6:
        return ONE
    axis = unit((-m[2], 0.0, m[0]))

    def turned(rad):
        k = math.sin(rad / 2)
        return axis[0] * k, 0.0, axis[2] * k, math.cos(rad / 2)

    def low(rad):
        return min(osk.qrot(turned(rad), o)[1] + h for o, h in points)

    lo, hi = 0.0, most
    if low(hi) < 0:
        return turned(hi)
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if low(mid) < 0 else (lo, mid)
    return turned(hi)


def fit(pose, ref, bind, parents, motion, misses=None, still=None):
    """A clip's pose for the creature standing as `bind`; ref: the game creature standing. misses: a list that gets
    how far each hoof stayed from its place. still: what still_feet found for the clip."""
    ws, wt, wa = osk.world(ref, parents), osk.world(bind, parents), osk.world(pose, parents)
    n = len(pose)
    away = [osk.qmul(wa[j][0], osk.qconj(ws[j][0])) for j in range(n)]
    gain = {int(k): v for k, v in motion.get("gain", {}).items()}
    sink = motion.get("sink", 1.0)
    solved = {}
    for leg in motion["legs"]:
        joints = ([leg["lead"]] if leg.get("lead") is not None else []) + leg["bones"] + [j for j, _ in leg["below"]]
        for j in joints + [leg["hoof"]]:
            solved[j] = True
    turn, place, out = [None] * n, [None] * n, [None] * n
    # the trunk's turns do not depend on places: how deep its lowest point would be tells how far to raise it
    body, raised, head = motion.get("body"), 0.0, motion.get("head")
    todo = {leg["lead"] if leg.get("lead") is not None else leg["bones"][0]: k for k, leg in enumerate(motion["legs"])}

    def put(j):
        """The joint's place from its parent's, with the way the clip itself moves it."""
        p = parents[j]
        d = sub(pose[j][1], ref[j][1])
        if p is None:
            return add(bind[j][1], (d[0], d[1] * sink, d[2]))
        d = osk.qrot(wa[p][0], d)
        if parents[p] is None:  # the body's way up and down
            d = (d[0], d[1] * sink, d[2])
        return add(place[p], add(osk.qrot(turn[p], sub(wt[j][1], wt[p][1])), d if j != body else add(d, (0, raised, 0))))

    def trunk(j):
        """Turn and place of a joint that no leg holds."""
        if parents[j] is None:
            turn[j] = away[j]
        else:
            p = parents[j]
            turn[j] = osk.qmul(turn[p], part(osk.qmul(osk.qconj(away[p]), away[j]), gain.get(j, 1.0)))
        place[j] = put(j)
        if head and j == head["joint"]:
            at = [(osk.qrot(turn[j], sub(x, wt[j][1])), place[j][1]) for x in head["points"]]
            turn[j] = osk.qmul(over_ground(at), turn[j])

    if motion.get("touch"):
        need = set()
        for j, _ in motion["touch"]:
            while j is not None:
                need.add(j)
                j = parents[j]
        for j in sorted(need):
            trunk(j)
        low = min(add(place[j], osk.qrot(turn[j], sub(p, wt[j][1])))[1] for j, p in motion["touch"])
        raised = max(0.0, -low)
        for j in need:
            turn[j] = None

    for j in range(n):
        if turn[j] is not None:
            continue
        p = parents[j]
        if j in todo:
            place[j] = put(j)
            t, at = {}, {j: place[j]}
            leg = motion["legs"][todo[j]]
            shift, ahead = (still[todo[j]], 0.0) if still else ((0.0, 0.0), leg.get("ahead", 0.0))
            miss = leg_pose(leg, t, at, wt, wa, ws, turn[p], shift, ahead)
            if misses is not None:
                misses.append(miss)
            for k in at:
                turn[k], place[k] = t[k], at[k]
            continue
        trunk(j)
    q = [osk.qmul(turn[j], wt[j][0]) for j in range(n)]
    still_joints = set(motion.get("still", ()))
    for j in range(n):
        p = parents[j]
        if j in still_joints:
            out[j] = bind[j]
        elif p is None:
            out[j] = (q[j], place[j], pose[j][2])
        else:
            inv = osk.qconj(q[p])
            out[j] = (osk.qmul(inv, q[j]), osk.qrot(inv, sub(place[j], place[p])), pose[j][2])
    return out
