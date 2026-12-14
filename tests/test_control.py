"""control 层单元测试：触控执行（注入 fake device）。"""
import unittest

from control.actuator import Actuator


class FakeDevice:
    def __init__(self):
        self.touches = []
        self.swipes = []

    def touch(self, point):
        self.touches.append(point)

    def swipe(self, start, end, duration=0.2):
        self.swipes.append((start, end, duration))


class TestActuator(unittest.TestCase):
    def test_tap(self):
        dev = FakeDevice()
        Actuator(device=dev).tap((100, 200))
        self.assertEqual(dev.touches[0], (100, 200))

    def test_swipe(self):
        dev = FakeDevice()
        Actuator(device=dev).swipe((1, 2), (3, 4), duration_ms=300)
        self.assertEqual(dev.swipes[0][0], (1, 2))
        self.assertEqual(dev.swipes[0][1], (3, 4))
        self.assertAlmostEqual(dev.swipes[0][2], 0.3)

    def test_press_multi(self):
        dev = FakeDevice()
        Actuator(device=dev).press_multi([(5, 6), (7, 8)])
        self.assertEqual(dev.touches, [(5, 6), (7, 8)])

    def test_calls_recorded(self):
        dev = FakeDevice()
        act = Actuator(device=dev)
        act.tap((1, 1))
        self.assertEqual(act.calls[0][0], "tap")


if __name__ == "__main__":
    unittest.main()
