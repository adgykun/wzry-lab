"""像素 -> state 识别（对应交接文档 6.1 / 6.2）。

基于 numpy 的轻量实现（不依赖 opencv）：
- 颜色阈值掩码抠出血条 / 技能特效；
- 由血条框中心 - 屏幕中心 得到敌方 dx/dy/dist（王者视角跟随自己，无需世界坐标）；
- 技能特效 ROI 亮度突变 -> casting。

真实颜色阈值需按当前版本在真机实测（见 configs/roi.yaml 与 docs/findings.md），
这里的 ``DEFAULT_THRESHOLDS`` 是占位默认值，可用合成图验证整条流水线正确。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

DEFAULT_THRESHOLDS: Dict[str, Any] = {
    "hp_lower": [120, 0, 0],
    "hp_upper": [255, 90, 90],
    "casting_brightness": 200.0,
}


def color_mask(region: Any, lower: Sequence[int], upper: Sequence[int]) -> np.ndarray:
    """RGB 阈值掩码，返回布尔二维数组。"""
    arr = np.asarray(region)
    lo = np.asarray(lower)
    hi = np.asarray(upper)
    return np.all((arr >= lo) & (arr <= hi), axis=-1)


def bar_ratio(region: Any, lower: Sequence[int], upper: Sequence[int]) -> float:
    """血条区域 -> hp 比例 = 掩码最右非零列 / 总宽，∈[0,1]。"""
    mask = color_mask(region, lower, upper)
    if mask.ndim != 2 or mask.size == 0:
        return 0.0
    width = mask.shape[1]
    cols = np.where(mask.any(axis=0))[0]
    if cols.size == 0:
        return 0.0
    return float((cols[-1] + 1) / width)


def find_centroid(region: Any, lower: Sequence[int], upper: Sequence[int]) -> Optional[Tuple[float, float]]:
    """掩码质心 (cx, cy)（区域内坐标），无命中返回 None。"""
    mask = color_mask(region, lower, upper)
    ys, xs = np.where(mask)
    if xs.size == 0:
        return None
    return float(xs.mean()), float(ys.mean())


def region_brightness(region: Any) -> float:
    return float(np.asarray(region, dtype=float).mean())


def roi_bounds(roi: Sequence[float], width: int, height: int) -> Tuple[int, int, int, int]:
    """百分比 roi=[x,y,w,h] -> 像素边界 (x0,y0,x1,y1)。"""
    x, y, w, h = roi
    return (
        int(x * width),
        int(y * height),
        int((x + w) * width),
        int((y + h) * height),
    )


def extract_roi(frame: Any, roi: Sequence[float]) -> np.ndarray:
    arr = np.asarray(frame)
    height, width = arr.shape[:2]
    x0, y0, x1, y1 = roi_bounds(roi, width, height)
    return arr[y0:y1, x0:x1]


def detect(
    frame: Any,
    roi_cfg: Dict[str, Sequence[float]],
    keypoints_cfg: Optional[Dict[str, Any]] = None,
    thresholds: Optional[Dict[str, Any]] = None,
    screen_center: Optional[Tuple[float, float]] = None,
) -> Dict[str, Any]:
    """把一帧 RGB ndarray 识别成 state dict。"""
    arr = np.asarray(frame)
    height, width = arr.shape[:2]
    th = dict(DEFAULT_THRESHOLDS)
    if thresholds:
        th.update(thresholds)
    hp_lo, hp_hi = th["hp_lower"], th["hp_upper"]

    me_hp = bar_ratio(extract_roi(arr, roi_cfg["me_hp"]), hp_lo, hp_hi)

    enemy_region = extract_roi(arr, roi_cfg["enemy_hp"])
    centroid = find_centroid(enemy_region, hp_lo, hp_hi)
    cx, cy = (width / 2.0, height / 2.0) if screen_center is None else screen_center

    if centroid is None:
        enemy: Dict[str, Any] = {
            "hp": None,
            "visible": False,
            "dx": 0.0,
            "dy": 0.0,
            "dist": 0.0,
            "casting": False,
        }
    else:
        ex0, ey0, _, _ = roi_bounds(roi_cfg["enemy_hp"], width, height)
        gx, gy = ex0 + centroid[0], ey0 + centroid[1]
        dx, dy = gx - cx, gy - cy
        enemy = {
            "hp": round(bar_ratio(enemy_region, hp_lo, hp_hi), 4),
            "visible": True,
            "dx": round(dx, 2),
            "dy": round(dy, 2),
            "dist": round(float((dx * dx + dy * dy) ** 0.5), 2),
            "casting": False,
        }

    casting = False
    if "skill_bar" in roi_cfg:
        casting = region_brightness(extract_roi(arr, roi_cfg["skill_bar"])) > th["casting_brightness"]
        enemy["casting"] = casting

    return {
        "me": {"hp": round(me_hp, 4)},
        "enemy": enemy,
        "lane": {},
        "phase": "laning" if enemy["visible"] else "searching",
    }
