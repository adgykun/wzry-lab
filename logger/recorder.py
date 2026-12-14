"""jsonl 结构化日志记录（对应交接文档 6 / 8）。每条记录一行，含 cfg_id / match_id。"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional


class Recorder:
    """把每帧的 state/action/events 等写入 jsonl 文件。"""

    def __init__(self, path: str) -> None:
        self.path = path
        self._fh = open(path, "a", encoding="utf-8")

    def log(self, record: Dict[str, Any]) -> None:
        self._fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def close(self) -> None:
        if self._fh and not self._fh.closed:
            self._fh.close()

    def __enter__(self) -> "Recorder":
        return self

    def __exit__(self, exc_type: Optional[type], exc: Optional[BaseException], tb: Any) -> None:
        self.close()
