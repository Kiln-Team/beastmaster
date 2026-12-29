"""Eyes that shut in the sleep, for creatures whose game skeleton has lid joints that no clip of the game moves
(own_creature.py, "lids"). The creature's lids hang on those joints alone and lie under the skin; as the joints stand
still against the head, no pose of the head can bring them out. In the clips named here the joints lay them on the eyes.

"lids": {
  "joints": {"30": {               a lid joint
    "turn": [x, y, z],             optional: the turn that shuts the lid: an axis times degrees ...
    "about": [x, y, z],            ... about this place
    "move": [x, y, z]              optional: the way that shuts it, after the turn (metres)
  }},                              all in game space (left-handed, y up, forward +z), the creature in its rest pose
  "clips": {"<game clip GUID>": [[seconds, share], ...]}
}                                  how far the lids are shut (0 open, 1 shut) at some times of the clip, eased between them

It comes after everything else a clip gets (also after "still" of own_motion.py). Clips that are not named keep every
byte; on the game skeleton itself ("sidecar": "game", no "paws") they are not copied at all: the graph copy plays the
game's. The clips' GUIDs do not depend on it.
"""
import math
import re

import own_skeleton as osk
from own_motion import add, length, mul, sub

GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
NONE = (0.0, 0.0, 0.0)


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check(cfg, parents):
    """Refuses settings that say nothing or something else than they seem to."""
    def no(text, *args):
        raise SystemExit("own_proportions: lids: " + text % args)

    if not cfg.get("joints"):
        no("\"joints\" is missing")
    if not cfg.get("clips"):
        no("\"clips\" is missing")
    for j, s in cfg["joints"].items():
        if not j.isdigit() or int(j) >= len(parents) or parents[int(j)] is None:
            no("joint %s: a joint of the skeleton that hangs on another one", j)
        for k, v in s.items():
            if k not in ("move", "turn", "about") or len(v) != 3 or not all(number(x) for x in v):
                no("joint %s: %r is not \"move\", \"turn\" or \"about\" with three numbers", j, k)
        if not s.get("move") and not s.get("turn"):
            no("joint %s: \"move\" or \"turn\" is missing", j)
        if ("turn" in s) != ("about" in s):
            no("joint %s: \"turn\" and \"about\" belong together", j)
    for clip, at in cfg["clips"].items():
        if not GUID.match(clip):
            no("%r is not a clip GUID in lower case", clip)
        if not at or any(len(p) != 2 or not number(p[0]) or not number(p[1]) for p in at):
            no("clip %s: [[seconds, share], ...]", clip)
        if any(b[0] <= a[0] for a, b in zip(at, at[1:])):
            no("clip %s: the times do not go up", clip)
        if any(not 0 <= p[1] <= 1 for p in at):
            no("clip %s: a share is from 0 to 1", clip)


def share(at, t):
    """How far the lids are shut `t` seconds into a clip."""
    if t <= at[0][0]:
        return at[0][1]
    for (t0, a), (t1, b) in zip(at, at[1:]):
        if t < t1:
            u = (t - t0) / (t1 - t0)
            return a + (b - a) * u * u * (3 - 2 * u)
    return at[-1][1]


def shut(joint, k):
    """(turn, way) of a lid joint shut by the share k: a place p of the standing creature goes to turn(p) + way."""
    v = joint.get("turn", NONE)
    a = length(v)
    q = mul(v, math.sin(math.radians(a * k) / 2) / a) + (math.cos(math.radians(a * k) / 2),) if a else NONE + (1.0,)
    about = tuple(joint.get("about", NONE))
    return q, add(sub(about, osk.qrot(q, about)), mul(joint.get("move", NONE), k))


def apply(poses, source, fps, bind, parents, cfg):
    """The poses of the clip `source` with its lids shut as far as the settings say; bind: the creature's rest pose."""
    at = cfg["clips"].get(source)
    if not at:
        return poses
    ws = osk.world(bind, parents)
    out = []
    for f, pose in enumerate(poses):
        k, pose = share(at, f / fps), list(pose)
        for name, s in cfg["joints"].items():
            j = int(name)
            pq, pt, ps = ws[parents[j]]
            q, way = shut(s, k)
            # the same turn and way seen from the joint above, which carries them along
            local = osk.qmul(osk.qconj(pq), osk.qmul(q, pq))
            moved = osk.qrot(osk.qconj(pq), sub(add(osk.qrot(q, pt), way), pt))
            jq, jt, js = pose[j]
            pose[j] = (osk.qmul(local, jq), add(osk.qrot(local, jt), tuple(m / c for m, c in zip(moved, ps))), js)
        out.append(pose)
    return out
