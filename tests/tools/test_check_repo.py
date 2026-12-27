"""check_repo.py finds planted secrets and private data, leaves plain text alone, and stays quick on very long lines.
The planted texts are in pieces: the check reads this file too."""
import pathlib
import sys
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import check_repo  # noqa: E402

PLANTED = {
    "password in an address": "git clone https://" + "someone:hunter2hunter2@" + "example.org/x.git",
    "e-mail address": "ask jane.doe" + "@mail.example.org",
    "user folder": "C:/" + "Users/someone/x",
    "absolute path": "made in E:" + "\\tools\\x",
    "access token": "gh" + "p_ABCDEFGHIJKLMNOPQRSTUVWX",
    "password or key in a setting": '{"pass' + 'word": "hunter2hunter2"}',
    "Steam id": "7656" + "1198111111111",
    "home network address": "192." + "168.0.44",
    "AI attribution": "Co-Authored" + "-By: Bot",
}


HEAD = b"GIF89a" + b"\x01\0\x01\0" + b"\x80\0\0" + bytes(6)             # one pixel, two colours
LOOP = b"\x21\xff\x0b" + b"NETSCAPE2.0" + b"\x03\x01\0\0" + b"\0"
FRAME = b"\x21\xf9\x04\0\0\0\0\0" + b"\x2c" + bytes(8) + b"\0" + b"\x02" + b"\x02\x4c\x01" + b"\0"
END = b"\x3b"


def findings(data, name="x.lua"):
    check_repo.found.clear()
    check_repo.file(name, data)
    out = list(check_repo.found)
    check_repo.found.clear()
    return out


class CheckRepoTests(unittest.TestCase):
    def test_planted_texts_are_found(self):
        for what, text in PLANTED.items():
            with self.subTest(what=what):
                self.assertTrue(any(what in f for f in findings(text.encode() + b"\n")), findings(text.encode()))

    def test_a_password_in_an_address_is_not_printed(self):
        text = PLANTED["password in an address"].encode()
        self.assertFalse([f for f in findings(text) if "hunter2" in f])
        special = b"https://" + b"someone:hunt!er22@" + b"example.org/x.git"
        self.assertFalse([f for f in findings(special) if "er22" in f])

    def test_plain_text_and_addresses_are_left_alone(self):
        self.assertEqual(findings(b"-- see https://github.com/matenm/emf-enshrouded and a:b, 1.2.3\n"), [])

    def test_the_moving_pictures_of_the_page_may_be_here(self):
        for name in ("hero", "wolves", "bears", "cats", "legends", "bred", "home"):
            self.assertEqual(findings(HEAD + LOOP + FRAME * 3 + END, "docs/media/%s.gif" % name), [])

    def test_a_picture_with_more_in_it_is_found(self):
        planted = {
            "a comment": HEAD + LOOP + b"\x21\xfe\x05hello\0" + FRAME + END,
            "a comment after the frames": HEAD + FRAME + b"\x21\xfe\x05hello\0" + END,
            "a text on the picture": HEAD + b"\x21\x01\x05hello\0" + FRAME + END,
            "another program's block": HEAD + b"\x21\xff\x0bXMP DataXMP\x05hello\0" + FRAME + END,
            "a longer loop block": HEAD + b"\x21\xff\x0bNETSCAPE2.0\x03\x01\0\0\x05hello\0" + FRAME + END,
            "data after the end": HEAD + FRAME + END + b"hello",
            "cut off": HEAD + FRAME,
            "an old kind of GIF": b"GIF87a" + HEAD[6:] + FRAME + END,
            "a text": b"hello",
            "a PNG": b"\x89PNG\r\n\x1a\n",
            "larger than 8 MB": HEAD + FRAME * (9 * 1024 * 1024 // len(FRAME)) + END,
        }
        for what, data in planted.items():
            with self.subTest(what=what):
                self.assertTrue(findings(data, "docs/media/hero.gif"))

    def test_a_picture_that_is_not_listed_is_found(self):
        whole = HEAD + FRAME + END
        for name in ("docs/media/more.gif", "docs/media/HERO.gif", "docs/hero.gif", "x/docs/media/hero.gif", "docs/media/hero.png", "docs/media/hero", "notes.txt"):
            with self.subTest(name=name):
                self.assertTrue(findings(whole, name))
        self.assertTrue(findings(b"\x89PNG\r\n\x1a\n", "notes.txt"))

    def test_very_long_lines_take_seconds(self):
        size = 1000000
        for piece in (b"a.b-c+", b"x", b"0123456789abcdef", b"a://", b"a://b:", b"token=", b"a@b.", b"C:\\n"):
            with self.subTest(piece=piece):
                start = time.perf_counter()
                findings((piece * (size // len(piece) + 1))[:size])
                self.assertLess(time.perf_counter() - start, 15)


if __name__ == "__main__":
    unittest.main()
