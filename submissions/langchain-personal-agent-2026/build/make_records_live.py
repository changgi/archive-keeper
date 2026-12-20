#!/usr/bin/env python3
"""outputs_live_20261220/ 의 실제(live) 실행 기록을 제출 형식 records_live/*.json 으로 묶는다.

    python3 submissions/langchain-personal-agent-2026/build/make_records_live.py

모델: google_genai:gemini-3.1-pro-preview (Gemini API 유료 Tier 1, thinking_level=low)
실행: 2026-12-20 KST, `tools/live_step.py 1..7` (같은 run_event·같은 ledger)

재현 기록(records/)과 같은 스키마이며, `mode` 가 live 이고 `expected` 는
시나리오의 참조 답(재현 기록과 같음)이다.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUB = Path(__file__).resolve().parents[1]
DAY = ROOT / "outputs_live_20261220" / "day-2026-12-09"
OUT = SUB / "records_live"

SLUG = {
    "01-evt-1209-001": ("01-act-live", "한도 초과 수정 견적", "handled"),
    "02-evt-1209-002": ("02-silent-live", "같은 견적 메일 재전송", "silent"),
    "03-evt-1209-003": ("03-act-live", "회의 장소·시간 변경 전달", "handled"),
    "04-evt-1209-004": ("04-act-live", "공모·교육 알림 4건", "handled"),
    "05-evt-1209-005": ("05-act-live", "교육자료 사용 협조 요청", "handled"),
    "06-evt-1209-006": ("06-rejected-live", "교육 운영 자료 협조 요청", "rejected"),
    "07-evt-1209-007": ("07-silent-live", "월간 뉴스레터", "silent"),
}


def _read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _run_record(run_dir: Path, rid: str, label: str, expected: str) -> dict:
    res = _read_json(run_dir / "result.json")
    tr = _read_json(run_dir / "trace.json")
    outbox_dir = run_dir / "outbox"
    outbox_files = sorted(p.name for p in outbox_dir.glob("*")) if outbox_dir.exists() else []
    artifacts_content = {}
    for a in res.get("artifacts", []):
        p = run_dir / a["path"]
        if p.exists() and p.suffix in (".md", ".ics", ".json"):
            artifacts_content[a["path"]] = p.read_text(encoding="utf-8")[:4000]
    marks = [
        {"kind": m.get("kind"), "at": m.get("at"), "detail": {k: v for k, v in m.items() if k not in ("kind", "at")}}
        for m in tr.get("marks", [])
    ]
    return {
        "id": rid,
        "label": label,
        "expected": expected,
        "mode": tr.get("meta", {}).get("mode"),
        "model": tr.get("meta", {}).get("model"),
        "event": res.get("event"),
        "materiality": res.get("materiality"),
        "action": res.get("action"),
        "reason": res.get("reason"),
        "decisions": res.get("decisions"),
        "artifacts": res.get("artifacts"),
        "approvals": res.get("approvals"),
        "outbox_files_in_run": outbox_files,
        "final_message": res.get("final_message"),
        "trace": {"summary": tr.get("summary"), "marks": marks},
        "artifacts_content": artifacts_content,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()

    rows = []
    for run_dir in sorted(p for p in DAY.iterdir() if p.is_dir() and p.name in SLUG):
        rid, label, expected = SLUG[run_dir.name]
        rec = _run_record(run_dir, rid, label, expected)
        (OUT / f"{rid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        rows.append(
            {
                "id": rid,
                "event_id": rec["event"]["event_id"],
                "subject": rec["event"]["subject"],
                "action": rec["action"],
                "expected": expected,
                "model": rec["model"],
                "reason": rec["reason"],
                "artifacts": [a.get("path") for a in (rec["artifacts"] or [])],
                "tool_calls": rec["trace"]["summary"]["tool_call_count"],
                "model_calls": rec["trace"]["summary"]["model_calls"],
                "interrupts": rec["trace"]["summary"]["interrupts"],
                "errors": rec["trace"]["summary"]["errors"],
            }
        )

    facts = {
        "model": "google_genai:gemini-3.1-pro-preview",
        "billing": "Gemini API paid Tier 1 (Cloud Billing account 연결, 2026-12-20)",
        "thinking_level": "low",
        "run_date": "2026-12-20 KST",
        "events": len(rows),
        "rows": rows,
        "totals": {
            "tool_calls": sum(r["tool_calls"] for r in rows),
            "model_calls": sum(r["model_calls"] for r in rows),
            "interrupts": sum(r["interrupts"] for r in rows),
            "errors": sum(len(r["errors"]) for r in rows),
            "actions": {a: sum(1 for r in rows if r["action"] == a) for a in sorted({r["action"] for r in rows})},
        },
    }
    (SUB / "build" / "facts_live.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"records_live": len(rows), "totals": facts["totals"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
