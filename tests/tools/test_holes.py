"""holes.py: open rings in a creature's skin, and make_mod's "closed" that refuses a body with one."""
import json
import os
import pathlib
import sys
import unittest

REPO = pathlib.Path(os.path.abspath(__file__)).parents[2]
sys.path.insert(0, str(REPO / "tools" / "models"))
import holes  # noqa: E402

CORNERS = [(x, y, z) for x in (0.0, 0.1) for y in (0.0, 0.1) for z in (0.0, 0.1)]
SIDES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(leave_out=()):
    """A box of 10 cm; every side has corners of its own, as over texture seams."""
    pos, tris = [], []
    for i, side in enumerate(SIDES):
        if i not in leave_out:
            a = len(pos)
            pos += [CORNERS[c] for c in side]
            tris += [(a, a + 1, a + 2), (a, a + 2, a + 3)]
    return {"pos": pos, "lods": [tris]}


class HolesTests(unittest.TestCase):
    def test_a_whole_skin_has_none_also_over_texture_seams_and_materials(self):
        self.assertEqual(holes.holes([box()]), [])
        self.assertEqual(holes.holes([box(leave_out=(5,)), box(leave_out=(0, 1, 2, 3, 4))]), [])

    def test_a_missing_side_is_a_hole_with_its_size_and_place(self):
        (area, corners, middle), = holes.holes([box(leave_out=(5,))])
        self.assertAlmostEqual(area, 100.0, places=3)
        self.assertEqual(corners, 4)
        self.assertEqual([round(v, 3) for v in middle], [0.05, 0.05, 0.1])
        self.assertEqual(len(holes.holes([box(leave_out=(0, 1))])), 2)

    def test_closed_refuses_a_larger_hole_and_says_where(self):
        holes.check("mule", [box()], 1.0)
        holes.check("mule", [box(leave_out=(5,))], 101.0)
        with self.assertRaisesRegex(ValueError, r"mule: 1 hole in its skin.*100\.0 cm2 with 4 corners at x 0\.05"):
            holes.check("mule", [box(leave_out=(5,))], 1.0)

    def test_every_mule_must_be_closed(self):
        pack = json.loads((REPO / "tools" / "models" / "packs" / "beastmaster_wilds.json").read_text(encoding="utf-8"))
        mules = {c["name"]: c.get("closed") for c in pack["creatures"] if "mule" in c["name"]}
        self.assertEqual(mules, dict.fromkeys(("wilds_mule", "wilds_mule_grey", "wilds_mule_black", "wilds_packmule"), 1.0))


if __name__ == "__main__":
    unittest.main()
