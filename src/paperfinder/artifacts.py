from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def save_run(artifact_dir: Path, payload: dict[str, Any]) -> str:
    run_id = f"run_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    target = artifact_dir / "runs"
    target.mkdir(parents=True, exist_ok=True)
    payload = json.loads(json.dumps(payload))
    if isinstance(payload.get("response"), dict):
        payload["response"]["run_id"] = run_id
        payload["response"]["replay_url"] = f"/v1/replay/{run_id}"
    serialized = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
    envelope = {"run_id": run_id, "saved_at": datetime.now(UTC).isoformat(), "sha256": hashlib.sha256(serialized.encode()).hexdigest(), "payload": payload}
    (target / f"{run_id}.json").write_text(json.dumps(envelope, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return run_id


def load_run(artifact_dir: Path, run_id: str) -> dict[str, Any] | None:
    path = artifact_dir / "runs" / f"{run_id}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))

