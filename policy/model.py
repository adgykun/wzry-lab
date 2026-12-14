"""DAgger 小分类器（机制C，对应交接文档 9.3）：state 向量 -> 动作类别。

输入是约 20 维的结构化特征（不是原图），输出移动 8 类 + 上/撤 2 类的简化动作类别。
本模块用 sklearn MLP 实现，可离线用合成数据训练验证；正式训练需 DAgger 自采数据。
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence

import numpy as np
from sklearn.neural_network import MLPClassifier


def state_to_vector(state: Dict[str, Any]) -> List[float]:
    """把 state dict 抽成固定长度特征向量（缺失值填 0）。"""
    me = state.get("me", {})
    enemy = state.get("enemy", {})
    lane = state.get("lane", {})
    cd = list(me.get("cd", [0.0, 0.0, 0.0]))[:3]
    while len(cd) < 3:
        cd.append(0.0)
    vec = [
        float(me.get("hp", 0.0)),
        float(me.get("lv", 0.0)),
        float(cd[0]),
        float(cd[1]),
        float(cd[2]),
        float(me.get("gold", 0.0)),
        float(enemy.get("hp", 0.0)),
        1.0 if enemy.get("visible", False) else 0.0,
        float(enemy.get("dx", 0.0)),
        float(enemy.get("dy", 0.0)),
        float(enemy.get("dist", 0.0)),
        1.0 if enemy.get("casting", False) else 0.0,
        float(lane.get("my_minions", 0.0)),
        float(lane.get("foe_minions", 0.0)),
        float(lane.get("tower_dist", 0.0)),
    ]
    return vec


class PolicyModel:
    """state 向量 -> 动作类别的小 MLP。"""

    def __init__(self, seed: int = 0) -> None:
        self.clf = MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=500, random_state=seed)

    def train(self, X: np.ndarray, y: Sequence[Any]) -> "PolicyModel":
        self.clf.fit(np.asarray(X, dtype=float), np.asarray(y))
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.clf.predict(np.asarray(X, dtype=float))

    def score(self, X: np.ndarray, y: Sequence[Any]) -> float:
        return float(self.clf.score(np.asarray(X, dtype=float), np.asarray(y)))
