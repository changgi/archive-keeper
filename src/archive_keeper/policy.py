"""판단 규칙 — 중복·중요 변화·한도·마감·자격.

이 모듈은 LLM과 무관한 결정적(deterministic) 규칙입니다. 판단 정확성(25점)을
모델의 즉흥성에 맡기지 않기 위해, "같은 내용인가 / 무엇이 바뀌었나 / 한도를
넘는가 / 자격이 맞는가"는 규칙으로 계산하고, 에이전트는 그 결과와 근거 문서를
읽고 문장을 만듭니다. 규칙은 tests/test_policy.py로 고정되어 있습니다.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from typing import Any, Iterable

from .settings import KST

_AMOUNT_RE = re.compile(r"([0-9][0-9,]{2,})\s*원")
_DATE_RE = re.compile(r"(20\d{2})-(\d{2})-(\d{2})")
_KO_DATE_RE = re.compile(r"(\d{1,2})월\s*(\d{1,2})일")

_STRIP_PREFIX = re.compile(r"^\s*(\[\s*(재|회신|전달|긴급)\s*\]\s*|(re|fw|fwd)\s*:\s*)+", re.I)


def normalize_subject(subject: str) -> str:
    s = _STRIP_PREFIX.sub("", subject or "")
    s = re.sub(r"\(.*?\)|\[.*?\]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def thread_key(event: dict[str, Any]) -> str:
    return event.get("thread_id") or f"subj:{normalize_subject(event.get('subject', ''))}"


def extract_amounts(event: dict[str, Any]) -> list[int]:
    found = {int(a.replace(",", "")) for a in _AMOUNT_RE.findall(event.get("body", ""))}
    found.update(int(a) for a in event.get("amounts_krw", []) if a)
    return sorted(found)


def extract_dates(event: dict[str, Any]) -> list[str]:
    dates = set(event.get("dates", []) or [])
    text = f"{event.get('subject', '')} {event.get('body', '')}"
    for y, m, d in _DATE_RE.findall(text):
        dates.add(f"{y}-{m}-{d}")
    if event.get("deadline"):
        dates.add(str(event["deadline"]))
    return sorted(dates)


def event_digest(event: dict[str, Any]) -> dict[str, Any]:
    """내용 비교에 쓰는 요약. message_id·수신시각처럼 재전송마다 달라지는 값은 뺍니다."""
    items = event.get("items") or []
    return {
        "kind": event.get("kind", ""),
        "subject": normalize_subject(event.get("subject", "")),
        "amounts": extract_amounts(event),
        "dates": extract_dates(event),
        "location": (event.get("location") or "").strip(),
        "deadline": event.get("deadline"),
        "eligibility": sorted(event.get("eligibility") or []),
        "items": [
            {
                "title": normalize_subject(i.get("title", "")),
                "deadline": i.get("deadline"),
                "eligibility": sorted(i.get("eligibility") or []),
            }
            for i in items
        ],
    }


def fingerprint(digest: dict[str, Any]) -> str:
    payload = json.dumps(digest, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def diff_digest(prev: dict[str, Any] | None, cur: dict[str, Any]) -> list[dict[str, Any]]:
    """이전 상태와 비교해 '중요한' 변화만 뽑습니다."""
    if not prev:
        return []
    changes: list[dict[str, Any]] = []
    for field in ("amounts", "dates", "location", "deadline", "eligibility"):
        before, after = prev.get(field), cur.get(field)
        if before != after:
            changes.append({"field": field, "before": before, "after": after})
    return changes


def materiality(
    event: dict[str, Any],
    thread: dict[str, Any] | None,
    seen_fingerprints: Iterable[str] = (),
) -> dict[str, Any]:
    """same / changed / resolved / new 중 하나와 근거를 돌려줍니다."""
    digest = event_digest(event)
    fp = fingerprint(digest)
    if thread and thread.get("last_fingerprint") == fp:
        return {
            "status": "duplicate",
            "fingerprint": fp,
            "changed_fields": [],
            "reason": "같은 스레드에서 동일한 내용이 이미 처리되었습니다.",
            "last_event_id": thread.get("last_event_id"),
        }
    if fp in set(seen_fingerprints):
        return {
            "status": "duplicate",
            "fingerprint": fp,
            "changed_fields": [],
            "reason": "다른 경로로 들어온 동일 내용이 이미 처리되었습니다.",
            "last_event_id": thread.get("last_event_id") if thread else None,
        }
    last_digest = thread.get("last_digest") if thread else None
    changes = diff_digest(last_digest, digest)
    if thread and thread.get("resolved_at"):
        if not last_digest:
            # 처리 완료 표시만 있고 비교할 지문이 없으면 '같은 내용'이라고 단정할 수
            # 없습니다. 여기서 resolved를 돌려주면 금액·날짜·장소가 바뀐 후속 메일이
            # 조용히 묻히므로(이슈 #1), 새 건으로 보고 확인하게 합니다.
            return {
                "status": "new",
                "fingerprint": fp,
                "changed_fields": [],
                "reason": "처리 완료로 표시된 스레드지만 남아 있는 내용 지문이 없어 비교할 수 없습니다. 새 건으로 보고 확인합니다.",
                "last_event_id": thread.get("last_event_id"),
            }
        if not changes:
            return {
                "status": "resolved",
                "fingerprint": fp,
                "changed_fields": [],
                "reason": f"{thread['resolved_at']}에 처리 완료된 건과 내용이 같습니다.",
                "last_event_id": thread.get("last_event_id"),
            }
    if changes:
        return {
            "status": "changed",
            "fingerprint": fp,
            "changed_fields": changes,
            "reason": "같은 건에 중요한 변화가 있습니다.",
            "last_event_id": thread.get("last_event_id"),
        }
    return {"status": "new", "fingerprint": fp, "changed_fields": [], "reason": "처음 보는 건입니다.", "last_event_id": None}


def budget_check(amount_krw: int, baseline_krw: int, limit_krw: int) -> dict[str, Any]:
    delta = int(amount_krw) - int(baseline_krw)
    ratio = (delta / baseline_krw) if baseline_krw else None
    over_limit = int(amount_krw) > int(limit_krw)
    return {
        "amount_krw": int(amount_krw),
        "baseline_krw": int(baseline_krw),
        "delta_krw": delta,
        "delta_ratio": round(ratio, 3) if ratio is not None else None,
        "limit_krw": int(limit_krw),
        "over_limit": over_limit,
        "headroom_krw": int(limit_krw) - int(amount_krw),
        "needs_approval": over_limit,
    }


def change_ratio_check(baseline_krw: int, amount_krw: int, max_ratio: float = 0.10) -> dict[str, Any]:
    """계약금액 변경 10% 초과 여부(내부 규정 R-1004)."""
    ratio = (int(amount_krw) - int(baseline_krw)) / int(baseline_krw)
    return {"ratio": round(ratio, 3), "max_ratio": max_ratio, "exceeds": ratio > max_ratio}


def days_left(deadline: str, now: datetime | None = None) -> int:
    target = date.fromisoformat(deadline[:10])
    base = (now or datetime.now(KST)).astimezone(KST).date()
    return (target - base).days


def deadline_check(deadline: str, lead_days: int, now: datetime | None = None) -> dict[str, Any]:
    left = days_left(deadline, now)
    return {"deadline": deadline, "days_left": left, "lead_days": lead_days, "inside_lead": left <= lead_days}


def qualification_check(required: Iterable[str], have: Iterable[str]) -> dict[str, Any]:
    req = [r for r in required if r]
    have_list = list(have)
    matched = [r for r in req if r in have_list]
    return {
        "required": req,
        "have": have_list,
        "matched": matched,
        "eligible": (not req) or bool(matched),
        "reason": "자격 요건 충족" if (not req or matched) else f"요건({'/'.join(req)})에 해당하지 않음",
    }


def interest_score(topics: Iterable[str], interests: Iterable[str]) -> int:
    text = " ".join(topics)
    return sum(1 for i in interests if i and i in text)
