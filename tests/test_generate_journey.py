import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_journey as journey  # noqa: E402

NAMES = ["Cognizant", "WellsFargo", "Optum", "QuidelOrtho", "Providence", "Otto"]


class LogoDiscoveryTests(unittest.TestCase):
    def logos(self, root: Path, names) -> None:
        for index, name in enumerate(names, 1):
            (root / f"{index}.{name}.png").touch()

    def test_orders_numbered_logos_and_ignores_other_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.logos(root, NAMES)
            (root / "Hyderabad Skyline Reference.jpg").touch()
            (root / "Career.pdf").touch()
            paths = journey.discover_logos(root)
        self.assertEqual([path.name for path in paths], [f"{i}.{name}.png" for i, name in enumerate(NAMES, 1)])

    def test_rejects_logo_that_does_not_match_company(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.logos(root, ["Cognizant", "Optum", "WellsFargo", "QuidelOrtho", "Providence", "Otto"])
            with self.assertRaises(ValueError):
                journey.discover_logos(root)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ET.fromstring(journey.render())
        cls.timeline = journey.plan()
        points = journey.flight_path()
        cls.frames = journey.animate_frames(cls.timeline, (points, *journey.flight_profile(points)))

    def test_animations_have_valid_key_times(self):
        for element in self.root.iter():
            if element.get("keyTimes") is None:
                continue
            times = [float(value) for value in element.get("keyTimes").split(";")]
            self.assertEqual(len(times), len(element.get("values").split(";")))
            self.assertEqual((times[0], times[-1]), (0.0, 1.0))
            self.assertEqual(times, sorted(times))

    def test_ids_are_unique(self):
        ids = [element.get("id") for element in self.root.iter() if element.get("id")]
        self.assertEqual(len(ids), len(set(ids)))

    def test_camera_is_clamped_and_plane_stays_in_view(self):
        self.assertTrue(all(0 <= frame["cam"] <= journey.CAM_MAX for frame in self.frames))
        flying = [frame for frame in self.frames if self.timeline["board"] <= frame["time"] < self.timeline["deplane"]]
        self.assertTrue(flying)
        for frame in flying:
            x, y, _ = frame["plane"]
            self.assertTrue(60 < x - frame["cam"] < journey.WIDTH - 60)
            self.assertTrue(80 < y <= journey.GROUND)

    def test_camera_never_moves_backwards(self):
        # The parked plane is led further ahead than the figure stepping off it; the backdrop must not rock back.
        cams = [frame["cam"] for frame in self.frames]
        for earlier, later in zip(cams, cams[1:]):
            self.assertGreaterEqual(later, earlier - 1e-9)

    def test_covid_particles_drift_only_during_covid(self):
        on, off = journey.covid_window(self.timeline)
        stops = {stop.key: arrival for stop, arrival, _ in self.timeline["stops"]}
        self.assertLess(stops["wells-fargo"], on)
        self.assertLess(off, stops["quidelortho"])
        drift = next(element for element in self.root.iter() if element.get("id") == "covid-drift")
        opacity = next(child for child in drift if child.get("attributeName") == "opacity")
        total = self.timeline["total"]
        for key, value in zip(opacity.get("keyTimes").split(";"), opacity.get("values").split(";")):
            if float(value) > 0:
                self.assertTrue(on <= float(key) * total <= off, key)

    def frame_at(self, time: float) -> dict:
        return min(self.frames, key=lambda frame: abs(frame["time"] - time))

    def test_walks_from_the_start_while_graduating(self):
        start = self.frame_at(journey.WALK_IN)["x"]
        during_graduation = [self.frame_at(t)["x"] for t in (1.0, 2.0, 3.0, journey.GRAD_START + journey.GRAD_TIME)]
        self.assertEqual(during_graduation, sorted(during_graduation))
        self.assertGreater(during_graduation[0], start)

    def test_never_overlaps_the_plane_and_hides_while_flying(self):
        half_width, span = 15, journey.PLANE_SCALE * 38
        for frame in self.frames:
            time, x, scale = frame["time"], frame["x"], frame["scale"]
            if self.timeline["takeoff"] <= time < self.timeline["parked"]:
                self.assertEqual(frame["visible"], 0)
            elif frame["visible"] and scale > 0.6:
                plane_x = frame["plane"][0]
                if self.timeline["pack"] <= time < self.timeline["takeoff"]:
                    self.assertLess(x + half_width * scale, plane_x - span)
                elif time >= self.timeline["deplane"]:
                    self.assertGreater(x - half_width * scale, plane_x + span)


class SkylineTests(unittest.TestCase):
    def test_missing_skyline_image_is_reported_by_name(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, journey.SKYLINES[0].file):
                journey.skyline_art(Path(folder))

    def test_paper_around_the_drawing_is_transparent_and_buildings_are_opaque(self):
        from PIL import Image, ImageDraw

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "skyline.png"
            image = Image.new("L", (60, 40), 255)
            ImageDraw.Draw(image).rectangle((20, 10, 40, 30), outline=0, width=2)
            image.save(path)
            result = journey.skyline_image(path, (0, 0, 60, 30))
        self.assertEqual(result.getpixel((2, 2))[3], 0)
        self.assertEqual(result.getpixel((30, 20))[3], 255)

    def test_skyline_pieces_do_not_overlap(self):
        spans = sorted((sky.x, sky.x + (sky.box[2] - sky.box[0]) * sky.scale) for sky in journey.SKYLINES)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    def test_each_city_is_one_continuous_skyline_filling_the_final_view(self):
        spans = sorted((sky.x, sky.x + (sky.box[2] - sky.box[0]) * sky.scale) for sky in journey.SKYLINES)
        cities = [[spans[0]]]
        for span in spans[1:]:
            if span[0] - cities[-1][-1][1] > 300:  # the flight separates the two cities
                cities.append([])
            cities[-1].append(span)
        self.assertEqual(len(cities), 2)
        for city in cities:
            for (_, end), (start, _) in zip(city, city[1:]):
                self.assertLessEqual(start - end, 12)
        view = journey.CAM_MAX * journey.LANDMARK_DEPTH
        self.assertLessEqual(cities[1][0][0], view)
        self.assertGreaterEqual(cities[1][-1][1], view + journey.WIDTH - 30)


class StoryTests(unittest.TestCase):
    STORIES = [journey.GRADUATION, *journey.STOPS, journey.OTTO]

    def test_otto_is_ongoing_up_to_the_year_of_generation(self):
        self.assertIn("PRESENT", journey.OTTO.tag)
        self.assertIn(str(max(journey.CURRENT_YEAR, 2024)), journey.OTTO.tag)
        for skill in ("AWS", "GCP", "agents", "skills"):
            self.assertIn(skill, journey.OTTO.detail)

    def test_titles_tell_a_career_story_not_the_props(self):
        props = ("cap", "laptop", "bag", "backpack", "mask", "plane")
        for story in self.STORIES:
            self.assertFalse(any(prop in story.title.lower().split() for prop in props), story.title)

    def test_no_team_sizes_for_quidelortho_or_providence(self):
        for story in self.STORIES:
            if story.key in ("quidelortho", "providence"):
                self.assertNotRegex(story.detail, r"\d|team of|developers")

    def test_story_text_fits_the_card(self):
        for story in self.STORIES:
            self.assertLessEqual(len(story.title), 36, story.title)
            self.assertLessEqual(len(story.detail), 104, story.detail)
            self.assertLessEqual(len(story.tag), 60, story.tag)


if __name__ == "__main__":
    unittest.main()
