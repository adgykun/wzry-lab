"""logger.events 单元测试：各类对局事件判定（合成 frame 序列）。"""
import unittest

from logger import events


def rec(t, me_hp=None, foe_hp=None, tower_dist=None, skill=None, attack=False,
        visible=True, last_hit=None, alive=None):
    d = {"t": t, "action": {"skill": skill, "attack": attack}}
    if me_hp is not None:
        d["me"] = {"hp": me_hp}
    if foe_hp is not None:
        d["enemy"] = {"hp": foe_hp, "visible": visible}
    lane = {}
    if tower_dist is not None:
        lane["tower_dist"] = tower_dist
    if last_hit is not None:
        lane["last_hit"] = last_hit
    if alive is not None:
        lane["minions_alive"] = alive
    d["lane"] = lane
    return d


class TestEvents(unittest.TestCase):
    def test_death(self):
        self.assertTrue(events.detect_death({"me": {"hp": 0.1}}, {"me": {"hp": 0.0}}))
        self.assertFalse(events.detect_death({"me": {"hp": 0.1}}, {"me": {"hp": 0.2}}))

    def test_tower_hit(self):
        prev = {"me": {"hp": 0.9}, "lane": {"tower_dist": 650}}
        cur = {"me": {"hp": 0.8}, "lane": {"tower_dist": 650}}
        self.assertTrue(events.detect_tower_hit(prev, cur))
        self.assertIn("tower_hit", events.detect_events(prev, cur))

    def test_bad_trade(self):
        recs = [rec(0, 1.0, 1.0), rec(1, 0.8, 0.98), rec(2, 0.7, 0.95)]
        self.assertIn(0, events.detect_bad_trade(recs))

    def test_skill_miss(self):
        recs = [rec(0, foe_hp=0.8, skill="s1"), rec(0.5, foe_hp=0.8)]
        self.assertEqual(events.detect_skill_miss(recs), [0])

    def test_skill_hit_not_miss(self):
        recs = [rec(0, foe_hp=0.8, skill="s1"), rec(0.3, foe_hp=0.6)]
        self.assertEqual(events.detect_skill_miss(recs), [])

    def test_miss_cs(self):
        recs = [rec(0, last_hit=True, alive=2), rec(1, last_hit=False, alive=1)]
        self.assertEqual(events.detect_miss_cs(recs), [0])

    def test_miss_cs_attacked(self):
        recs = [rec(0, last_hit=True, alive=2, attack=True), rec(1, alive=1)]
        self.assertEqual(events.detect_miss_cs(recs), [])


if __name__ == "__main__":
    unittest.main()
