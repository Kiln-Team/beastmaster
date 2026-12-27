"""A model's normal and roughness pictures made to fit the model as a pack has it (NumPy, Pillow).

  python tools/models/refit_normals.py <source.glb> <fitted.glb> <hierarchy.json> <out_dir> [--materials 2] [--slot 0]
      [--green up|down] [--size 1024] [--material-size 512] [--strength 1.0] [--relief] [--rough 230] [--red 6] [--ao 213]

A baked normal map holds the difference between the surface and the normals of the very mesh it was made for. Fitted onto
a game skeleton the mesh has other normals (its shape changed, shared_normals.py evens them out over the seams), so the
picture as it is draws the old mesh's triangles onto the new one. Here every texel's normal is taken into space with the
source mesh, turned as its triangle was turned by the fit, and written again against the normals and tangents that
make_mod.py gives the fitted mesh. Both meshes need the same texture places (fit_to_game_skeleton.py --keep-uvs);
a triangle only the fitted one has (a cut mouth) gets a flat normal.

--green: which way green grows in the source picture (default: measured, green_way()). Meshy's multi-image models have
it grow up the picture, its retextures of them down. Written maps are the game's: green grows up the picture,
cross(normal, tangent) * w is the up direction. --strength scales the slope: a retexture's map is a faint one made from
its colours (about 1.5 degrees), the game's animals have about 10.
--relief: the source picture is such a faint map: it holds no shape of a mesh, so its slopes are kept as they are on the
fitted mesh (only green is turned, --strength applied, and the space between the pieces left out).
--rough: the material map's green (roughness, 0 to 255) where the source's roughness is at its median; the source's own
differences (a wet nose, eyes) are kept. --red and --ao fill the other two channels. The defaults are the averages of the
game wolf's map, which a pack without a material map wears.
Writes normal_mipNN.png and material_mipNN.png, every level down to 1x1; space between the pieces does not count into a
smaller level.
"""
import io
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gltf_in  # noqa: E402
import shared_normals  # noqa: E402

OUTSIDE = 0.02  # how far a triangle's texels reach over its edges (in weights), against gaps along them


def source_mesh(path):
    """The glb's triangles in game space (x mirrored; no nodes: a turn or scale is part of the fit): pos, nrm, tan, uv, tris."""
    gltf, binc = gltf_in.read_glb(path)
    pos, nrm, uv, tan, tris = [], [], [], [], []
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            a = prim["attributes"]
            p, n, u = (gltf_in.accessor(gltf, binc, a[k]) for k in ("POSITION", "NORMAL", "TEXCOORD_0"))
            idx = gltf_in.accessor(gltf, binc, prim["indices"])
            idx = [i[0] if isinstance(i, (tuple, list)) else i for i in idx]
            t = [tuple(idx[i:i + 3]) for i in range(0, len(idx) - 2, 3)]
            tris += [tuple(i + len(pos) for i in x) for x in t]
            tan += gltf_in.accessor(gltf, binc, a["TANGENT"]) if "TANGENT" in a else gltf_in.tangents_from_uv(p, n, u, t)
            pos, nrm, uv = pos + list(p), nrm + list(n), uv + list(u)
    flip = np.array([-1.0, 1.0, 1.0])
    return {"pos": np.array(pos) * flip, "nrm": np.array(nrm) * flip, "uv": np.array(uv), "tris": np.array(tris),
            "tan": np.array(tan) * np.array([-1.0, 1.0, 1.0, -1.0])}


def fitted_mesh(path, hierarchy, materials, slot):
    """The fitted glb's group in material `slot` as make_mod.py builds it."""
    with open(hierarchy, encoding="utf-8") as f:
        groups, _ = gltf_in.load_groups(path, json.load(f), material_count=materials)
    shared_normals.share(groups)
    g = next(g for g in groups if g["material"] == slot)
    return {k: np.array(g[k], dtype=float) for k in ("pos", "nrm", "tan", "uv")} | {"tris": np.array(g["lods"][0])}


def pictures(path):
    """(normal picture, roughness picture) of the glb's first material, (H, W, 3) uint8 or None each."""
    from PIL import Image
    gltf, binc = gltf_in.read_glb(path)
    m = gltf["materials"][0]
    out = []
    for t in (m.get("normalTexture"), m.get("pbrMetallicRoughness", {}).get("metallicRoughnessTexture")):
        if t is None:
            out.append(None)
            continue
        view = gltf["bufferViews"][gltf["images"][gltf["textures"][t["index"]]["source"]]["bufferView"]]
        at = view.get("byteOffset", 0)
        with Image.open(io.BytesIO(bytes(binc[at:at + view["byteLength"]]))) as im:
            out.append(np.asarray(im.convert("RGB")))
    return out


