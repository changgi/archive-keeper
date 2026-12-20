#!/usr/bin/env python3
"""outputs/ 의 실제 실행 기록을 제출 형식(records/*.json)과 facts.json 으로 묶는다.

    python3 submissions/langchain-personal-agent-2026/build/make_records.py

숫자는 모두 저장소 파일(outputs/, data/, docs/claims.json, pytest 결과)에서 읽는다.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUB = Path(__file__).resolve().parents[1]
DAY = ROOT / "outputs" / "day-2026-12-09"
CMP = ROOT / "outputs" / "profile-compare"

SLUG = {
    "01-evt-1209-001": ("01-act", "한도 초과 수정 견적", "handled"),
    "02-evt-1209-002": ("02-silent", "같은 견적 메일 재전송", "silent"),
    "03-evt-1209-003": ("03-act", "회의 장소·시간 변경 전달", "handled"),
    "04-evt-1209-004": ("04-act", "공모·교육 알림 4건", "handled"),
    "05-evt-1209-005": ("05-act", "교육자료 사용 협조 요청", "handled"),
    "06-evt-1209-006": ("06-rejected", "교육 운영 자료 협조 요청", "rejected"),
    "07-evt-1209-007": ("07-silent", "월간 뉴스레터", "silent"),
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
        "trace": {
            "summary": tr.get("summary"),
            "marks": marks,
        },
        "artifacts_content": artifacts_content,
    }


def main() -> None:
    rec_dir = SUB / "records"
    rec_dir.mkdir(parents=True, exist_ok=True)
    for old in rec_dir.glob("*.json"):
        old.unlink()

    day_rows = []
    for run_dir in sorted(p for p in DAY.iterdir() if p.is_dir()):
        rid, label, expected = SLUG[run_dir.name]
        rec = _run_record(run_dir, rid, label, expected)
        (rec_dir / f"{rid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        day_rows.append(
            {
                "id": rid,
                "run": run_dir.name,
                "event_id": rec["event"]["event_id"],
                "subject": rec["event"]["subject"],
                "action": rec["action"],
                "reason": rec["reason"],
                "final_message": rec["final_message"],
                "evidence": (rec["decisions"][-1].get("evidence") if rec["decisions"] else ""),
                "artifacts": [a.get("path") for a in (rec["artifacts"] or [])],
                "outbox_files": rec["outbox_files_in_run"],
                "tool_calls": rec["trace"]["summary"]["tool_call_count"],
                "tool_sequence": rec["trace"]["summary"]["tool_calls"],
                "model_calls": rec["trace"]["summary"]["model_calls"],
                "interrupts": rec["trace"]["summary"]["interrupts"],
                "errors": rec["trace"]["summary"]["errors"],
            }
        )

    # 프로필 비교(B: 한도 300만) 기록
    b_dir = CMP / "B_한도300만" / "run"
    b = _run_record(b_dir, "b1-act", "한도 300만 프로필, 같은 수정 견적", "handled")
    b["profile"] = "data/profile_limit300.yaml"
    b["profile_note"] = "기본 프로필(data/profile.yaml, 한도 1,000,000원)은 records/01-act.json 과 같다."
    (rec_dir / "b1-act.json").write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")

    # 사실 모음 — 설명서·영상이 읽는 값
    claims = _read_json(ROOT / "docs" / "claims.json")
    retracted = _read_json(ROOT / "docs" / "retracted.json")
    compare = _read_json(CMP / "compare.json")
    test_out = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
        timeout=300,
    ).stdout
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", test_out)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", test_out)) else 0

    facts = {
        "test_passed": passed,
        "test_failed": failed,
        "tools_total": 16,
        "tools_read": 8,
        "tools_calc": 3,
        "tools_output_record": 3,
        "tools_external": 2,
        "records_total": len(list((ROOT / "data" / "records").glob("*.json"))),
        "events_total": len(day_rows),
        "monthsample": None,
        "day": day_rows,
        "compare": [
            {
                "profile": r["profile"],
                "approval_limit_krw": r["approval_limit_krw"],
                "action": r["action"],
                "reason": r["reason"],
                "artifacts": r["artifacts"],
            }
            for r in compare
        ],
        "claims": claims,
        "retracted": retracted,
        "totals": {
            "tool_calls": sum(r["tool_calls"] for r in day_rows),
            "model_calls": sum(r["model_calls"] for r in day_rows),
            "interrupts": sum(r["interrupts"] for r in day_rows),
            "errors": sum(len(r["errors"]) for r in day_rows),
            "handled": sum(1 for r in day_rows if r["action"] == "handled"),
            "silent": sum(1 for r in day_rows if r["action"] == "silent"),
            "rejected": sum(1 for r in day_rows if r["action"] == "rejected"),
        },
    }
    (SUB / "build" / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"records": len(list(rec_dir.glob('*.json'))), "tests": [passed, failed],
                      "totals": facts["totals"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
