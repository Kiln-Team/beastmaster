"""Front paws that roll, for creatures with real paws on the game sabretooth's skeleton (own_creature.py, "paws").

The game's sabretooth walks on its knuckles: its toes stay closed with the claws up behind the wrist, and its wrist
buckles forward while the leg carries weight. On a bear or a cat the toes would move as one block with the back of the
hand: they point up before the paw lands and go into the ground when it leaves. Here every frame of a clip gets

  under weight   the toes flat on the ground and level, whatever the hand above them does; when the knuckles rise, the
                 heel leaves first and the toe tips last; the leg stands straight on the paw (hand in line with the
                 forearm, the elbow gives way instead of the wrist)
  in the air     the toes hang from the hand: folded back with the wrist; a paw that would come down on its toes opens
                 in the middle of the swing and is level, the hand in line with the forearm, well before it lands

The knuckles stay where the game's clip puts them (a little higher where hanging toes would touch the ground), so
strides, hits and root motion stay as they are. Poses are those of joint_animation.py, in game space (left-handed, y up,
forward +z); angles in degrees; a direction's pitch is 0 forward, 90 straight down, 180 back.
"""
import math

import own_skeleton as osk
from own_motion import add, between, cross, dot, length, mul, part, sub, unit

# the sabretooth's front legs: chain = shoulder, elbow, wrist; toes = knuckle and tip joint, the middle toe first, then
# the inner and the outer one
LEGS = ({"chain": (7, 8, 10), "toes": ((14, 15), (11, 12), (17, 18))},
        {"chain": (52, 53, 54), "toes": ((58, 59), (55, 56), (61, 62))})
SET = {
    "stand": 0.092,        # the middle knuckle's height with the paw flat on the ground
    "lifted": 0.20,        # from here up the paw carries nothing
    "tilt": 62.0,          # degrees the toes turn down at most while the paw peels off the ground
    "tip": 0.6,            # the tip joint this share of the game's way from the knuckle
    "sole": ((-0.05, -0.092), (0.12, -0.099), (0.20, -0.096), (0.225, -0.05)),
                           # heel, toes and claws against the knuckle, standing
    "sink": 0.006,         # the pads give way this much
    "reach": 0.06,         # how far the leg reaches down after ground that the paw would leave too early
    "settle": 0.7,         # frames over which these two are smoothed
    "straight": 1.0,       # how far the leg straightens over the planted paw (0: the game's wrist)
    "open": -56.0,         # hanging toes against the hand with the wrist straight ...
    "folded": -28.0,       # ... and with the wrist folded
    "lag": 1.5,            # frames the hanging toes come after the hand
    "soft": 1.2,           # frames over which the turns are smoothed
    "gather": 6.0,         # degrees the outer toes close in the air; they spread when the paw lands
    "curl": 8.0,           # the tips' own bend in the air
    "land": 5.0,           # degrees the toes point up when the paw comes down
    "opens": (0.30, 0.68), # the share of the swing over which a paw that would land on its toes gets there
    "clear": 0.057,        # how high its toes pass over the ground meanwhile
}
X, Y = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
BACK = 0.8                 # how much of the toes' turn their tips bend back under weight
TIP = 0.07                 # the tip joint ahead of the knuckle in the sole's measures
FLAT = -80.0               # the turn about x that lays the hanging rest-pose toes forward


def turn(axis, degrees):
    a = math.radians(degrees) / 2
    return mul(axis, math.sin(a)) + (math.cos(a),)


def step(v, lo, hi):
    v = min(1.0, max(0.0, (v - lo) / (hi - lo)))
    return v * v * (3 - 2 * v)


def blend(qs, ws):
    """The weighted middle of a few near turns."""
    out = [0.0] * 4
    for q, w in zip(qs, ws):
        s = w if dot(q, qs[0]) >= 0 else -w
        out = [o + s * c for o, c in zip(out, q)]
    return unit4(out)


def unit4(q):
    n = math.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q)


def mix(a, b, k):
    """From turn a to turn b by the share k."""
    return osk.qmul(part(osk.qmul(b, osk.qconj(a)), k), a)


def smoothed(rows, soft, loop, mixer):
    """Rows (one a frame) smoothed by a Gauss width in frames; a loop runs on into itself, another clip's ends hold."""
    if soft <= 0 or len(rows) < 3:
        return rows
    n, r = len(rows), int(math.ceil(3 * soft))
    ws = [math.exp(-0.5 * (k / soft) ** 2) for k in range(-r, r + 1)]
    ws = [w / sum(ws) for w in ws]
    out = []
    for i in range(n):
        at = [(i + k) % n if loop else min(n - 1, max(0, i + k)) for k in range(-r, r + 1)]
        at = [at[r]] + at[:r] + at[r + 1:]
        out.append(mixer([rows[k] for k in at], [ws[r]] + ws[:r] + ws[r + 1:]))
    return out


def mean(vs, ws):
    return sum(v * w for v, w in zip(vs, ws))


