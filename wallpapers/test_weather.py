"""Tests for weather.py. Run: cd wallpapers && python3 -m unittest test_weather -v"""
import unittest
import xml.etree.ElementTree as ET

import make
import weather

SIZES = [make.SIZES["desktop"], make.SIZES["mac"]]


class Grid(unittest.TestCase):
    def test_grid_shape(self):
        self.assertEqual(make.grid_shape(12, 3840, 2160), (4, 3))

    def test_grid_has_every_duck(self):
        svg = weather.weather_grid(3840, 2160)
        self.assertEqual(svg.count("<g transform="), len(weather.WEATHER))
        self.assertIn("11 DUCKS", svg)

    def test_deterministic(self):
        self.assertEqual(weather.weather_grid(3840, 2160), weather.weather_grid(3840, 2160))

    def test_preview_path(self):
        png = make.out_paths("desktop", "x", preview=True)[1]
        self.assertTrue(png.is_relative_to(make.HERE / "preview"))

    def test_missing_duck(self):
        with self.assertRaises(SystemExit) as e:
            weather.weather_grid(3840, 2160, ["rain", "nope"])
        self.assertIn("nope", str(e.exception))

    def test_grid_order_has_every_duck(self):
        self.assertEqual(sorted(weather.GRID_ORDER), sorted(weather.WEATHER))

    def test_tile_for_every_duck(self):
        self.assertEqual(set(weather.TILE), set(weather.WEATHER))


class Scenes(unittest.TestCase):
    def test_every_duck_has_a_scene(self):
        self.assertEqual(set(weather.SCENES), set(weather.WEATHER))

    def test_scene_parses(self):
        for n in weather.WEATHER:
            for w, h in SIZES:
                with self.subTest(n=n, size=w):
                    ET.fromstring(weather.scene(w, h, n))

    def test_scene_deterministic(self):
        for n in weather.WEATHER:
            with self.subTest(n=n):
                self.assertEqual(weather.scene(3840, 2160, n), weather.scene(3840, 2160, n))

    def test_duck_inside(self):
        for n in weather.WEATHER:
            for w, h in SIZES:
                with self.subTest(n=n, size=w):
                    x0, y0, x1, y1 = weather.duck_box(w, h, n)
                    self.assertTrue(0 <= x0 and x1 <= w and 0 <= y0 and y1 <= h)

    def test_face_clear(self):
        for n in weather.WEATHER:
            for w, h in SIZES:
                fb = weather.face_box(w, h, n, pad=0)
                for el in weather.front_layer(w, h, n):
                    with self.subTest(n=n, size=w, el=el[:60]):
                        self.assertFalse(weather.overlaps(weather.box_of(el), fb))


if __name__ == "__main__":
    unittest.main()
