from __future__ import annotations
import os
import json
import time
import uuid
from typing import Any, Dict


def new_run_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8]


class RunStore:
    def __init__(self, base_dir: str = "runs"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def create(self, meta: Dict[str, Any] | None = None) -> Dict[str, Any]:
        run_id = new_run_id()
        run_dir = os.path.join(self.base_dir, run_id)
        os.makedirs(run_dir, exist_ok=True)
        if meta:
            with open(os.path.join(run_dir, "meta.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False, indent=2)
        return {"id": run_id, "dir": run_dir}

    def write_artifact(self, run: Dict[str, Any], name: str, content: str) -> str:
        art_dir = os.path.join(run["dir"], "artifacts")
        os.makedirs(art_dir, exist_ok=True)
        path = os.path.join(art_dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

