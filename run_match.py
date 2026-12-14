"""主循环与状态机骨架（对应交接文档第 8 / 10 节）。

组件全部依赖注入（capture / detect / policy / actuate / recorder），因此主循环可
在沙箱用假组件离线跑通；真机时注入真实实现即可。所有等待用「轮询识别 + 超时」，
``sleep_to_next_tick`` 负责把每帧对齐到 10Hz，禁止 sleep 硬等。
"""
from __future__ import annotations

import time
from enum import Enum
from typing import Any, Callable, Dict, Optional


class MatchState(str, Enum):
    LOBBY = "lobby"
    SELECT = "select"
    LOADING = "loading"
    IN_MATCH = "in_match"
    RESULT = "result"
    BACK_LOBBY = "back_lobby"


def compute_sleep(elapsed: float, hz: float) -> float:
    """给定已耗时与目标频率，返回本帧应补睡秒数（>=0）。"""
    if hz <= 0:
        return 0.0
    period = 1.0 / hz
    return max(0.0, period - elapsed)


def sleep_to_next_tick(
    t0: float,
    hz: float,
    clock: Callable[[], float] = time.perf_counter,
    sleeper: Callable[[float], None] = time.sleep,
) -> float:
    """把当前帧对齐到目标频率，返回实际补睡秒数（clock/sleeper 可注入测试）。"""
    dt = compute_sleep(clock() - t0, hz)
    if dt > 0:
        sleeper(dt)
    return dt


class MatchRunner:
    """用注入组件跑主循环：grab -> detect -> policy -> actuate -> record。"""

    def __init__(
        self,
        capture: Any,
        detect_fn: Callable[[Any], Dict[str, Any]],
        policy_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
        actuate_fn: Callable[[Dict[str, Any]], None],
        recorder: Optional[Any] = None,
        hz: float = 10.0,
        use_tick: bool = False,
    ) -> None:
        self.capture = capture
        self.detect = detect_fn
        self.policy = policy_fn
        self.actuate = actuate_fn
        self.recorder = recorder
        self.hz = hz
        self.use_tick = use_tick
        self.frames = 0
        self.state = MatchState.LOBBY

    def run_loop(self, max_frames: int = 100) -> Dict[str, Any]:
        """跑主循环，最多 max_frames 帧（真实环境用轮询+超时终止）。"""
        self.state = MatchState.IN_MATCH
        for _ in range(max(0, max_frames)):
            t0 = time.perf_counter()
            frame = self.capture.grab()
            s = self.detect(frame)
            a = self.policy(s)
            self.actuate(a)
            self.frames += 1
            if self.recorder is not None:
                self.recorder.log({"frame": self.frames, "state": s, "action": a})
            if self.use_tick:
                sleep_to_next_tick(t0, self.hz)
        self.state = MatchState.RESULT
        return {"frames": self.frames, "state": self.state.value}


def run(config: Optional[Dict[str, Any]] = None, runner: Optional["MatchRunner"] = None) -> Dict[str, Any]:
    """运行入口：需注入真实或假组件；无 runner 则提示真机。"""
    if runner is None:
        raise NotImplementedError("需真机：构造 capture/detect/policy/actuate 后传入 runner（M3 填充）")
    return runner.run_loop()


def main() -> None:
    raise NotImplementedError("需真机：加载 configs/*.yaml 并注入真实组件后调用 run()")


if __name__ == "__main__":
    main()
