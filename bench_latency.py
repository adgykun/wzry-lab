"""M1 通路压测（对应交接文档 10 的 M1 交付物）：截图/点击/整循环延迟 p50/p95。

验收目标：截图 ≤50ms、单次点击 ≤30ms、整循环 ≤150ms。组件可注入，便于离线验证
计时框架；真机时注入 connect() 后的 ScreenCapture / Actuator。
"""
from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional, Sequence

from perception.capture import percentile


def _stats(samples: List[float]) -> Dict[str, float]:
    return {
        "p50": round(percentile(samples, 0.5), 3),
        "p95": round(percentile(samples, 0.95), 3),
        "mean": round(sum(samples) / len(samples), 3),
        "n": len(samples),
    }


def bench_latency(
    capture: Any,
    actuator: Any,
    n: int = 100,
    tap_point: Sequence[int] = (540, 960),
    loop_fn: Optional[Callable[[], None]] = None,
) -> Dict[str, Dict[str, float]]:
    """测 n 次截图 / 点击（及可选整循环）的耗时分布（毫秒）。"""
    n = max(1, n)
    cap: List[float] = []
    for _ in range(n):
        t0 = time.perf_counter()
        capture.grab()
        cap.append((time.perf_counter() - t0) * 1000.0)

    tap: List[float] = []
    for _ in range(n):
        t0 = time.perf_counter()
        actuator.tap(tap_point)
        tap.append((time.perf_counter() - t0) * 1000.0)

    result: Dict[str, Dict[str, float]] = {"capture": _stats(cap), "tap": _stats(tap)}

    if loop_fn is not None:
        loop: List[float] = []
        for _ in range(n):
            t0 = time.perf_counter()
            loop_fn()
            loop.append((time.perf_counter() - t0) * 1000.0)
        result["loop"] = _stats(loop)

    return result


def main() -> None:
    from perception.capture import ScreenCapture
    from control.actuator import Actuator

    cap = ScreenCapture().connect()
    act = Actuator().connect()
    print(bench_latency(cap, act))


if __name__ == "__main__":
    main()
