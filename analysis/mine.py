"""错题本片段截取（对应交接文档 6.4 / 6.5）：npz 存取与统计。

只保存事件片段与 roi 裁剪帧（禁止全屏），npz 压缩存储。可离线用合成帧验证。
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np


def _as_stack(clip: Any) -> np.ndarray:
    """把帧序列统一成 [T, H, W, C] 的 ndarray。"""
    if isinstance(clip, np.ndarray):
        return clip if clip.ndim >= 3 else clip[np.newaxis, ...]
    return np.stack([np.asarray(f) for f in clip], axis=0)


def save_bad_case(
    event: str,
    match_id: str,
    t: float,
    clip: Any,
    out_dir: str = "data/bad_cases",
    meta: Any = None,
) -> str:
    """保存事件片段到 ``out_dir/{event}/{match_id}_{t}.npz``，返回路径。"""
    stack = _as_stack(clip)
    event_dir = os.path.join(out_dir, event)
    os.makedirs(event_dir, exist_ok=True)
    path = os.path.join(event_dir, f"{match_id}_{int(round(t))}.npz")
    info: Dict[str, Any] = {"event": event, "match_id": match_id, "t": t}
    if meta:
        info.update(meta)
    np.savez_compressed(path, frames=stack, meta=json.dumps(info, ensure_ascii=False))
    return path


def load_bad_case(path: str) -> Tuple[np.ndarray, Dict[str, Any]]:
    """读取错题片段，返回 (frames, meta)。"""
    data = np.load(path, allow_pickle=False)
    meta = json.loads(data["meta"].item())
    return data["frames"], meta


def list_bad_cases(out_dir: str = "data/bad_cases") -> Dict[str, int]:
    """统计各事件类别的错题数量。"""
    counts: Dict[str, int] = {}
    if not os.path.isdir(out_dir):
        return counts
    for event in sorted(os.listdir(out_dir)):
        sub = os.path.join(out_dir, event)
        if os.path.isdir(sub):
            n = len([f for f in os.listdir(sub) if f.endswith(".npz")])
            if n:
                counts[event] = n
    return counts
