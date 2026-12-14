"""规则策略 / 行为树（对应交接文档 6.3 / 9）。读取 policy.yaml 参数生成动作。

这是一个可离线运行的基础版：输入 state dict 与 policy dict，输出 action dict。
真实效果需在真机 M3/M5 调参，此处仅提供确定的决策骨架。
"""
from __future__ import annotations

from typing import Any, Dict

import yaml


def load_policy(path: str) -> Dict[str, Any]:
    """加载 policy.yaml（每项为 {value,min,max}）。"""
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _val(policy: Dict[str, Any], key: str, default: float) -> float:
    item = policy.get(key, {})
    if isinstance(item, dict):
        return float(item.get("value", default))
    return float(item) if item is not None else default


def _noop() -> Dict[str, Any]:
    return {"move": 0, "angle": 0, "skill": None, "skill_angle": 0, "attack": False, "recall": False}


def decide(state: Dict[str, Any], policy: Dict[str, Any]) -> Dict[str, Any]:
    """根据 state 与 policy 决策一个 action。"""
    me = state.get("me", {})
    enemy = state.get("enemy", {})
    me_hp = float(me.get("hp", 1.0))
    foe_hp = enemy.get("hp")
    dist = enemy.get("dist")
    visible = bool(enemy.get("visible", False))

    if me_hp <= _val(policy, "recall_hp", 0.25):
        act = _noop()
        act["recall"] = True
        return act

    if not visible or foe_hp is None or dist is None:
        act = _noop()
        act["move"] = 1
        act["angle"] = 90.0
        return act

    if me_hp <= _val(policy, "retreat_hp", 0.25):
        act = _noop()
        act["move"] = 1
        act["angle"] = 180.0
        return act

    if float(foe_hp) < _val(policy, "engage_hp", 0.60) and float(dist) <= _val(policy, "skill_dist", 500.0):
        act = _noop()
        act["move"] = 1
        act["angle"] = 0.0
        act["skill"] = "skill_1"
        act["attack"] = True
        return act

    act = _noop()
    act["move"] = 1
    act["angle"] = 0.0
    return act