def by_places(mesh):
    """{the triangle's three texture places, sorted: its corners in that order}"""
    out = {}
    for t in mesh["tris"]:
        keys = [struct.pack("<2f", *mesh["uv"][i]) for i in t]
        order = sorted(range(3), key=lambda k: keys[k])
        out[tuple(keys[k] for k in order)] = [int(t[k]) for k in order]
    return out


def texels(places, size):
    """A triangle's texels and their weights of its three corners: (rows, columns, weights (N, 3))"""
    q = np.asarray(places) * size - 0.5
    lo, hi = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int)
    d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[1, 1] - q[0, 1]) * (q[2, 0] - q[0, 0])
    if abs(d) < 1e-9:
        return None
    x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
    w1 = ((x - q[0, 0]) * (q[2, 1] - q[0, 1]) - (y - q[0, 1]) * (q[2, 0] - q[0, 0])) / d
    w2 = ((q[1, 0] - q[0, 0]) * (y - q[0, 1]) - (q[1, 1] - q[0, 1]) * (x - q[0, 0])) / d
    w = np.stack([1 - w1 - w2, w1, w2], -1)
    k = (w > -OUTSIDE).all(-1)
    return y[k] % size, x[k] % size, w[k]


def frame(mesh, corners, w):
    """The tangent, the up-the-picture direction and the normal at the weights `w`, (N, 3, 3) with them as rows"""
    n, t = mesh["nrm"][corners], mesh["tan"][corners]
    b = np.cross(n, t[:, :3]) * np.sign(t[:, 3:])
    return np.stack([w @ t[:, :3], w @ b, w @ n], 1)


def turn(a, b):
    """The matrix that takes normals of triangle `a` (3 corners) to triangle `b`: the fit's inverse transpose."""
    def basis(p):
        e1, e2 = p[1] - p[0], p[2] - p[0]
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n)
        return np.stack([e1, e2, n / np.sqrt(ln)], 1) if ln > 1e-12 else None
    a, b = basis(a), basis(b)
    if a is None or b is None:
        return None
    return np.linalg.inv(b @ np.linalg.inv(a)).T


def decode(rgb, green, strength=1.0):
    """The picture's normals, y up the picture"""
    v = rgb.astype(float) / 127.5 - 1
    v[..., 1] *= -1 if green == "down" else 1
    v[..., :2] *= strength
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def refit(source, picture, fitted, green="down", strength=1.0):
    """The normals (size, size, 3) of `picture` for the fitted mesh (y up the picture), which texels are covered, and the
    share of the fitted mesh's triangles that the source has too"""
    size = picture.shape[0]
    seen = decode(picture, green, strength)
    out = np.zeros((size, size, 3))
    out[..., 2] = 1
    has = np.zeros((size, size), bool)
    old, same = by_places(source), 0
    for key, corners in by_places(fitted).items():
        at = texels(fitted["uv"][corners], size)
        if at is None:
            continue
        rows, cols, w = at
        has[rows, cols] = True
        if key not in old:
            out[rows, cols] = (0, 0, 1)
            continue
        same += 1
        m = turn(source["pos"][old[key]], fitted["pos"][corners])
        if m is None:
            continue
        n = np.einsum("nk,nkj->nj", seen[rows, cols], frame(source, old[key], w))
        n = unit(n @ m.T)
        f = frame(fitted, corners, w)
        det = np.linalg.det(f)
        ok = abs(det) > 1e-3
        c = np.zeros_like(n)
        c[:, 2] = 1
        c[ok] = np.linalg.solve(np.transpose(f[ok], (0, 2, 1)), n[ok][:, :, None])[:, :, 0]
        c = unit(c)
        c[c[:, 2] < 0.1] = (0, 0, 1)        # turned away from the surface: a fold of the fit
        out[rows, cols] = c
    return out, has, same / max(len(fitted["tris"]), 1)


def relief(picture, fitted, green="down", strength=1.0):
    """A picture of fine relief for the fitted mesh: its own slopes, y up the picture, and which texels are covered."""
    has = np.zeros(picture.shape[:2], bool)
    for t in fitted["tris"]:
        at = texels(fitted["uv"][t], picture.shape[0])
        if at is not None:
            has[at[0], at[1]] = True
    return decode(picture, green, strength), has


def seams(mesh, picture, green):
    """The mean angle (degrees) between the normals of the two sides of the texture seams: small when `green` is right."""
    size = picture.shape[0]
    seen = decode(picture, green)
    edges, worst = {}, []
    for t in mesh["tris"]:
        for k in range(3):
            i, j, o = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            key = tuple(sorted(tuple(np.round(mesh["pos"][x], 6)) for x in (i, j)))
            edges.setdefault(key, []).append((i, j, o))
    for sides in edges.values():
        if len(sides) != 2:
            continue
        (i, j, o), (k, m, q) = sides
        if np.allclose(mesh["pos"][i], mesh["pos"][m]):
            k, m = m, k
        if np.allclose(mesh["uv"][i], mesh["uv"][k]) and np.allclose(mesh["uv"][j], mesh["uv"][m]):
            continue
        n = []
        for corners in ((i, j, o), (k, m, q)):
            w = np.array([[0.47, 0.47, 0.06]])
            u = (w @ mesh["uv"][list(corners)])[0]
            x = seen[int(u[1] * size) % size, int(u[0] * size) % size]
            n.append(unit(x @ frame(mesh, list(corners), w)[0]))
        worst.append(np.degrees(np.arccos(np.clip(n[0] @ n[1], -1, 1))))
    return float(np.mean(worst)) if worst else 0.0


