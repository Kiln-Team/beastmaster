"""refit_normals: a baked normal map says the same direction in space on the fitted mesh; tangents follow the game's way."""
import os
import sys

import pytest

np = pytest.importorskip("numpy")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "models"))
import gltf_in  # noqa: E402
import refit_normals as rn  # noqa: E402


def plate(normals, turned=0.0):
    """A square of two triangles whose picture lies upright on it, facing +z; turned about the y axis."""
    c, s = np.cos(turned), np.sin(turned)
    m = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    pos = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float) @ m.T
    uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float)      # v grows down the picture
    nrm = rn.unit(np.asarray(normals, float)) @ m.T
    tris = np.array([[0, 1, 2], [0, 2, 3]])
    tan = np.array(gltf_in.tangents_from_uv(pos, nrm, uv, tris))
    return {"pos": pos, "nrm": nrm, "uv": uv, "tris": tris, "tan": tan}


def picture(x, y, size=16):
    v = np.array([x, y, np.sqrt(1 - x * x - y * y)])
    return np.broadcast_to((v * 127.5 + 127.5).round().astype(np.uint8), (size, size, 3))


def test_made_tangents_point_up_the_picture_as_the_games():
    p = plate([[0, 0, 1]] * 4)
    up = np.cross(p["nrm"][0], p["tan"][0][:3]) * p["tan"][0][3]
    assert np.allclose(up, [0, 1, 0]) and np.allclose(p["tan"][0][:3], [1, 0, 0])


def test_the_same_mesh_gets_the_same_picture():
    p = plate([[0, 0, 1]] * 4)
    n, has, same = rn.refit(p, picture(0.3, 0.2), p, "up")
    assert has.all() and same == 1.0
    assert np.allclose(n, [0.3, 0.2, np.sqrt(1 - 0.13)], atol=0.01)
    n, _, _ = rn.refit(p, picture(0.3, 0.2), p, "down")
    assert np.allclose(n[..., 1], -0.2, atol=0.01)


def test_a_baked_shape_is_taken_out_of_the_old_meshs_normals_and_put_on_the_new_ones():
    # the old mesh's normals lean, and its map says "straight ahead" against them; the new one's normals are straight
    lean = plate([[0.4, 0, 1]] * 4)
    straight = plate([[0, 0, 1]] * 4, turned=0.7)
    f = rn.frame(lean, [0, 1, 2], np.array([[1.0, 0, 0]]))[0]
    x, y, _ = f @ np.array([0, 0, 1.0])
    n, _, _ = rn.refit(lean, picture(x, y), straight, "up")
    assert np.allclose(n, [0, 0, 1], atol=0.02)


def test_a_triangle_the_source_does_not_have_is_flat():
    p, cut = plate([[0, 0, 1]] * 4), plate([[0, 0, 1]] * 4)
    cut["uv"] = cut["uv"] * 0.5
    n, has, same = rn.refit(p, picture(0.3, 0.2), cut, "up")
    assert same == 0.0 and np.allclose(n[has], [0, 0, 1])


def test_green_way_of_a_relief_from_its_slopes():
    y, x = np.mgrid[0:32, 0:32]
    h = np.sin(x * 0.7) * np.cos(y * 0.5)
    down, right = np.gradient(h)
    up = np.dstack([-right, down, np.ones_like(h)])
    px = (rn.unit(up) * 127.5 + 127.5).round().astype(np.uint8)
    p = plate([[0, 0, 1]] * 4)
    assert rn.green_way(p, px) == "up"
    assert rn.green_way(p, 255 - px) == "up"            # dents for bumps: still up
    px = px.copy()
    px[..., 1] = 255 - px[..., 1]
    assert rn.green_way(p, px) == "down"


def test_the_space_between_the_pieces_does_not_count_into_smaller_levels():
    px = np.zeros((8, 8, 1))
    has = np.zeros((8, 8), bool)
    px[:3, :3], has[:3, :3] = 100, True
    px[5, 5] = 7                                        # not covered
    chain = rn.levels(px, has)
    assert [c.shape[0] for c in chain] == [8, 4, 2, 1]
    assert all(np.allclose(c, 100) for c in chain)


def test_roughness_keeps_its_differences_about_the_middle_asked_for():
    rough = np.full((4, 4, 3), 140, np.uint8)
    rough[0, 0] = 60
    m = rn.material(rough, np.ones((4, 4), bool), 230, 6, 213)
    assert m[0, 0].tolist() == [6, 150, 213] and m[3, 3].tolist() == [6, 230, 213]
