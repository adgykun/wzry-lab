"""截图采集（对应交接文档 5/6）。

后端优先级：
1. 注入的 ``device``（测试 / 自定义）：任何提供 ``snapshot()`` 方法的对象。
2. airtest（真机）：``airtest.core.api.connect_device`` 连接 MuMu。

沙箱无真机、无 airtest 时，``connect()`` 会给出明确错误；但采集/压测的计时与聚合
逻辑可完全离线用注入 device 验证。
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


def percentile(values: List[float], p: float) -> float:
    """线性插值分位数，p∈[0,1]。"""
    if not values:
        return 0.0
    xs = sorted(values)
    if len(xs) == 1:
        return float(xs[0])
    k = (len(xs) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    frac = k - lo
    return float(xs[lo] * (1.0 - frac) + xs[hi] * frac)


@dataclass
class Frame:
    """一帧截图及其时间戳。image 为 numpy 数组（真机下 snapshot 返回）。"""

    image: Any
    timestamp: float


class ScreenCapture:
    """封装 airtest / 注入 device 的截图。"""

    def __init__(self, device_cfg: Optional[Dict[str, Any]] = None, device: Optional[Any] = None) -> None:
        self.cfg = device_cfg or {}
        self._device = device

    def connect(self) -> "ScreenCapture":
        if self._device is not None:
            return self
        try:
            from airtest.core.api import connect_device
        except ImportError as exc:  # pragma: no cover - 真机依赖
            raise RuntimeError(
                "未安装 airtest：pip install airtest；离线测试请注入 device"
            ) from exc
        uri = f"android://127.0.0.1:{self.cfg.get('adb_port', 16384)}"
        self._device = connect_device(uri)
        return self

    def _ensure(self) -> None:
        if self._device is None:
            raise RuntimeError("请先 connect() 或注入 device")

    def grab(self) -> Frame:
        self._ensure()
        return Frame(image=self._device.snapshot(), timestamp=time.time())


def measure_latency(capture: ScreenCapture, n: int = 100) -> Dict[str, float]:
    """压测截图延迟，返回 p50/p95/mean（毫秒）。"""
    samples: List[float] = []
    for _ in range(max(1, n)):
        t0 = time.perf_counter()
        capture.grab()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return {
        "p50": round(percentile(samples, 0.5), 3),
        "p95": round(percentile(samples, 0.95), 3),
        "mean": round(sum(samples) / len(samples), 3),
        "n": len(samples),
    }
