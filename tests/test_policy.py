"""판단 규칙 회귀 테스트 — 규칙이 조용히 바뀌지 않게 고정합니다."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from archive_keeper import policy
from archive_keeper.settings import KST
from archive_keeper.tools import ArchiveIndex, load_events

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def events():
    return load_events(ROOT / "data" / "events")


def test_subject_normalization():
    assert policy.normalize_subject("[재] 기록관리 교육 교재 인쇄 수정 견적 송부") == "기록관리 교육 교재 인쇄 수정 견적 송부"
    assert policy.normalize_subject("Re: [긴급] 교육자료 사용 협조 요청") == "교육자료 사용 협조 요청"


def test_resend_has_same_fingerprint(events):
    a = policy.event_digest(events["evt-1209-001"])
    b = policy.event_digest(events["evt-1209-002"])
    assert policy.fingerprint(a) == policy.fingerprint(b)


def test_different_amount_changes_fingerprint(events):
    a = policy.event_digest(events["evt-1209-001"])
    changed = dict(events["evt-1209-001"], amounts_krw=[1400000, 890000], body="수정 견적 1,400,000원")
    c = policy.event_digest(changed)
    assert policy.fingerprint(a) != policy.fingerprint(c)
    diff = policy.diff_digest(a, c)
    assert any(d["field"] == "amounts" for d in diff)


def test_materiality_duplicate(events):
    ev = events["evt-1209-002"]
    digest = policy.event_digest(events["evt-1209-001"])
    thread = {"last_fingerprint": policy.fingerprint(digest), "last_digest": digest, "last_event_id": "evt-1209-001"}
    result = policy.materiality(ev, thread, [])
    assert result["status"] == "duplicate"


def test_materiality_new_and_changed(events):
    ev = events["evt-1209-003"]
    assert policy.materiality(ev, None, [])["status"] == "new"
    prev = dict(policy.event_digest(ev), location="대전 본원 2동 대회의실")
    thread = {"last_fingerprint": "old", "last_digest": prev}
    result = policy.materiality(ev, thread, [])
    assert result["status"] == "changed"
    assert result["changed_fields"][0]["field"] == "location"


def test_budget_over_and_under():
    over = policy.budget_check(1_240_000, 890_000, 1_000_000)
    assert over["needs_approval"] and over["delta_krw"] == 350_000
    assert over["headroom_krw"] == -240_000
    under = policy.budget_check(950_000, 890_000, 1_000_000)
    assert not under["needs_approval"]


def test_change_ratio_rule():
    assert policy.change_ratio_check(890_000, 1_240_000)["exceeds"] is True
    assert policy.change_ratio_check(890_000, 920_000)["exceeds"] is False


def test_deadline_and_lead_time():
    now = datetime(2026, 12, 9, 12, 0, tzinfo=KST)
    assert policy.deadline_check("2026-12-18", 7, now)["days_left"] == 9
    assert policy.deadline_check("2026-12-18", 7, now)["inside_lead"] is False
    assert policy.deadline_check("2026-12-15", 7, now)["inside_lead"] is True


def test_qualification_gate():
    have = ["공공기관 재직자", "개인", "성인", "기록물관리 전문요원"]
    assert policy.qualification_check(["대학생", "대학원생"], have)["eligible"] is False
    assert policy.qualification_check(["공공기관 재직자", "기록물관리 전문요원"], have)["eligible"] is True
    assert policy.qualification_check([], have)["eligible"] is True


def test_archive_search_finds_contract():
    index = ArchiveIndex(ROOT / "data" / "records")
    hits = index.search("교재 인쇄 계약", top_k=3)
    assert hits and any(h["record_id"] == "R-1001" for h in hits)


def test_run_outputs_exist():
    """하루 재생 산출물이 저장소에 있으면 trace 5건 이상이어야 합니다."""
    day = ROOT / "outputs" / "day-2026-12-09"
    if not day.exists():
        pytest.skip("하루 재생을 먼저 실행하세요: python -m archive_keeper.cli day")
    traces = sorted(day.glob("*/trace.json"))
    assert len(traces) >= 5
    actions = set()
    for f in traces:
        data = json.loads(f.read_text(encoding="utf-8"))
        assert data["runs"]
        assert data["summary"]["errors"] == []
        actions.add(data["meta"]["action"])
    assert {"handled", "silent", "rejected"} <= actions
