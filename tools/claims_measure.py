#!/usr/bin/env python3
"""docs/claims.json 을 저장소에서 다시 세어 만든다.

    PYTHONPATH=src python3 tools/claims_measure.py

도구 수·이벤트·레코드·테스트는 이 저장소 파일과 실행 결과에서 센다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = dt.date.today().isoformat()
REPO = "https://github.com/changgi/archive-keeper/blob/main"


def count_tools() -> int:
    text = (ROOT / "src" / "archive_keeper" / "tools.py").read_text(encoding="utf-8")
    return len(re.findall(r"^\s*@tool\b", text, re.M))


def count_events() -> int:
    p = ROOT / "data" / "events" / "2026-12-09.jsonl"
    return sum(1 for line in p.read_text(encoding="utf-8").splitlines() if line.strip())


def count_records() -> int:
    return len(list((ROOT / "data" / "records").glob("*.json")))


def run_tests() -> tuple[int, int]:
    try:
        out = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests"],
            cwd=ROOT, capture_output=True, text=True, timeout=300,
            env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return (0, 0)
    m = re.search(r"(\d+) passed", out)
    f = re.search(r"(\d+) failed", out)
    return (int(m.group(1)) if m else 0, int(f.group(1)) if f else 0)


def count_policy_rules() -> int:
    text = (ROOT / "src" / "archive_keeper" / "policy.py").read_text(encoding="utf-8")
    return len(re.findall(r"^def [a-z_]+\(", text, re.M))


def build() -> dict:
    passed, failed = run_tests()
    tools = count_tools()
    events = count_events()
    records = count_records()
    return {
        "product": "archive-keeper (기록지기)",
        "version": "v1.0.0",
        "audience": "공공기관 기록물 담당 주무관, 결재·계약·일정을 처리하는 실무자",
        "transmission": {
            "mode": "remote",
            "evidence": f"{REPO}/README.md",
            "note": "모델 호출은 방문자·운영자가 넣은 API 키로 나가고, 승인 없는 외부 발송은 없다(outbox 파일). "
                    "재현 모드(--mode replay)는 모델 없이 같은 판단 궤적을 다시 돈다.",
        },
        "zero_byte_claim": False,
        "approval_gate": "send_email·confirm_calendar 는 HumanInTheLoop 승인 필수(approve/reject) · 거절은 대안 산출물로 전환",
        "fallback": "모델 미설정 → 재현 모드(시나리오) → 키 없이 산출물 생성 · 원문 미확인 값은 [확인 필요]로 남김",
        "claims": [
            {
                "id": "C01",
                "group": "도구",
                "claim": f"Deep Agents 도구 {tools}개로 원문 조회·계산·산출물·기록을 한 실행에 처리",
                "level": "L2",
                "origin": "code",
                "effect": "write",
                "evidence": f"{REPO}/src/archive_keeper/tools.py",
                "measured": {"value": tools, "unit": "개", "method": "tools.py 의 @tool 데코레이터 수", "date": TODAY},
                "approval_gate": "외부로 나가는 두 도구만 승인 관문을 지난다",
                "tcm": ["T4", "T6"],
            },
            {
                "id": "C02",
                "group": "판단",
                "claim": f"하루치 이벤트 {events}건을 중복·중요도·자격 규칙으로 갈라 처리(침묵 포함)",
                "level": "L2",
                "origin": "measured",
                "effect": "read",
                "evidence": f"{REPO}/data/events/2026-12-09.jsonl",
                "measured": {"value": events, "unit": "건", "method": "data/events/2026-12-09.jsonl 줄 수", "date": TODAY},
                "tcm": ["T1", "T3"],
            },
            {
                "id": "C03",
                "group": "근거",
                "claim": f"예제 기록물 {records}건을 근거로 원문 조회·금액 계산",
                "level": "L2",
                "origin": "measured",
                "effect": "read",
                "evidence": f"{REPO}/data/records",
                "measured": {"value": records, "unit": "건", "method": "data/records/*.json 개수", "date": TODAY},
                "tcm": ["T1"],
            },
            {
                "id": "C04",
                "group": "검증",
                "claim": f"회귀 테스트 {passed}건 통과 · 실패 {failed}건 (중복·중요도·승인·거절 포함)",
                "level": "L2",
                "origin": "measured",
                "effect": "read",
                "evidence": f"{REPO}/tests/test_policy.py",
                "measured": {"value": passed, "unit": "건", "method": "PYTHONPATH=src pytest -q tests 결과", "date": TODAY},
                "tcm": ["T3"],
            },
            {
                "id": "C05",
                "group": "통제",
                "claim": "외부 발송·일정 확정은 승인 전 실행되지 않고, 거절하면 대안 산출물로 바뀐다",
                "level": "L2",
                "origin": "code",
                "effect": "send",
                "evidence": f"{REPO}/src/archive_keeper/agent.py",
                "approval_gate": "HumanInTheLoop interrupt — approve 만 실행",
                "fallback": "reject → 결재 요청서·초안 보관·후속 할 일",
                "tcm": ["T5", "T6"],
            },
            {
                "id": "C06",
                "group": "AI 추정",
                "claim": "확인하지 못한 값은 지어내지 않고 [확인 필요: …] 로 남긴다",
                "level": "L1",
                "origin": "ai",
                "effect": "write",
                "evidence": "",
                "approval_gate": "산출물 검토는 승인자가 한다",
                "fallback": "근거 없음 → 빈칸 표기(추정 금지)",
                "tcm": ["T2"],
            },
        ],
        "unmeasured": [
            {"id": "U01", "claim": "실제 기관 데이터에서의 시간 절감(25~40분 → 30초)", "reason": "합성 시나리오 기준 추정 — 실측하지 않았다"},
            {"id": "U02", "claim": "실제 메일·캘린더 시스템 연동 성공률", "reason": "샌드박스 어댑터만 있다 — 연동 전"},
            {"id": "U03", "claim": "자유 추론 모드(--mode live)의 판단 정확도", "reason": "표본 실행이 아직 없다"},
        ],
        "generated": {"by": "tools/claims_measure.py", "at": TODAY, "policy_functions": count_policy_rules()},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--out", default="docs/claims.json")
    a = ap.parse_args()
    doc = build()
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if a.print:
        sys.stdout.write(text)
        return 0
    p = ROOT / a.out
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    print(f"{a.out} — claim {len(doc['claims'])} · 측정불가 {len(doc['unmeasured'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
