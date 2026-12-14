"""Cross-Entropy Method (CEM) 通用参数优化器。

对齐交接文档 9.2「机制B：参数自动搜索」。本模块与真实对局解耦：只需传入一个
``objective(params: dict) -> float`` 打分函数即可运行，因而可在沙箱用合成目标
函数验证收敛性。

用法::

    space = {
        "x": {"min": -5.0, "max": 5.0},
        "y": {"min": -5.0, "max": 5.0},
    }
    opt = CEMOptimizer(space, population=20, elite_frac=0.25, iterations=40, seed=0)
    best, hist = opt.run(lambda p: -((p["x"] - 1.5) ** 2 + (p["y"] + 2.0) ** 2))
"""
from __future__ import annotations

from typing import Callable, Dict, List, Tuple

import numpy as np


class CEMOptimizer:
    """连续空间上的 CEM 优化器（最大化目标）。

    Parameters
    ----------
    space : dict
        参数名 -> {"min": float, "max": float, 可选 "init": float}。
    population : int
        每代采样个数。
    elite_frac : float
        精英比例 (0, 1]。
    iterations : int
        默认迭代代数。
    init_std_frac : float
        初始标准差占取值区间的比例。
    std_floor : float
        方差下限，防止过早收敛。
    seed : int | None
        随机种子，便于复现。
    """

    def __init__(
        self,
        space: Dict[str, Dict[str, float]],
        population: int = 12,
        elite_frac: float = 0.25,
        iterations: int = 8,
        init_std_frac: float = 0.15,
        std_floor: float = 0.02,
        seed: int | None = None,
    ) -> None:
        if not space:
            raise ValueError("space 不能为空")
        if not 0.0 < elite_frac <= 1.0:
            raise ValueError("elite_frac 必须在 (0, 1] 之间")
        self.names: List[str] = list(space.keys())
        self.low = np.array([float(space[n]["min"]) for n in self.names])
        self.high = np.array([float(space[n]["max"]) for n in self.names])
        self.mean = np.array(
            [float(space[n].get("init", (space[n]["min"] + space[n]["max"]) / 2.0)) for n in self.names]
        )
        span = self.high - self.low
        self.std = init_std_frac * span
        self.population = int(population)
        self.elite_frac = float(elite_frac)
        self.iterations = int(iterations)
        self.std_floor = float(std_floor)
        self._rng = np.random.default_rng(seed)

    # ------------------------------------------------------------ 内部
    def _clip(self, matrix: np.ndarray) -> np.ndarray:
        return np.clip(matrix, self.low, self.high)

    def _to_params(self, vec: np.ndarray) -> Dict[str, float]:
        return {name: float(v) for name, v in zip(self.names, vec)}

    # ------------------------------------------------------------ 主流程
    def run(
        self,
        objective: Callable[[Dict[str, float]], float],
        iterations: int | None = None,
        verbose: bool = False,
    ) -> Tuple[Dict[str, float], List[Dict[str, float]]]:
        """执行优化，返回 (最优参数, 每代历史)。"""
        n_iter = self.iterations if iterations is None else int(iterations)
        elite_n = max(1, int(round(self.population * self.elite_frac)))
        history: List[Dict[str, float]] = []
        best_params: Dict[str, float] = self._to_params(self._clip(self.mean))
        best_score = float("-inf")

        for gen in range(n_iter):
            samples = self._clip(
                self.mean + self.std * self._rng.standard_normal((self.population, len(self.names)))
            )
            scores = np.array([float(objective(self._to_params(s))) for s in samples])

            order = np.argsort(scores)[::-1]
            elite = samples[order[:elite_n]]

            self.mean = elite.mean(axis=0)
            self.std = elite.std(axis=0) + self.std_floor

            gen_best_i = int(order[0])
            if scores[gen_best_i] > best_score:
                best_score = float(scores[gen_best_i])
                best_params = self._to_params(samples[gen_best_i])

            history.append(
                {
                    "generation": gen,
                    "best_score": best_score,
                    "gen_best": float(scores[gen_best_i]),
                    "elite_mean_score": float(scores[order[:elite_n]].mean()),
                    "std_mean": float(self.std.mean()),
                }
            )
            if verbose:
                print(f"[CEM] gen {gen:02d} best={best_score:.6f} gen_best={scores[gen_best_i]:.6f}")

        return best_params, history
