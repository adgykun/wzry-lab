"""流水线单元测试：错题本存取、联赛晋级、主循环、压测。"""
import os
import tempfile
import unittest

import numpy as np

import bench_latency
import run_match
from analysis import mine
from optimize import league


class TestMine(unittest.TestCase):
    def test_save_load_list(self):
        d = tempfile.mkdtemp()
        clip = np.zeros((5, 10, 20, 3), dtype=np.uint8)
        path = mine.save_bad_case("death", "m1", 12.6, clip, out_dir=os.path.join(d, "bad"))
        frames, meta = mine.load_bad_case(path)
        self.assertEqual(frames.shape, (5, 10, 20, 3))
        self.assertEqual(meta["event"], "death")
        self.assertEqual(mine.list_bad_cases(os.path.join(d, "bad")), {"death": 1})


class TestLeague(unittest.TestCase):
    def test_try_promote_updates_champion(self):
        lg = league.League({"frozen": [8, 8], "heldout": [8, 8]})
        self.assertTrue(lg.try_promote({"frozen": [10, 10], "heldout": [9, 9]}))
        self.assertEqual(lg.champion["frozen"], [10, 10])
        self.assertFalse(lg.try_promote({"frozen": [5, 5], "heldout": [5, 5]}))


class _FakeCapture:
    def __init__(self):
        self.n = 0

    def grab(self):
        self.n += 1
        return self.n


class _Recorder:
    def __init__(self):
        self.logs = []

    def log(self, record):
        self.logs.append(record)


class TestRunMatch(unittest.TestCase):
    def test_run_loop(self):
        rec = _Recorder()
        runner = run_match.MatchRunner(
            capture=_FakeCapture(),
            detect_fn=lambda f: {"me": {"hp": 1.0}},
            policy_fn=lambda s: {"move": 1},
            actuate_fn=lambda a: None,
            recorder=rec,
        )
        out = runner.run_loop(5)
        self.assertEqual(out["frames"], 5)
        self.assertEqual(len(rec.logs), 5)
        self.assertEqual(out["state"], "result")

    def test_compute_sleep(self):
        self.assertAlmostEqual(run_match.compute_sleep(0.05, 10), 0.05)
        self.assertEqual(run_match.compute_sleep(0.2, 10), 0.0)


class TestBenchLatency(unittest.TestCase):
    def test_bench(self):
        class Cap:
            def grab(self):
                return 0

        class Act:
            def tap(self, p):
                pass

        res = bench_latency.bench_latency(Cap(), Act(), n=3, loop_fn=lambda: None)
        self.assertEqual(res["capture"]["n"], 3)
        self.assertEqual(res["tap"]["n"], 3)
        self.assertEqual(res["loop"]["n"], 3)


if __name__ == "__main__":
    unittest.main()
