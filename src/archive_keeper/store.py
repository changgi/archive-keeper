"""상태 저장소 — 처리 이력(ledger)과 승인 기록.

같은 알림이 두 번 와도 두 번 일하지 않으려면 '이미 무엇을 했는지'가 남아야
합니다. ledger는 이벤트별 내용 지문, 스레드별 마지막 상태, 결정·승인·발송
기록을 한 파일에 남기고, 매 변경마다 원자적으로 저장합니다.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


class Ledger:
    def __init__(self, path: Path):
        self.path = Path(path)
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.data = {"threads": {}, "events": {}, "decisions": [], "approvals": [], "outbox": [], "artifacts": []}
        for key in ("threads", "events", "decisions", "approvals", "outbox", "artifacts"):
            self.data.setdefault(key, [] if key not in ("threads", "events") else {})

    # --- 저장 -------------------------------------------------------------
    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    # --- 조회 -------------------------------------------------------------
    def thread(self, key: str) -> dict[str, Any] | None:
        return self.data["threads"].get(key)

    def all_fingerprints(self) -> list[str]:
        return [e.get("fingerprint") for e in self.data["events"].values() if e.get("fingerprint")]

    def event(self, event_id: str) -> dict[str, Any] | None:
        return self.data["events"].get(event_id)

    def outbox(self) -> list[dict[str, Any]]:
        return self.data["outbox"]

    # --- 기록 -------------------------------------------------------------
    def record_event(self, event: dict[str, Any], *, fingerprint: str, digest: dict[str, Any], status: str, at: str) -> None:
        self.data["events"][event["event_id"]] = {
            "event_id": event["event_id"],
            "thread": event.get("thread_id") or event.get("subject"),
            "fingerprint": fingerprint,
            "digest": digest,
            "status": status,
            "processed_at": at,
        }
        key = event.get("thread_id") or f"subj:{event.get('subject', '')}"
        t = self.data["threads"].setdefault(key, {})
        t.update(
            {
                "last_event_id": event["event_id"],
                "last_fingerprint": fingerprint,
                "last_digest": digest,
                "last_event_at": event.get("received_at"),
                "status": status,
            }
        )
        if status in ("handled", "sent"):
            t["resolved_at"] = at
        self.save()

    def touch_thread(self, key: str, **kwargs: Any) -> None:
        t = self.data["threads"].setdefault(key, {})
        t.update(kwargs)
        self.save()

    def add_decision(self, row: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        data = dict(row or {})
        data.update(kwargs)
        self.data["decisions"].append(data)
        self.save()
        return data

    def add_approval(self, row: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        data = dict(row or {})
        data.update(kwargs)
        self.data["approvals"].append(data)
        self.save()
        return data

    def add_outbox(self, row: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        data = dict(row or {})
        data.update(kwargs)
        self.data["outbox"].append(data)
        self.save()
        return data

    def add_artifact(self, row: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
        data = dict(row or {})
        data.update(kwargs)
        self.data["artifacts"].append(data)
        self.save()
        return data
