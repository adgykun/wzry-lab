"""动作原语：move / skill / attack / recall（对应交接文档 6.3）。

角度约定：0° 指向屏幕右侧，逆时针为正；屏幕坐标 y 轴向下，故竖直分量取负。
"""
from __future__ import annotations

import math
from typing import Any, Dict, Sequence, Tuple

from perception.calibrate import percent_to_pixel


def angle_to_offset(angle_deg: float, radius: float) -> Tuple[float, float]:
    """角度 + 半径 -> 摇杆偏移向量 (dx, dy)。"""
    rad = math.radians(angle_deg)
    return radius * math.cos(rad), -radius * math.sin(rad)


def move(
    actuator: Any,
    angle_deg: float,
    keypoints: Dict[str, Sequence[float]],
    resolution: Sequence[int],
    radius_frac: float = 0.15,
) -> None:
    """按角度推摇杆：以摇杆中心为起点，向目标方向 swipe。"""
    center = percent_to_pixel(keypoints["joystick_center"], resolution)
    radius = radius_frac * min(resolution[0], resolution[1])
    dx, dy = angle_to_offset(angle_deg, radius)
    end = (round(center[0] + dx), round(center[1] + dy))
    actuator.swipe(center, end)


def skill(actuator: Any, name: str, keypoints: Dict[str, Sequence[float]], resolution: Sequence[int]) -> None:
    """点击技能按钮。"""
    actuator.tap(percent_to_pixel(keypoints[name], resolution))


def attack(actuator: Any, keypoints: Dict[str, Sequence[float]], resolution: Sequence[int]) -> None:
    """点击普攻按钮。"""
    actuator.tap(percent_to_pixel(keypoints["attack"], resolution))


def recall(actuator: Any, keypoints: Dict[str, Sequence[float]], resolution: Sequence[int]) -> None:
    """点击回城按钮。"""
    actuator.tap(percent_to_pixel(keypoints["recall"], resolution))
