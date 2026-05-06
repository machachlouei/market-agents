import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class Tracer:
    """Writes a JSONL trace file with one entry per agent step."""

    def __init__(self, deal_id: str, traces_dir: str = "traces"):
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.path = Path(traces_dir) / deal_id / f"{ts}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.path.open("a", encoding="utf-8")

    def log(self, agent: str, step: str, **kwargs: Any) -> None:
        entry = {
            "agent": agent,
            "step": step,
            "ts": datetime.now(timezone.utc).isoformat(),
            **kwargs,
        }
        self._file.write(json.dumps(entry) + "\n")
        self._file.flush()

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> "Tracer":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
