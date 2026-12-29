"""A creature on its own proportions, for make_mod.py: a copy of the game skeleton fitted to the creature, and every
clip of the game creature's animation graph retargeted to it.

The creature's pack entry has "own_proportions":
  sidecar          the fitter's sidecar (blender/fit_to_game_skeleton.py --own-proportions): every game joint moved
                   into the creature's shape; or "game": a creature fitted to the game skeleton as it is, whose
                   clips stay the game's but for "paws" and "lids"
  skeleton_guid    the skeleton copy's GUID (fixed forever, like the model's)
  reference_clip   a game clip whose first frame is the game creature standing (its idle): motions are taken
                   relative to it and put onto the creature standing in its own shape; or "rest": the game skeleton's
                   rest pose, for a creature made in that pose (a model from pictures of the game body)
  clips            a glob of the game clips to retarget (EML dumps of keen::JointAnimation, named <owner>_<guid>.json):
                   every clip the graph can play
  graph            the game creature's animation graph GUID; graph_guid: its copy's GUID
  stand_clip       optional, with "motion" in the sidecar (own_motion.py: legs that fold otherwise than the game
                   creature's): the game clip whose first frame is the game creature standing
  paws             optional, on the sabretooth's skeleton: true or paw_motion.py's settings: front paws that roll
  lids             optional: lid_motion.py's settings: eyes that shut in the sleep, on lid joints the game never moves

The skeleton copy keeps the game skeleton's joints and names (so its hash, and the clips' link to it, stay) and every
bone's frame (the rest rotations); only the joints move, to where the creature stands in its own shape, and its
inverse binds are that pose's. A clip frame becomes: each joint turned in the world as the game creature's turned away
from its standing pose (own_skeleton.retarget), which does not depend on the bones' frames. The frames stay the
game's because the game graph's own nodes (foot IK, leaning, aiming) turn bones about their axes. For the same reason a
clip of offsets (every scale 0: an additive layer's, such as a head turning aside) is not retargeted: the graph copy keeps
the game's.
"""
import glob
import json
import os
import re
import uuid

import joint_animation as ja
import lid_motion
import own_motion as om
import own_skeleton as osk
import paw_motion

GUID = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")
JOINT = re.compile(r"^j(\d+)")


def build(cfg, hier):
    """{"bind": rest pose, "skeleton": {source, guid, rest, skinToJointMatrices}, "clips": [{source, guid, clip}]}.
    cfg: the pack entry's own_proportions (paths already resolved); hier: the game skeleton as EML shows it."""
    rest, parents = osk.rest_of(hier)
    n = len(rest)
    game = cfg["sidecar"] == "game"
    sidecar = {"joints": [{"name": "j%03d" % k} for k in range(n)]}
    if not game:
        with open(cfg["sidecar"], encoding="utf-8") as f:
            sidecar = json.load(f)
    joints, motion = sidecar["joints"], sidecar.get("motion")
    by_index = {}
    for j in joints:  # joint k is "jNNN..." (gamegltf.py's names), whatever the order
        m = JOINT.match(j["name"])
        if not m:
            raise SystemExit("own_proportions: the sidecar joint %r is not named jNNN" % j["name"])
        by_index[int(m.group(1))] = j
    if sorted(by_index) != list(range(n)):
        raise SystemExit("own_proportions: the sidecar's joints are not the skeleton's %d" % n)
    joints = [by_index[k] for k in range(n)]
    want = ja.hierarchy_hash(hier["jointNames"][:n])

    def load_clip(path):
        with open(path, encoding="utf-8") as f:
            clip = json.load(f)
        if clip["jointCount"] != n or clip["hierarchyHash"] & 0xFFFFFFFFFFFFFFFF != want:
            raise SystemExit("own_proportions: %s is a clip of another skeleton" % path)
        return clip

    # only the joints move: every bone keeps the game skeleton's frame, so the game graph's own nodes (foot IK,
    # leaning, aiming) turn bones about the axes they expect; the motion does not depend on the frames (retarget
    # works in the world)
    bind = rest if game else osk.rest_from_world(rest, parents, [osk.blender_to_game(j["own"]) for j in joints])
    ref = rest if cfg["reference_clip"] == "rest" else ja.sample(load_clip(cfg["reference_clip"]), 0, rest)
    stand = ja.sample(load_clip(cfg["stand_clip"]), 0, rest) if motion and cfg.get("stand_clip") else None
    lids, seen = cfg.get("lids"), set()
    if lids:
        lid_motion.check(lids, parents)
    clips = []
    for path in sorted(glob.glob(cfg["clips"])):
        clip = load_clip(path)
        m = GUID.search(os.path.splitext(os.path.basename(path))[0])
        if not m:
            raise SystemExit("own_proportions: %s: the file name does not end in the clip's GUID" % path)
        source = m.group(1)
        seen.add(source)
        if lids and game and not cfg.get("paws") and source not in lids["clips"]:
            continue  # nothing of it would be ours: the graph copy plays the game's
        frames = clip["frameCount"]
        poses = [ja.sample(clip, f, rest) for f in range(frames)]
        if all(abs(s) < 0.01 for _, _, scale in poses[0] for s in scale):
            continue  # offsets, not poses
        poses.append(ja.sample(clip, frames, rest) if clip["flags"] == 1 else ja.sample_end(clip, rest))
        if motion:
            still = om.still_feet(poses, stand, ref, parents, motion) if stand else None
            poses = [om.fit(p, ref, bind, parents, motion, still=still) for p in poses]
        elif not game:
            poses = [osk.retarget(p, ref, bind, parents) for p in poses]
        if cfg.get("paws"):
            poses = paw_motion.apply(poses, bind, parents, clip["flags"] == 1,
                                     cfg["paws"] if isinstance(cfg["paws"], dict) else None)
        if lids:
            poses = lid_motion.apply(poses, source, clip["fps"], bind, parents, lids)
        enc = ja.encode(poses, bind, fps=clip["fps"], loop=clip["flags"] == 1, hierarchy_hash=clip["hierarchyHash"])
        clips.append({"source": source, "guid": str(uuid.uuid5(uuid.UUID(cfg["skeleton_guid"]), source)), "clip": enc})
    gone = sorted(set(lids["clips"]) - seen) if lids else []
    if gone:
        raise SystemExit("own_proportions: lids: no clip %s among %s" % (", ".join(gone), cfg["clips"]))
    if not clips:
        raise SystemExit("own_proportions: no clips match %s" % cfg["clips"])
    skeleton = {"source": hier["hierarchyId"], "guid": cfg["skeleton_guid"], "rest": bind,
                "skinToJointMatrices": osk.inverse_binds(bind, parents)}
    return {"bind": bind, "skeleton": skeleton, "clips": clips}
