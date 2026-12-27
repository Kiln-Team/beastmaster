"""content/lib/emf_content.lua is the helper the packs' own scripts use; make_mod.py puts a copy into each pack."""
import pathlib
import shutil
import subprocess
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]


class ContentLibTests(unittest.TestCase):
    def test_the_library_returns_its_table_and_names_its_rules(self):
        text = (REPO / "content" / "lib" / "emf_content.lua").read_text(encoding="utf-8")
        self.assertTrue(text.rstrip().endswith("return M"))
        for fn in ("M.add_item", "M.add_recipe", "M.add_text", "M.add_prompt_words", "M.finish", "M.menu_groups"):
            self.assertIn("function " + fn, text)
        self.assertIn("FIXED FOREVER", text)
        self.assertIn("loader.is_server", text)

    def test_add_item_sets_the_level_range(self):
        # A loot item's range is wide (the Bronze Sword: 1..55) and a craft picks a level inside it (33 for a level-3
        # character, live on build 1285601); crafted vanilla items have one level (the own crafting weapons: 3..3).
        text = (REPO / "content" / "lib" / "emf_content.lua").read_text(encoding="utf-8")
        self.assertIn("def.level", text)
        self.assertIn("itemLevelRange", text)


@unittest.skipUnless(shutil.which("lua"), "needs a Lua 5.4 interpreter (lua)")
class ContentLibLuaTests(unittest.TestCase):
    def test_knowledge_tables(self):
        # The game's knowledge tables are static hash maps; a wrong insert breaks every lookup (content_lib_spec.lua)
        spec = REPO / "tests" / "tools" / "content_lib_spec.lua"
        lib = REPO / "content" / "lib" / "emf_content.lua"
        run = subprocess.run([shutil.which("lua"), str(spec), str(lib)], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
