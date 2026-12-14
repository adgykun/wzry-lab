"""对局指标计算：命中率 / 换血净值 / 死亡数 / 推塔进度 / 综合评分。

数据来源为 logger 记录的 jsonl（每行一个 frame 记录）。本模块 **纯标准库实现**，
不依赖真机与重依赖，便于在任意环境（含沙箱）用合成数据验证。

frame 记录约定（对齐交接文档 6.1 的 state，字段可嵌套或扁平）::

    {
        "t": 12.3,
        "me":    {"hp": 0.80},
        "enemy": {"hp": 0.55, "visible": True},
        "lane":  {"tower_dist": 850.0},
        "action": {"skill": "skill_1"}        # 为 None 表示本帧未放技能
    }

扁平写法也兼容：``me_hp`` / ``foe_hp`` / ``tower_dist`` / ``visible``。

综合评分（交接文档 9.2）::

    score = trade_net + 2*hit_rate - 3*deaths + 0.5*tower_progress

其中各量纲：``trade_net`` 为 hp 比例累加净值（可正可负），``hit_rate`` ∈ [0,1]，
``deaths`` 为次数，``tower_progress`` ∈ [0,1]。
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Sequence

_EPS = 1e-6


# ---------------------------------------------------------------- 字段读取
def _dig(rec: Dict[str, Any], *path: str, default: Any = None) -> Any:
    """按嵌套路径取值；任一层缺失返回 default。"""
    cur: Any = rec
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _me_hp(rec: Dict[str, Any]) -> Optional[float]:
    val = _dig(rec, "me", "hp")
    if val is None:
        val = rec.get("me_hp")
    return None if val is None else float(val)


def _foe_hp(rec: Dict[str, Any]) -> Optional[float]:
    val = _dig(rec, "enemy", "hp")
    if val is None:
        val = rec.get("foe_hp")
    return None if val is None else float(val)


def _foe_visible(rec: Dict[str, Any]) -> bool:
    val = _dig(rec, "enemy", "visible")
    if val is None:
        val = rec.get("visible", True)
    return bool(val)


def _tower_dist(rec: Dict[str, Any]) -> Optional[float]:
    val = _dig(rec, "lane", "tower_dist")
    if val is None:
        val = rec.get("tower_dist")
    return None if val is None else float(val)


def _skill_cast(rec: Dict[str, Any]) -> bool:
    """本帧是否释放了技能（action.skill 非空）。"""
    action = rec.get("action")
    if isinstance(action, dict):
        return action.get("skill") not in (None, "", False)
    return False


# ---------------------------------------------------------------- 指标计算
def compute_deaths(records: Sequence[Dict[str, Any]]) -> int:
    """我方 hp 由 >0 变为 <=0 的次数。"""
    deaths = 0
    prev: Optional[float] = None
    for rec in records:
        hp = _me_hp(rec)
        if hp is None:
            continue
        if prev is not None and prev > 0.0 and hp <= 0.0:
            deaths += 1
        prev = hp
    return deaths


def compute_hit_rate(records: Sequence[Dict[str, Any]], window: float = 0.8) -> float:
    """技能命中率：放技能后 ``window`` 秒内敌方 hp 下降即视为命中。"""
    casts = 0
    hits = 0
    for i, rec in enumerate(records):
        if not _skill_cast(rec):
            continue
        casts += 1
        base_hp = _foe_hp(rec)
        base_t = rec.get("t", i)
        if base_hp is None:
            continue
        hit = False
        for nxt in records[i + 1:]:
            t = nxt.get("t", base_t)
            if t - base_t > window:
                break
            foe = _foe_hp(nxt)
            if foe is not None and foe < base_hp - _EPS:
                hit = True
                break
        if hit:
            hits += 1
    return hits / casts if casts else 0.0


def compute_trade_net(records: Sequence[Dict[str, Any]]) -> float:
    """换血净值：累计(敌方掉血) - 累计(我方掉血)，单位为 hp 比例。

    仅统计敌方可见的相邻帧对，避免丢失视野时误判掉血。
    """
    trade = 0.0
    prev = None
    for rec in records:
        cur = {
            "me": _me_hp(rec),
            "foe": _foe_hp(rec),
            "vis": _foe_visible(rec),
        }
        if prev is not None:
            if prev["foe"] is not None and cur["foe"] is not None and cur["vis"] and prev["vis"]:
                foe_drop = max(0.0, prev["foe"] - cur["foe"])
                trade += foe_drop
            if prev["me"] is not None and cur["me"] is not None:
                me_drop = max(0.0, prev["me"] - cur["me"])
                trade -= me_drop
        prev = cur
    return round(trade, 6)


def compute_tower_progress(records: Sequence[Dict[str, Any]]) -> float:
    """推塔进度：以「初始塔距到最小塔距」的推进比例估计，∈[0,1]。"""
    dists: List[float] = []
    for rec in records:
        d = _tower_dist(rec)
        if d is not None:
            dists.append(d)
    if not dists:
        return 0.0
    initial = dists[0]
    if initial <= 0:
        return 0.0
    progressed = max(0.0, initial - min(dists))
    return round(min(1.0, progressed / initial), 6)


def score(metrics: Dict[str, float]) -> float:
    """综合评分（交接文档 9.2）。"""
    return round(
        metrics.get("trade_net", 0.0)
        + 2.0 * metrics.get("hit_rate", 0.0)
        - 3.0 * metrics.get("deaths", 0.0)
        + 0.5 * metrics.get("tower_progress", 0.0),
        6,
    )


def compute(records: Sequence[Dict[str, Any]], hit_window: float = 0.8) -> Dict[str, float]:
    """对单局 frame 记录计算全部指标 + 综合评分。"""
    m = {
        "deaths": compute_deaths(records),
        "hit_rate": round(compute_hit_rate(records, hit_window), 6),
        "trade_net": compute_trade_net(records),
        "tower_progress": compute_tower_progress(records),
    }
    m["score"] = score(m)
    return m


# ---------------------------------------------------------------- 数据入口
def load_jsonl(path: str) -> List[Dict[str, Any]]:
    """读取 jsonl 文件为记录列表。"""
    records: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def aggregate(matches: Sequence[Dict[str, float]]) -> Dict[str, float]:
    """对多局指标取平均（deaths 也取平均，便于横向比较）。"""
    if not matches:
        return {}
    keys = matches[0].keys()
    return {k: round(sum(m.get(k, 0.0) for m in matches) / len(matches), 6) for k in keys}
