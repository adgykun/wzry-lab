"""离线演示：无需真机，用合成数据跑通核心模块。

运行：python examples/offline_demo.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from analysis import bot_model, metrics
from optimize.cem import CEMOptimizer


def main() -> None:
    recs = [
        {"t": 0.0, "me": {"hp": 1.0}, "enemy": {"hp": 0.8, "visible": True},
         "lane": {"tower_dist": 900}, "action": {"skill": None}},
        {"t": 0.2, "me": {"hp": 1.0}, "enemy": {"hp": 0.6, "visible": True},
         "lane": {"tower_dist": 880}, "action": {"skill": "s1"}},
        {"t": 0.5, "me": {"hp": 1.0}, "enemy": {"hp": 0.4, "visible": True},
         "lane": {"tower_dist": 850}, "action": {"skill": None}},
    ]
    print("metrics:", metrics.compute(recs))

    opt = CEMOptimizer(
        {"x": {"min": -5, "max": 5}, "y": {"min": -5, "max": 5}},
        population=20, iterations=30, seed=0,
    )
    best, _ = opt.run(lambda p: -((p["x"] - 1.5) ** 2 + (p["y"] + 2.0) ** 2))
    print("cem best:", {k: round(v, 3) for k, v in best.items()})

    X, y = bot_model.make_synthetic_dataset(1000, seed=0)
    X_tr, X_te, y_tr, y_te = bot_model.split_dataset(X, y, seed=0)
    m = bot_model.BotActionModel(seed=0).train(X_tr, y_tr)
    print("bot acc:", round(m.evaluate(X_te, y_te)["accuracy"], 3))


if __name__ == "__main__":
    main()
