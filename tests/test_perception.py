"""perception 层单元测试：截图计时、血条识别、坐标校准。"""
import os
import tempfile
import unittest

import numpy as np

from perception import calibrate, capture, detect

RED = [200, 30, 30]
HP_LO = [120, 0, 0]
HP_HI = [255, 90, 90]


class TestCapture(unittest.TestCase):
    def test_percentile(self):
        self.assertEqual(capture.percentile([1, 2, 3, 4], 0.5), 2.5)
        self.assertEqual(capture.percentile([], 0.5), 0.0)

    def test_measure_latency(self):
        class Dev:
            def snapshot(self):
                return np.zeros((4, 4, 3), dtype=np.uint8)

        lat = capture.measure_latency(capture.ScreenCapture(device=Dev()), 5)
        self.assertEqual(lat["n"], 5)
        self.assertIn("p95", lat)


class TestDetect(unittest.TestCase):
    def test_bar_ratio(self):
        red = np.full((2, 10, 3), RED, dtype=np.uint8)
        self.assertAlmostEqual(detect.bar_ratio(red, HP_LO, HP_HI), 1.0)
        self.assertEqual(detect.bar_ratio(np.zeros((2, 10, 3), dtype=np.uint8), HP_LO, HP_HI), 0.0)

    def test_detect_state(self):
        frame = np.zeros((100, 200, 3), dtype=np.uint8)
        frame[0:10, 0:50] = RED
        frame[0:10, 100:150] = RED
        roi = {"me_hp": [0.0, 0.0, 0.5, 0.1], "enemy_hp": [0.5, 0.0, 0.5, 0.1]}
        st = detect.detect(frame, roi)
        self.assertAlmostEqual(st["me"]["hp"], 0.5, delta=0.05)
        self.assertTrue(st["enemy"]["visible"])
        self.assertGreater(st["enemy"]["dx"], 0.0)


class TestCalibrate(unittest.TestCase):
    def test_pixel_roundtrip(self):
        self.assertEqual(calibrate.percent_to_pixel((0.5, 0.5), (100, 200)), (50, 100))
        pct = calibrate.pixel_to_percent((50, 100), (100, 200))
        self.assertAlmostEqual(pct[0], 0.5)
        self.assertAlmostEqual(pct[1], 0.5)

    def test_save_load(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "kp.yaml")
        calibrate.save_keypoints(path, {"attack": [0.88, 0.88]})
        self.assertEqual(calibrate.load_keypoints(path)["attack"], [0.88, 0.88])

    def test_interactive(self):
        res = calibrate.interactive_calibrate(["attack"], (1920, 1080), reader=lambda _: "1690,950")
        self.assertAlmostEqual(res["attack"][0], 0.88, delta=0.01)


if __name__ == "__main__":
    unittest.main()
