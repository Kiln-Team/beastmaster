"""Holes in a model's skin: an edge that only one triangle has is open, and a ring of open edges is a hole (the player
looks into the beast through it) or the rim of a sheet. make_mod's "closed" refuses a body with a hole."""
import collections


def holes(groups, near=1e-4):
    """The rings of open edges of encode.py vertex groups, largest first: [(cm2, corners, (x, y, z) of the middle)].
    Corners within `near` metres count as one, over texture seams and materials."""
    ids, at, edges = {}, [], collections.Counter()
    for g in groups:
        here = []
        for p in g["pos"]:
            key = tuple(round(v / near) for v in p)
            if key not in ids:
                ids[key] = len(at)
                at.append(p)
            here.append(ids[key])
        for t in g["lods"][0]:
            a, b, c = (here[i] for i in t)
            if a != b and b != c and c != a:
                edges.update(((a, b), (b, c), (c, a)))
    out_of = collections.defaultdict(list)
    for (a, b), n in edges.items():
        if n + edges.get((b, a), 0) == 1:
            out_of[a].append(b)
    found = []
    for start in list(out_of):
        while out_of[start]:
            way = [start]
            while out_of.get(way[-1]):
                b = out_of[way[-1]].pop()
                if b in way:
                    i = way.index(b)
                    found.append(_ring([at[k] for k in way[i:]]))
                    way = way[:i + 1]
                else:
                    way.append(b)
    return sorted(found, reverse=True)


def _ring(pts):
    n = len(pts)
    mid = tuple(sum(p[k] for p in pts) / n for k in range(3))
    s = [0.0, 0.0, 0.0]
    for i in range(n):
        u, v = ([p[k] - mid[k] for k in range(3)] for p in (pts[i], pts[(i + 1) % n]))
        s = [s[0] + u[1] * v[2] - u[2] * v[1], s[1] + u[2] * v[0] - u[0] * v[2], s[2] + u[0] * v[1] - u[1] * v[0]]
    return sum(x * x for x in s) ** 0.5 / 2 * 1e4, n, mid


def check(name, groups, most):
    """ValueError when the body has a hole of more than `most` cm2 (a pack creature's "closed")."""
    bad = [h for h in holes(groups) if h[0] > most]
    if bad:
        raise ValueError("%s: %d hole%s in its skin (\"closed\": %g cm2 at most): %s" % (
            name, len(bad), "" if len(bad) == 1 else "s", most,
            "; ".join("%.1f cm2 with %d corners at x %.2f, y %.2f, z %.2f" % ((a, n) + m) for a, n, m in bad[:5])))
