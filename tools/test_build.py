"""Tests of tools/build.py. Run: python3 -m unittest discover -s tools"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build

BAD_COLORS = ("#002B36", "#FFF", "#F002B36", "#0FF002B36", "#GG002B36", "#", "#FF002B36\n", "# FF002B36")


class ConvertTest(unittest.TestCase):
    def test_colors_become_signed_integers(self):
        cases = {"#FF002B36": -16766154, "#ff002b36": -16766154, "#7FFFFFFF": 2147483647, "#80000000": -2147483648, "#00000000": 0}
        for text, number in cases.items():
            self.assertEqual(number, build.convert(text, "t"), text)

    def test_other_values_stay(self):
        theme = {"kind": "COLOR", "empty": "", "size": 5, "dim": 0.5, "on": True, "off": None, "list": ["a", 1], "late": "a #FFF"}
        self.assertEqual(theme, build.convert(theme, "t"))

    def test_colors_are_converted_anywhere(self):
        self.assertEqual({"look": {"list": [0, {"c": 1}]}}, build.convert({"look": {"list": ["#00000000", {"c": "#00000001"}]}}, "t"))

    def test_a_bad_color_fails_with_its_place_and_value(self):
        for color in BAD_COLORS:
            for node, place in (
                ({"look": {"backgroundColor": color}}, "solarized-dark: look.backgroundColor"),
                ({"tabs": [{"color": "#FF000000"}, {"color": color}]}, "solarized-dark: tabs[1].color"),
            ):
                with self.subTest(color=color, place=place), self.assertRaises(SystemExit) as failure:
                    build.convert(node, "solarized-dark")
                message = str(failure.exception)
                self.assertIn(place + ":", message)
                self.assertIn(repr(color), message)


class MainTest(unittest.TestCase):
    def run_main(self, *args):
        with mock.patch.object(sys, "argv", ["build.py", *args]), contextlib.redirect_stdout(io.StringIO()):
            return build.main()

    def test_the_themes_of_the_repository_are_built(self):
        self.assertEqual(0, self.run_main("--check"))

    def test_a_theme_with_a_bad_color_is_not_built(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "themes" / "my-theme" / "src"
            source.mkdir(parents=True)
            (source.parent / "info.json").write_text(json.dumps({"name": {"en": "Mine"}, "version": 1}), encoding="utf-8")
            theme = source / "theme.json"
            with mock.patch.multiple(build, ROOT=root, THEMES=root / "themes", INDEX=root / "index.json"):
                theme.write_text('{"look": {"backgroundColor": "#002B36"}}', encoding="utf-8")
                for args in ([], ["--check"]):
                    with self.assertRaisesRegex(SystemExit, "my-theme: look.backgroundColor"):
                        self.run_main(*args)
                self.assertFalse((root / "index.json").exists())
                self.assertFalse((source.parent / "my-theme.zip").exists())
                theme.write_text('{"look": {"backgroundColor": "#FF002B36"}}', encoding="utf-8")
                self.assertEqual(0, self.run_main())
                self.assertEqual(0, self.run_main("--check"))


if __name__ == "__main__":
    unittest.main()
