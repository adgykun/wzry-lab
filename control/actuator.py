"""底层触控执行（对应交接文档 5/8）。支持 airtest 真机或注入 device（测试）。

airtest 原生多点触控不保证稳定，``press_multi`` 默认以顺序 touch 近似，真机应替换为
minitouch 实现（交接文档 3 已验证项）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple


class Actuator:
    """封装触控；``calls`` 记录所有调用，便于测试与回放。"""

    def __init__(self, device_cfg: Optional[Dict[str, Any]] = None, device: Optional[Any] = None) -> None:
        self.cfg = device_cfg or {}
        self._device = device
        self.calls: List[Tuple[Any, ...]] = []

    def connect(self) -> "Actuator":
        if self._device is not None:
            return self
        try:
            from airtest.core.api import connect_device
        except ImportError as exc:  # pragma: no cover - 真机依赖
            raise RuntimeError("未安装 airtest：pip install airtest；离线测试请注入 device") from exc
        uri = f"android://127.0.0.1:{self.cfg.get('adb_port', 16384)}"
        self._device = connect_device(uri)
        return self

    def _ensure(self) -> None:
        if self._device is None:
            raise RuntimeError("请先 connect() 或注入 device")

    def tap(self, pixel: Sequence[int], duration_ms: int = 40) -> None:
        self._ensure()
        point = (int(pixel[0]), int(pixel[1]))
        self._device.touch(point)
        self.calls.append(("tap", point))

    def swipe(self, start: Sequence[int], end: Sequence[int], duration_ms: int = 200) -> None:
        self._ensure()
        s = (int(start[0]), int(start[1]))
        e = (int(end[0]), int(end[1]))
        self._device.swipe(s, e, duration=max(0.01, duration_ms / 1000.0))
        self.calls.append(("swipe", s, e))

    def press_multi(self, points: Sequence[Sequence[int]], duration_ms: int = 100) -> None:
        self._ensure()
        norm = [(int(p[0]), int(p[1])) for p in points]
        for p in norm:
            self._device.touch(p)
        self.calls.append(("press_multi", tuple(norm)))
