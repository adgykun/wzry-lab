"""联赛晋级（机制D，防退化，对应交接文档 9.4）。

纯逻辑：用对局分数列表（FROZEN 冻结配置 / HELD_OUT 留出配置）判断候选是否晋级，
与真实对局解耦，可离线用合成分数验证。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def promote(candidate: Dict[str, List[float]], champion: Dict[str, List[float]]) -> bool:
    """候选晋级判定（交接文档 9.4）::

        c = mean(candidate.frozen); b = mean(champion.frozen); h = mean(candidate.heldout)
        return c > b and h > b * 0.9
    """
    c = mean(candidate.get("frozen", []))
    b = mean(champion.get("frozen", []))
    h = mean(candidate.get("heldout", []))
    return c > b and h > b * 0.9


class League:
    """管理当前 champion 与晋级历史，checkpoint 始终保留（只在内部记录）。"""

    def __init__(self, champion: Dict[str, List[float]]) -> None:
        self.champion = champion
        self.history: List[Dict[str, Any]] = []

    def try_promote(self, candidate: Dict[str, List[float]]) -> bool:
        passed = promote(candidate, self.champion)
        self.history.append(
            {
                "candidate_frozen": mean(candidate.get("frozen", [])),
                "champion_frozen": mean(self.champion.get("frozen", [])),
                "candidate_heldout": mean(candidate.get("heldout", [])),
                "passed": passed,
            }
        )
        if passed:
            self.champion = candidate
        return passed