def load(knuckle, hand, s):
    """How far a paw carries weight (0..1), from the knuckle's height and the hand's direction."""
    return (1 - step(knuckle[1], s["stand"] + 0.025, s["lifted"])) * step(-hand[1], 0.3, 0.65)


def swings(loads, loop):
    """[(start, contact)] of the times a paw is in the air, in frames, from how far it carries weight; in a loop the
    contact may lie past the last frame, a swing that another clip begins or ends with is left out."""
    n, out = len(loads), []
    ends = range(n) if loop else range(n - 1)
    for i in ends:
        a, b = loads[i], loads[(i + 1) % n]
        if a >= 0.5 > b:
            k = i + 1
            while k - i < n and (loop or k < n) and loads[k % n] < 0.5:
                k += 1
            if (loop or k < n) and loads[k % n] >= 0.5 and min(loads[j % n] for j in range(i + 1, k)) < 0.05:
                v, u = loads[(k - 1) % n], loads[k % n]
                out.append((i + (a - 0.5) / (a - b), k - 1 + (0.5 - v) / (u - v)))
    return out


def landing(loads, soles, loop, s):
    """(how far each frame belongs to a landing, how high its toes must pass) for swings whose sole (degrees up) points
    down at their end: the first rises to 1 over "opens" of the swing, holds until the paw stands and is gone when it
    carries the leg; the second is "clear" through the middle of the swing."""
    n, out, over = len(loads), [0.0] * len(loads), [0.0] * len(loads)
    for a, b in swings(loads, loop):
        long = b - a
        last = [k % n for k in range(int(math.ceil(b - 0.2 * long)), int(b) + 1)]
        need = step(-min((soles[k] for k in last if loads[k] < 0.2), default=0.0), 10.0, 25.0)
        lo, hi = (a + x * long for x in s["opens"])
        for k in range(int(a), int(math.ceil(b + 0.4 * long)) + 1):
            if loop or k < n:
                out[k % n] = max(out[k % n], need * step(k, lo, hi) * (1 - step(k, b + 0.1 * long, b + 0.4 * long)))
                mid = step(k, a + 0.16 * long, a + 0.32 * long) * (1 - step(k, a + 0.75 * long, a + 0.95 * long))
                over[k % n] = max(over[k % n], need * s["clear"] * mid)
    return out, over


def lowest(paw, end, sole):
    """How far below the knuckle (negative) the sole reaches: `paw` turns it, `end` what lies ahead of the tip joint."""
    return min(osk.qrot(paw, (0.0, y, z))[1] if z <= TIP
               else osk.qrot(paw, (0.0, 0.0, TIP))[1] + osk.qrot(end, (0.0, y, z - TIP))[1] for z, y in sole)


def peel(up, s):
    """Degrees the toes turn down so that they still touch the ground with the knuckle `up` over its standing height
    (the tips bend back by the share BACK of it)."""
    ahead = [p for p in s["sole"] if p[0] > 0]
    down = lambda r: -lowest(turn(X, r), turn(X, r * (1 - BACK)), ahead)
    want = down(0.0) + up
    lo, hi = 0.0, s["tilt"]
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if down(mid) < want else (lo, mid)
    return lo


def apply(poses, rest, parents, loop, settings=None, legs=LEGS):
    """The poses of a clip's frames with paws that roll. rest: the skeleton's rest pose (joint_animation.py's poses)."""
    s = dict(SET, **(settings or {}))
    out = [list(p) for p in poses]
    rw = osk.world(rest, parents)
    closed = loop and len(poses) > 2
    for leg in legs:
        _leg(out, rw, rest, parents, closed, s, leg)
    return [[tuple(tuple(c) for c in j) for j in p] for p in out]


