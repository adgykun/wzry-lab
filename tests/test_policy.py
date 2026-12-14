"""policy 层单元测试：规则决策、DAgger 小模型、动作原语。"""
import unittest

import numpy as np

from control import primitives
from policy import model, rules


class TestRules(unittest.TestCase):
    def setUp(self):
        self.policy = {
            "engage_hp": {"value": 0.6},
            "retreat_hp": {"value": 0.4},
            "recall_hp": {"value": 0.1},
            "skill_dist": {"value": 500},
        }

    def test_engage(self):
        a = rules.decide({"me": {"hp": 0.9}, "enemy": {"hp": 0.5, "dist": 300, "visible": True}}, self.policy)
        self.assertEqual(a["skill"], "skill_1")
        self.assertTrue(a["attack"])

    def test_recall(self):
        a = rules.decide({"me": {"hp": 0.05}, "enemy": {"hp": 0.9, "dist": 800, "visible": True}}, self.policy)
        self.assertTrue(a["recall"])

    def test_retreat(self):
        a = rules.decide({"me": {"hp": 0.3}, "enemy": {"hp": 0.9, "dist": 300, "visible": True}}, self.policy)
        self.assertEqual(a["angle"], 180.0)

    def test_lost_vision(self):
        a = rules.decide({"me": {"hp": 0.9}, "enemy": {"hp": 0.9, "visible": False}}, self.policy)
        self.assertEqual(a["move"], 1)
        self.assertEqual(a["angle"], 90.0)


class TestPolicyModel(unittest.TestCase):
    def test_train_predict(self):
        rng = np.random.default_rng(0)
        X = rng.random((200, 15))
        y = (X[:, 0] > 0.5).astype(int)
        m = model.PolicyModel(seed=0).train(X, y)
        self.assertGreater(m.score(X, y), 0.8)
        self.assertEqual(len(m.predict(X[:7])), 7)

    def test_state_to_vector_length(self):
        v = model.state_to_vector({"me": {"hp": 0.5, "cd": [1, 2, 3]}, "enemy": {}, "lane": {}})
        self.assertEqual(len(v), 15)


class TestPrimitives(unittest.TestCase):
    def test_angle_to_offset(self):
        self.assertAlmostEqual(primitives.angle_to_offset(0, 10)[0], 10)
        self.assertAlmostEqual(primitives.angle_to_offset(0, 10)[1], 0)
        dx, dy = primitives.angle_to_offset(90, 10)
        self.assertAlmostEqual(dx, 0)
        self.assertAlmostEqual(dy, -10)

    def test_move_calls_swipe(self):
        class FakeAct:
            def __init__(self):
                self.swipes = []

            def swipe(self, s, e, duration_ms=200):
                self.swipes.append((s, e))

        fa = FakeAct()
        primitives.move(fa, 0.0, {"joystick_center": [0.18, 0.72]}, [1920, 1080])
        self.assertEqual(len(fa.swipes), 1)


if __name__ == "__main__":
    unittest.main()
