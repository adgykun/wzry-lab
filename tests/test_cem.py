"""optimize.cem 单元测试：验证收敛性与边界裁剪。"""
import unittest

from optimize.cem import CEMOptimizer


def _sphere(p):
    return -((p["x"] - 1.5) ** 2 + (p["y"] + 2.0) ** 2)


class TestCEM(unittest.TestCase):
    def test_converges_to_target(self):
        opt = CEMOptimizer(
            {"x": {"min": -5, "max": 5}, "y": {"min": -5, "max": 5}},
            population=20,
            elite_frac=0.25,
            iterations=50,
            seed=0,
        )
        best, history = opt.run(_sphere)
        self.assertLess(abs(best["x"] - 1.5), 0.5)
        self.assertLess(abs(best["y"] + 2.0), 0.5)
        self.assertEqual(len(history), 50)
        # 最优分应随代数单调不降
        bests = [h["best_score"] for h in history]
        self.assertEqual(bests, sorted(bests))

    def test_respects_bounds(self):
        opt = CEMOptimizer({"x": {"min": 0.0, "max": 1.0}}, population=10, iterations=5, seed=1)
        best, _ = opt.run(lambda p: p["x"])
        self.assertGreaterEqual(best["x"], 0.0)
        self.assertLessEqual(best["x"], 1.0)

    def test_invalid_space(self):
        with self.assertRaises(ValueError):
            CEMOptimizer({})


if __name__ == "__main__":
    unittest.main()
