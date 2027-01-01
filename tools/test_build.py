"""Tests of tools/build.py. Run: python3 -m unittest discover -s tools"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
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
        self.output = io.StringIO()
        with mock.patch.object(sys, "argv", ["build.py", *args]), contextlib.redirect_stdout(self.output):
            return build.main()

    def temporary_theme(self, theme_id="my-theme"):
        """Makes build.py work in a temporary folder with one correct theme. Returns its src folder."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        source = root / "themes" / theme_id / "src"
        source.mkdir(parents=True)
        (source.parent / "info.json").write_text(json.dumps({"name": {"en": "Mine"}, "version": 1}), encoding="utf-8")
        (source / "theme.json").write_text('{"look": {"backgroundColor": "#FF002B36"}}', encoding="utf-8")
        paths = mock.patch.multiple(build, ROOT=root, THEMES=root / "themes", INDEX=root / "index.json")
        paths.start()
        self.addCleanup(paths.stop)
        return source

    def add_images(self, source):
        """Writes images (build.py does not look inside them). Returns their bytes by name in the ZIP."""
        images = {"system_wallpaper.png": b"wallpaper", "assets/b.png": b"image b", "assets/a.png": b"image a"}
        (source / "assets").mkdir()
        for name, data in images.items():
            (source / name).write_bytes(data)
        return images

    def test_the_themes_of_the_repository_are_built(self):
        self.assertEqual(0, self.run_main("--check"))

    def test_a_theme_with_a_bad_color_is_not_built(self):
        source = self.temporary_theme()
        theme = source / "theme.json"
        correct = theme.read_text(encoding="utf-8")
        theme.write_text('{"look": {"backgroundColor": "#002B36"}}', encoding="utf-8")
        for args in ([], ["--check"]):
            with self.assertRaisesRegex(SystemExit, "my-theme: look.backgroundColor"):
                self.run_main(*args)
        self.assertFalse(build.INDEX.exists())
        self.assertFalse((source.parent / "my-theme.zip").exists())
        theme.write_text(correct, encoding="utf-8")
        self.assertEqual(0, self.run_main())
        self.assertEqual(0, self.run_main("--check"))

    def test_images_are_packed(self):
        source = self.temporary_theme()
        images = self.add_images(source)
        self.assertEqual(0, self.run_main())
        with zipfile.ZipFile(source.parent / "my-theme.zip") as packed:
            self.assertEqual(["theme.json", "system_wallpaper.png", "assets/a.png", "assets/b.png"], packed.namelist())
            for name, data in images.items():
                self.assertEqual(data, packed.read(name), name)

    def test_check_finds_a_changed_image_and_writes_nothing(self):
        source = self.temporary_theme()
        images = self.add_images(source)
        self.assertEqual(0, self.run_main())
        zip_path = source.parent / "my-theme.zip"
        built = (zip_path.read_bytes(), build.INDEX.read_bytes())
        for name, data in images.items():
            with self.subTest(name=name):
                (source / name).write_bytes(b"X" + data[1:])
                self.assertEqual(1, self.run_main("--check"))
                self.assertEqual(f"stale: {zip_path.relative_to(build.ROOT)}\nstale: index.json\n", self.output.getvalue())
                self.assertEqual(built, (zip_path.read_bytes(), build.INDEX.read_bytes()))
            (source / name).write_bytes(data)

    def test_check_finds_a_missing_zip(self):
        source = self.temporary_theme()
        self.assertEqual(0, self.run_main())
        zip_path = source.parent / "my-theme.zip"
        zip_path.unlink()
        self.assertEqual(1, self.run_main("--check"))
        self.assertEqual(f"stale: {zip_path.relative_to(build.ROOT)}\n", self.output.getvalue())
        self.assertFalse(zip_path.exists())

    def test_a_bad_theme_id_is_not_built(self):
        source = self.temporary_theme("Bad_ID")
        with self.assertRaises(SystemExit) as failure:
            self.run_main()
        self.assertEqual("bad theme id: Bad_ID", str(failure.exception))
        self.assertFalse(build.INDEX.exists())
        self.assertFalse((source.parent / "Bad_ID.zip").exists())


if __name__ == "__main__":
    unittest.main()
