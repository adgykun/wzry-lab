"""analysis.metrics 单元测试（合成数据，确定性断言）。"""
import unittest

from analysis import metrics


def _rec(t, me_hp, foe_hp, tower_dist=900.0, skill=None, visible=True):
    return {
        "t": t,
        "me": {"hp": me_hp},
        "enemy": {"hp": foe_hp, "visible": visible},
        "lane": {"tower_dist": tower_dist},
        "action": {"skill": skill},
    }


class TestMetrics(unittest.TestCase):
    def test_hit_and_trade(self):
        recs = [
            _rec(0.0, 1.0, 0.8, tower_dist=900.0),
            _rec(0.2, 1.0, 0.6, tower_dist=880.0, skill="s1"),
            _rec(0.5, 1.0, 0.4, tower_dist=850.0),
        ]
        m = metrics.compute(recs)
        self.assertEqual(m["deaths"], 0)
        self.assertAlmostEqual(m["hit_rate"], 1.0, places=6)
        self.assertAlmostEqual(m["trade_net"], 0.4, places=6)
        self.assertAlmostEqual(m["tower_progress"], 50.0 / 900.0, places=5)

    def test_death_detected(self):
        recs = [_rec(0.0, 1.0, 0.5), _rec(1.0, 0.0, 0.5)]
        self.assertEqual(metrics.compute_deaths(recs), 1)

    def test_skill_miss(self):
        recs = [_rec(0.0, 1.0, 0.8, skill="s1"), _rec(0.5, 1.0, 0.8)]
        self.assertEqual(metrics.compute_hit_rate(recs), 0.0)

    def test_flat_fields_compat(self):
        recs = [
            {"t": 0.0, "me_hp": 1.0, "foe_hp": 0.8},
            {"t": 0.3, "me_hp": 0.9, "foe_hp": 0.5},
        ]
        m = metrics.compute(recs)
        # 敌方掉 0.3，我方掉 0.1 -> 净值 0.2
        self.assertAlmostEqual(m["trade_net"], 0.2, places=6)

    def test_score_formula(self):
        m = {"trade_net": 0.4, "hit_rate": 1.0, "deaths": 1, "tower_progress": 0.5}
        expected = 0.4 + 2 * 1.0 - 3 * 1 + 0.5 * 0.5
        self.assertAlmostEqual(metrics.score(m), expected, places=6)

    def test_empty(self):
        m = metrics.compute([])
        self.assertEqual(m["deaths"], 0)
        self.assertEqual(m["hit_rate"], 0.0)
        self.assertEqual(m["trade_net"], 0.0)
        self.assertEqual(m["tower_progress"], 0.0)


if __name__ == "__main__":
    unittest.main()
