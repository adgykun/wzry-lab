"""对手行为建模（机制A：对手建模 / 白盒化 bot）。

bot 是固定策略 → 可拟合。本模块用 GradientBoosting 从「可观测特征」预测 bot 的
下一个动作，输出 held-out 准确率与混淆矩阵，帮助定位「哪个行为最可预测」即
exploit 点（交接文档 9.1）。

特征列（``FEATURE_COLUMNS``）与标签集合（``LABELS``）见常量。本模块与真机解耦，
内置 ``make_synthetic_dataset`` 生成可学习、含少量噪声的合成数据，便于离线验证。
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split

FEATURE_COLUMNS: List[str] = [
    "dist",
    "my_hp",
    "foe_hp",
    "my_casting",
    "my_minions",
    "tower_dist",
]
LABELS: List[str] = ["advance", "retreat", "strafe", "skill", "attack", "idle"]


class BotActionModel:
    """对 bot 下一个动作的多分类模型。"""

    def __init__(self, seed: int = 0, **clf_kwargs: Any) -> None:
        params = {"n_estimators": 120, "max_depth": 3, "random_state": seed}
        params.update(clf_kwargs)
        self.clf = GradientBoostingClassifier(**params)
        self.classes_: List[str] = []

    def train(self, X: np.ndarray, y: Sequence[str]) -> "BotActionModel":
        self.clf.fit(np.asarray(X, dtype=float), np.asarray(y))
        self.classes_ = list(self.clf.classes_)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.clf.predict(np.asarray(X, dtype=float))

    def evaluate(self, X: np.ndarray, y: Sequence[str]) -> Dict[str, Any]:
        """返回准确率 + 混淆矩阵 + 标签顺序。"""
        y_true = np.asarray(y)
        y_pred = self.predict(X)
        cm = confusion_matrix(y_true, y_pred, labels=self.classes_)
        return {
            "accuracy": float(accuracy_score(y_true, y_pred)),
            "confusion_matrix": cm.tolist(),
            "labels": list(self.classes_),
        }


def make_synthetic_dataset(
    n: int = 2000, noise: float = 0.05, seed: int = 0
) -> Tuple[np.ndarray, np.ndarray]:
    """生成可学习的合成数据集（特征 -> bot 动作），用于离线验证。

    规则设计成明显可分（少量标签噪声），以保证 GradientBoosting 能达到高准确率。
    """
    rng = np.random.default_rng(seed)
    my_hp = rng.uniform(0.0, 1.0, n)
    foe_hp = rng.uniform(0.0, 1.0, n)
    dist = rng.uniform(100.0, 800.0, n)
    my_casting = rng.integers(0, 2, n).astype(float)
    my_minions = rng.integers(0, 6, n).astype(float)
    tower_dist = rng.uniform(500.0, 1200.0, n)

    labels = np.empty(n, dtype=object)
    for i in range(n):
        if my_casting[i] == 1:
            labels[i] = "skill"
        elif foe_hp[i] < 0.30:
            labels[i] = "retreat"
        elif dist[i] > 550.0:
            labels[i] = "advance"
        elif dist[i] < 250.0 and my_hp[i] > 0.5:
            labels[i] = "attack"
        elif my_hp[i] < 0.25:
            labels[i] = "strafe"
        else:
            labels[i] = "idle"

    # 注入少量标签噪声，避免过于理想
    flip = rng.random(n) < noise
    random_labels = rng.choice(LABELS, size=int(flip.sum()))
    labels[flip] = random_labels

    X = np.column_stack([dist, my_hp, foe_hp, my_casting, my_minions, tower_dist])
    return X, labels


def split_dataset(
    X: np.ndarray, y: np.ndarray, test_size: float = 0.3, seed: int = 0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """按标签分层切分训练/测试集。"""
    return train_test_split(X, y, test_size=test_size, random_state=seed, stratify=y)


def infer_label_from_frames(
    records: Sequence[Dict[str, Any]], horizon: float = 0.3, dist_eps: float = 20.0
) -> np.ndarray:
    """从 frame 序列反推 bot 动作标签（交接文档 9.1 的标签反推规则，简化版）。

    - dist 在 ``horizon`` 内减小超过 ``dist_eps`` -> advance
    - dist 增大超过 ``dist_eps`` -> retreat
    - 出现 casting 特效 -> skill
    - 其余 -> idle

    末尾无法前瞻的帧记为 idle。真实标签反推需结合血量/朝向，此处仅作占位实现。
    """
    labels: List[str] = []
    for i, rec in enumerate(records):
        enemy = rec.get("enemy", {}) if isinstance(rec, dict) else {}
        base_dist = enemy.get("dist")
        base_t = rec.get("t", i)
        if enemy.get("casting"):
            labels.append("skill")
            continue
        if base_dist is None:
            labels.append("idle")
            continue
        label = "idle"
        for nxt in records[i + 1:]:
            t = nxt.get("t", base_t)
            if t - base_t > horizon:
                break
            nd = (nxt.get("enemy") or {}).get("dist")
            if nd is None:
                continue
            if nd <= base_dist - dist_eps:
                label = "advance"
                break
            if nd >= base_dist + dist_eps:
                label = "retreat"
                break
        labels.append(label)
    return np.asarray(labels, dtype=object)
