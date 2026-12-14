"""事件检测（对应交接文档 6.4）：death / skill_miss / tower_hit / bad_trade / miss_cs。

这些事件是「错题本」的触发器，命中后由 analysis.mine 保存片段。本模块为纯逻辑，
可离线用合成 frame 序列验证；miss_cs 依赖小兵识别，留待 M2 感知补齐。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence


def _hp(rec: Dict[str, Any], side: str) -> Optional[float]:
    """取某一方血量；side='me' 或 'enemy'/'foe'。兼容嵌套(me/enemy)与扁平(me_hp/foe_hp)。"""
    if side == "me":
        nested = rec.get("me")
        flat = rec.get("me_hp")
    else:
        nested = rec.get("enemy", rec.get("foe"))
        flat = rec.get("foe_hp")
    if isinstance(nested, dict) and "hp" in nested:
        return float(nested["hp"])
    return None if flat is None else float(flat)


def _tower_dist(rec: Dict[str, Any]) -> Optional[float]:
    lane = rec.get("lane", {})
    if isinstance(lane, dict) and "tower_dist" in lane:
        return float(lane["tower_dist"])
    val = rec.get("tower_dist")
    return None if val is None else float(val)


def detect_death(prev: Dict[str, Any], cur: Dict[str, Any]) -> bool:
    p, c = _hp(prev, "me"), _hp(cur, "me")
    return p is not None and c is not None and p > 0.0 and c <= 0.0


def detect_tower_hit(prev: Dict[str, Any], cur: Dict[str, Any], tower_safe: float = 700.0) -> bool:
    p, c = _hp(prev, "me"), _hp(cur, "me")
    dist = _tower_dist(cur)
    return (
        p is not None and c is not None and dist is not None and dist < tower_safe and (p - c) > 0.05
    )


def detect_events(prev: Dict[str, Any], cur: Dict[str, Any], tower_safe: float = 700.0) -> List[str]:
    """单帧可判定的事件（death / tower_hit）。"""
    events: List[str] = []
    if detect_death(prev, cur):
        events.append("death")
    if detect_tower_hit(prev, cur, tower_safe):
        events.append("tower_hit")
    return events


def window_trade_net(records: Sequence[Dict[str, Any]], start_idx: int, window: float = 2.0) -> float:
    """从 start_idx 起 ``window`` 秒内的换血净值（敌方掉血 - 我方掉血）。"""
    if start_idx >= len(records):
        return 0.0
    base = records[start_idx]
    base_t = base.get("t", start_idx)
    base_me = _hp(base, "me")
    base_foe = _hp(base, "foe")
    last: Optional[Dict[str, Any]] = None
    for rec in records[start_idx:]:
        if rec.get("t", start_idx) - base_t > window:
            break
        last = rec
    if last is None or base_me is None or base_foe is None:
        return 0.0
    end_me = _hp(last, "me")
    end_foe = _hp(last, "foe")
    foe_drop = max(0.0, base_foe - end_foe) if end_foe is not None else 0.0
    me_drop = max(0.0, base_me - end_me) if end_me is not None else 0.0
    return foe_drop - me_drop


def detect_bad_trade(
    records: Sequence[Dict[str, Any]], window: float = 2.0, threshold: float = -0.15
) -> List[int]:
    """返回满足「2s 窗口换血净值 < threshold」的起始帧索引。"""
    return [i for i in range(len(records)) if window_trade_net(records, i, window) < threshold]


def detect_skill_miss(
    records: Sequence[Dict[str, Any]], window: float = 0.8
) -> List[int]:
    """返回「释放技能后 window 秒内敌方 hp 无下降」的施法帧索引。"""
    misses: List[int] = []
    for i, rec in enumerate(records):
        action = rec.get("action")
        if not isinstance(action, dict) or action.get("skill") in (None, "", False):
            continue
        base_hp = _hp(rec, "foe")
        if base_hp is None:
            continue
        base_t = rec.get("t", i)
        hit = False
        for nxt in records[i + 1:]:
            if nxt.get("t", base_t) - base_t > window:
                break
            foe = _hp(nxt, "foe")
            if foe is not None and foe < base_hp - 1e-6:
                hit = True
                break
        if not hit:
            misses.append(i)
    return misses


def detect_miss_cs(records: Sequence[Dict[str, Any]]) -> List[int]:
    """补刀遗漏：存在可补刀小兵(last_hit)、我方未攻击，且下一帧该小兵死亡。

    依赖 lane 中的小兵信息（``last_hit``: bool，``minions_alive``: int），
    由 M2 感知填充；此处只做判定逻辑，可用合成记录验证。
    """
    misses: List[int] = []
    for i, rec in enumerate(records):
        lane = rec.get("lane")
        if not isinstance(lane, dict) or not lane.get("last_hit"):
            continue
        action = rec.get("action") or {}
        if action.get("attack"):
            continue
        if i + 1 >= len(records):
            continue
        cur_alive = lane.get("minions_alive")
        nxt_lane = records[i + 1].get("lane")
        nxt_alive = nxt_lane.get("minions_alive") if isinstance(nxt_lane, dict) else None
        if cur_alive is not None and nxt_alive is not None and nxt_alive < cur_alive:
            misses.append(i)
    return misses