def _leg(out, rw, rest, parents, loop, s, leg):
    a, e, h = leg["chain"]
    mid = leg["toes"][0][0]
    frames = out[:-1] if loop else out          # a loop's last pose is its first again
    ws = [osk.world(p, parents) for p in frames]
    turned = [[osk.qmul(w[j][0], osk.qconj(rw[j][0])) for j in range(len(w))] for w in ws]
    at = [{k: w[j][1] for k, j in (("a", a), ("e", e), ("h", h), ("k", mid))} for w in ws]
    hand = [unit(sub(p["k"], p["h"])) for p in at]
    c = smoothed([load(p["k"], d, s) for p, d in zip(at, hand)], s["soft"], loop, mean)
    fold = [math.degrees(math.acos(max(-1.0, min(1.0, dot(unit(sub(p["h"], p["e"])), d))))) for p, d in zip(at, hand)]
    # the way the paw points: the hand's, steady while it stands
    way = []
    for t in turned:
        f = osk.qrot(t[h], (0.0, 0.0, 1.0))
        way.append((f[0], f[2]))
    steady = smoothed([(x * (k + 1e-3), z * (k + 1e-3)) for (x, z), k in zip(way, c)], 6.0, loop,
                      lambda vs, w: (mean([v[0] for v in vs], w), mean([v[1] for v in vs], w)))
    # the hanging toes: their turn against the hand, a little late
    bend = [s["open"] + (s["folded"] - s["open"]) * step(f, 45.0, 95.0) for f in fold]
    bend = smoothed(bend, s["soft"], loop, mean)
    n = len(frames)
    late = [bend[(i - int(round(s["lag"]))) % n if loop else max(0, i - int(round(s["lag"])))] for i in range(n)]
    yaws = [turn(Y, math.degrees(math.atan2(*v))) for v in steady]
    level = turn(X, -FLAT)

    def frame(i, g):
        """(hand, toes, tips) of a frame that belongs to a landing by g."""
        k, d = at[i]["k"], hand[i]
        # hand in line with the leg over the planted paw, and when it comes down
        line = unit(sub(k, at[i]["e"]))
        share = max(c[i], g) * s["straight"]
        ht = osk.qmul(between(d, unit(add(mul(d, 1 - share), mul(line, share)))), turned[i][h])
        rise = peel(max(0.0, k[1] - s["stand"]), s) * (1 - g)        # only a paw that leaves peels off
        flat = osk.qmul(yaws[i], turn(X, FLAT + rise))
        air = mix(osk.qmul(ht, turn(X, late[i] - 8.0)), osk.qmul(yaws[i], turn(X, FLAT - s["land"])), g)
        return ht, mix(air, flat, c[i]), -BACK * rise * c[i] + s["curl"] * (1 - c[i]) * (1 - g)

    soles = []
    for i in range(n):
        f = osk.qrot(osk.qmul(frame(i, 0.0)[1], level), (0.0, 0.0, 1.0))
        soles.append(math.degrees(math.atan2(f[1], math.hypot(f[0], f[2]))))
    lands, over = landing(c, soles, loop, s)
    hands, toes, tips = (list(x) for x in zip(*(frame(i, lands[i]) for i in range(n))))
    ups = []
    toes = smoothed(toes, s["soft"], loop, blend)
    hands = smoothed(hands, s["soft"] / 2, loop, blend)
    tips = smoothed(tips, s["soft"], loop, mean)
    for i in range(n):
        low = lowest(osk.qmul(toes[i], level), osk.qmul(osk.qmul(toes[i], turn(X, tips[i])), level), s["sole"])
        gap = -at[i]["k"][1] - low - s["sink"]
        g = lands[i]                                                 # no paw hovers under weight; a landing one is let down
        gap = gap if gap > 0 else max(-s["reach"], gap) * step(c[i], 0.08 + 0.22 * g, 0.35 + 0.55 * g)
        ups.append(max(gap, over[i] - at[i]["k"][1] - low) if over[i] > 0 else gap)
    ups = smoothed(ups, s["settle"], loop, mean)
    for i in range(n):
        _set(frames[i], ws[i], turned[i], rw, parents, s, leg, add(at[i]["k"], (0.0, ups[i], 0.0)), hands[i], toes[i],
             tips[i], c[i])
    if loop:
        for j in [a, e, h] + [j for t in leg["toes"] for j in t]:
            out[-1][j] = out[0][j]


def _set(pose, w, t, rw, parents, s, leg, knuckle, hand, toe, tip, load_):
    """One frame: the leg's joints worked out for a hand and toes of the given turns with the knuckle at its place."""
    a, e, h = leg["chain"]
    mid = leg["toes"][0][0]
    size = w[h][2][0]
    wrist = sub(knuckle, osk.qrot(osk.qmul(hand, rw[h][0]), mul(pose[mid][1], size)))
    la, lb = length(sub(w[e][1], w[a][1])), length(sub(w[h][1], w[e][1]))
    way = sub(wrist, w[a][1])
    d = min(length(way), (la + lb) * 0.9995)
    u = unit(way)
    pole = sub(w[e][1], w[a][1])
    pole = unit(sub(pole, mul(u, dot(pole, u))))
    x = (la * la - lb * lb + d * d) / (2 * d)
    elbow = add(w[a][1], add(mul(u, x), mul(pole, math.sqrt(max(0.0, la * la - x * x)))))
    turns = {a: osk.qmul(between(sub(w[e][1], w[a][1]), sub(elbow, w[a][1])), t[a]),
             e: osk.qmul(between(sub(w[h][1], w[e][1]), sub(wrist, elbow)), t[e]), h: hand}
    for n, (k, j) in enumerate(leg["toes"]):
        side = 0.0 if n == 0 else math.copysign(s["gather"] * (1 - load_), rw[mid][1][0] - rw[k][1][0])
        turns[k] = osk.qmul(toe, turn((0.0, 0.0, 1.0), side))
        turns[j] = osk.qmul(turns[k], turn(X, tip))
    for j, q in turns.items():
        up = parents[j]
        base = osk.qmul(turns[up], rw[up][0]) if up in turns else w[up][0]
        pos = pose[j][1]
        if any(j == tj for _, tj in leg["toes"]):
            pos = mul(pos, s["tip"])
        pose[j] = (unit4(osk.qmul(osk.qconj(base), osk.qmul(q, rw[j][0]))), pos, pose[j][2])