def green_way(mesh, picture):
    """"up" or "down". A baked map (the mesh's shape in it) agrees over the texture seams only the right way; a map of fine
    relief only is the slope of some height, whose cross derivatives are the same."""
    up, down = seams(mesh, picture, "up"), seams(mesh, picture, "down")
    if abs(up - down) > 3:
        return "up" if up < down else "down"
    v = picture.astype(float)
    x, y = np.gradient(v[..., 0], axis=0).ravel(), np.gradient(v[..., 1], axis=1).ravel()
    return "down" if (x * y).sum() > 0 else "up"


def levels(px, has, fix=lambda p: p):
    """Every level of px (size, size, C) down to 1x1: only covered texels count, what is left between the pieces takes
    the next smaller level's value"""
    chain, weight = [px * has[..., None]], [has.astype(float)]
    while chain[-1].shape[0] > 1:
        s = chain[-1].shape[0] // 2
        half = [a.reshape(s, 2, s, 2, -1).sum((1, 3)) for a in (chain[-1], weight[-1][..., None])]
        full = np.maximum(half[1], 1e-9)
        chain.append(half[0] / full * np.minimum(half[1], 1))
        weight.append(np.minimum(half[1][..., 0], 1))
    out = [None] * len(chain)
    out[-1] = fix(chain[-1] if weight[-1][0, 0] else px.mean((0, 1), keepdims=True))
    for i in range(len(chain) - 2, -1, -1):
        up = out[i + 1].repeat(2, 0).repeat(2, 1)
        full = weight[i][..., None]
        out[i] = fix(np.where(full > 0, chain[i] / np.maximum(full, 1e-9), up))
    return out


def shrink(chain, size):
    return chain[next(i for i, c in enumerate(chain) if c.shape[0] == size):]


def write(folder, kind, chain):
    from PIL import Image
    os.makedirs(folder, exist_ok=True)
    for i, px in enumerate(chain):
        Image.fromarray(np.clip(px + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(folder, "%s_mip%02d.png" % (kind, i)))


def material(rough, has, middle, red, ao):
    """The material map: the source's roughness moved so that its median is `middle`"""
    r = rough[..., 1].astype(float)
    g = np.clip(r - np.median(r[has]) + middle, 0, 255)
    return np.dstack([np.full_like(g, red), g, np.full_like(g, ao)])


def main(argv):
    flags = {"--materials": "2", "--slot": "0", "--green": "", "--size": "1024", "--material-size": "512",
             "--strength": "1", "--rough": "230", "--red": "6", "--ao": "213"}
    names, i, faint = [], 0, "--relief" in argv
    argv = [a for a in argv if a != "--relief"]
    while i < len(argv):
        if argv[i] in flags and i + 1 < len(argv):
            flags[argv[i]] = argv[i + 1]
            i += 1
        elif argv[i].startswith("--"):
            raise SystemExit(__doc__)
        else:
            names.append(argv[i])
        i += 1
    if len(names) != 4 or flags["--green"] not in ("", "down", "up"):
        raise SystemExit(__doc__)
    source, fitted = source_mesh(names[0]), fitted_mesh(names[1], names[2], int(flags["--materials"]), int(flags["--slot"]))
    normal, rough = pictures(names[0])
    if normal is None:
        raise SystemExit("%s has no normal map" % names[0])
    green = flags["--green"] or green_way(source, normal)
    if faint:
        (n, has), same = relief(normal, fitted, green, float(flags["--strength"])), 1.0
    else:
        n, has, same = refit(source, normal, fitted, green, float(flags["--strength"]))
    chain = shrink(levels(n, has, unit), int(flags["--size"]))
    write(names[3], "normal", [c * 127.5 + 127.5 for c in chain])
    done = ["normal %d levels (green grew %s)" % (len(chain), green)]
    if rough is not None:
        m = material(rough, has, *(float(flags[k]) for k in ("--rough", "--red", "--ao")))
        chain = shrink(levels(m, has), int(flags["--material-size"]))
        write(names[3], "material", chain)
        done.append("material %d levels" % len(chain))
    print("REFIT %s%s, in %s" % (", ".join(done), "" if faint else "; %.1f %% of the triangles are the source's" % (same * 100),
                                 names[3]))


if __name__ == "__main__":
    main(sys.argv[1:])
