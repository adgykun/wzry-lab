"""坐标校准工具（对应交接文档 5/7）：百分比坐标 <-> 像素，并支持保存 keypoints。"""
from __future__ import annotations

from typing import Callable, Dict, List, Sequence, Tuple

import yaml


def percent_to_pixel(point: Sequence[float], resolution: Sequence[int]) -> Tuple[int, int]:
    x, y = float(point[0]), float(point[1])
    w, h = int(resolution[0]), int(resolution[1])
    return round(x * w), round(y * h)


def pixel_to_percent(px: Sequence[int], resolution: Sequence[int]) -> Tuple[float, float]:
    x, y = int(px[0]), int(px[1])
    w, h = int(resolution[0]), int(resolution[1])
    if w <= 0 or h <= 0:
        raise ValueError("resolution 必须为正")
    return round(x / w, 4), round(y / h, 4)


def interactive_calibrate(
    names: Sequence[str],
    resolution: Sequence[int],
    reader: Callable[[str], str] = input,
) -> Dict[str, List[float]]:
    """按名字逐个读取像素坐标，返回百分比坐标表（reader 可注入以便测试）。"""
    result: Dict[str, List[float]] = {}
    for name in names:
        while True:
            raw = reader(f"{name} 像素坐标 x,y: ")
            try:
                x_str, y_str = raw.replace("，", ",").split(",")
                px = (int(x_str), int(y_str))
                break
            except ValueError:
                print("格式错误，应为 'x,y'（如 350,780）")
        pct = pixel_to_percent(px, resolution)
        result[name] = [pct[0], pct[1]]
    return result


def save_keypoints(path: str, keypoints: Dict[str, List[float]]) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        yaml.safe_dump(keypoints, fh, allow_unicode=True, sort_keys=False)


def load_keypoints(path: str) -> Dict[str, List[float]]:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def main() -> None:
    names = ["joystick_center", "skill_1", "skill_2", "skill_3", "attack", "recall"]
    kp = interactive_calibrate(names, (1920, 1080))
    save_keypoints("configs/keypoints.yaml", kp)
    print("已写入 configs/keypoints.yaml")


if __name__ == "__main__":
    main()
