"""에이전트가 쓰는 도구들.

도구는 두 종류입니다.
- **읽기 도구**: 이벤트 원문, 기록물 원문, 이전 상태, 프로필, 개인 메모.
  판단 전에 반드시 원문을 확인하게 하려고 따로 두었습니다.
- **쓰기·행동 도구**: 산출물 저장, 결정 기록, 결재 요청서 작성, 외부 발송·일정 확정.
  외부에 영향을 주는 마지막 두 개는 HumanInTheLoop 승인 없이는 실행되지 않습니다.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

from . import policy
from .profile import Profile, load_notes
from .settings import DATA_DIR, KST, RunPaths
from .store import Ledger


def _clean(text: str) -> str:
    """모델이나 시나리오가 문자열 안에 문자 그대로 넣은 \\n 을 실제 줄바꿈으로 정리합니다."""
    return text.replace("\\r\\n", "\n").replace("\\n", "\n")


# --------------------------------------------------------------------------
# 기록물 색인 (로컬 예제 데이터)
# --------------------------------------------------------------------------
class ArchiveIndex:
    """예제 기록물 색인.

    실제 운영에서는 `korea-archive-mcp`(43채널)나 기관 문서관리시스템 API를
    같은 인터페이스로 붙입니다. 아래 `search`는 그 어댑터의 로컬 구현입니다.
    """

    def __init__(self, records_dir: Path):
        self.records: dict[str, dict[str, Any]] = {}
        for f in sorted(Path(records_dir).glob("*.json")):
            rec = json.loads(f.read_text(encoding="utf-8"))
            self.records[rec["record_id"]] = rec

    def get(self, record_id: str) -> dict[str, Any] | None:
        return self.records.get(record_id)

    def search(self, query: str, top_k: int = 5, channels: str = "") -> list[dict[str, Any]]:
        terms = [t for t in re.split(r"[\s,]+", query) if len(t) >= 2]
        channel_filter = [c for c in re.split(r"[,/]", channels) if c.strip()]
        scored: list[tuple[float, dict[str, Any]]] = []
        for rec in self.records.values():
            if channel_filter and not any(c.strip() in rec.get("channel", "") for c in channel_filter):
                continue
            hay = " ".join(
                [rec.get("title", ""), rec.get("content", ""), " ".join(rec.get("tags", [])), rec.get("channel", "")]
            ).lower()
            score = 0.0
            for t in terms:
                tl = t.lower()
                if tl in rec.get("title", "").lower():
                    score += 3
                if tl in hay:
                    score += 1
            if score <= 0:
                continue
            scored.append((score + rec.get("weight", 0), rec))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "record_id": r["record_id"],
                "channel": r["channel"],
                "title": r["title"],
                "issued_at": r.get("issued_at"),
                "url": r.get("url"),
                "retrieved_at": r.get("retrieved_at"),
                "snippet": r.get("content", "")[:220],
            }
            for _, r in scored[: max(1, int(top_k))]
        ]


# --------------------------------------------------------------------------
# 도구 묶음
# --------------------------------------------------------------------------
class Toolbox:
    def __init__(
        self,
        *,
        run: RunPaths,
        ledger: Ledger,
        profile: Profile,
        index: ArchiveIndex,
        events: dict[str, dict[str, Any]],
        now: datetime,
        mode: str = "replay",
    ):
        self.run = run
        self.ledger = ledger
        self.profile = profile
        self.index = index
        self.events = events
        self.now = now
        self.mode = mode

    # --- 읽기 -------------------------------------------------------------
    def _event(self, event_id: str) -> dict[str, Any]:
        ev = self.events.get(event_id)
        if not ev:
            raise ValueError(f"이벤트를 찾을 수 없습니다: {event_id}")
        return ev

    def build(self) -> list:
        run, ledger, profile, index = self.run, self.ledger, self.profile, self.index
        events = self.events
        now = self.now

        @tool
        def read_event(event_id: str) -> str:
            """이벤트(메일·공지·알림)의 원문과 구조화된 필드를 읽습니다. 다른 판단보다 먼저 호출하세요."""
            ev = events.get(event_id)
            if not ev:
                return json.dumps({"ok": False, "error": f"이벤트 없음: {event_id}"}, ensure_ascii=False)
            return json.dumps({"ok": True, "event": ev}, ensure_ascii=False)

        @tool
        def list_inbox(status: str = "pending") -> str:
            """오늘 도착한 이벤트 목록을 돌려줍니다. 아직 처리하지 않은 건만 골라 볼 때 씁니다."""
            rows = []
            for ev in events.values():
                rec = ledger.event(ev["event_id"])
                if status and status != "all" and rec and rec.get("status") not in (status, "new", "changed"):
                    continue
                rows.append(
                    {
                        "event_id": ev["event_id"],
                        "received_at": ev.get("received_at"),
                        "source": ev.get("source"),
                        "subject": ev.get("subject"),
                        "status": (rec or {}).get("status", "pending"),
                    }
                )
            return json.dumps({"ok": True, "count": len(rows), "events": rows}, ensure_ascii=False)

        @tool
        def check_materiality(event_id: str) -> str:
            """이 건이 새 내용인지, 중복인지, 이미 처리됐는지, 무엇이 바뀌었는지 계산합니다."""
            ev = events.get(event_id)
            if not ev:
                return json.dumps({"ok": False, "error": f"이벤트 없음: {event_id}"}, ensure_ascii=False)
            key = policy.thread_key(ev)
            result = policy.materiality(ev, ledger.thread(key), ledger.all_fingerprints())
            result["thread_key"] = key
            return json.dumps({"ok": True, **result}, ensure_ascii=False)

        @tool
        def search_archive(query: str, top_k: int = 5, channels: str = "") -> str:
            """기록물·공지·계약·규정을 검색합니다. query는 띄어쓰기로 구분한 검색어, channels는 쉼표 구분 채널명입니다."""
            hits = index.search(query, top_k=top_k, channels=channels)
            return json.dumps(
                {
                    "ok": True,
                    "query": query,
                    "channels_searched": len({r.get("channel") for r in index.records.values()}),
                    "hits": hits,
                    "note": "각 항목의 retrieved_at은 조회 시각입니다. 인용할 때 record_id와 함께 남기세요.",
                },
                ensure_ascii=False,
            )

        @tool
        def get_record(record_id: str) -> str:
            """기록물 한 건의 전문을 읽습니다. 금액·날짜·자격 요건은 반드시 원문으로 확인하세요."""
            rec = index.get(record_id)
            if not rec:
                return json.dumps({"ok": False, "error": f"기록물 없음: {record_id}"}, ensure_ascii=False)
            return json.dumps({"ok": True, "record": rec}, ensure_ascii=False)

        @tool
        def get_profile() -> str:
            """사용자의 목표·선호·자격·금액 한도·마감 리드타임을 읽습니다. 행동을 정하기 전에 확인하세요."""
            return json.dumps({"ok": True, "profile": profile.as_public_dict()}, ensure_ascii=False)

        @tool
        def get_memory_notes() -> str:
            """사용자가 남긴 개인 메모와 지난 결정 이력을 읽습니다. '지난번엔 어떻게 했는지' 참고용입니다."""
            return json.dumps({"ok": True, "notes": load_notes(profile)}, ensure_ascii=False)

        @tool
        def read_calendar() -> str:
            """현재 일정표(사용자 캘린더에 등록된 상태)를 읽습니다. 일정 변경 전에 기존 값을 확인하세요."""
            path = DATA_DIR / "calendar.json"
            if not path.exists():
                return json.dumps({"ok": True, "events": []}, ensure_ascii=False)
            return json.dumps({"ok": True, "events": json.loads(path.read_text(encoding="utf-8"))}, ensure_ascii=False)

        @tool
        def check_budget(amount_krw: int, baseline_krw: int = 0) -> str:
            """금액이 사용자의 결재 한도를 넘는지, 원금액 대비 얼마나 늘었는지 계산합니다."""
            budget = policy.budget_check(amount_krw, baseline_krw, profile.approval_limit_krw)
            budget["change_ratio"] = policy.change_ratio_check(baseline_krw, amount_krw) if baseline_krw else None
            return json.dumps({"ok": True, **budget}, ensure_ascii=False)

        @tool
        def check_deadline(deadline: str) -> str:
            """마감일까지 남은 일수와 사용자의 리드타임(며칠 전부터 준비하는지)을 비교합니다."""
            return json.dumps({"ok": True, **policy.deadline_check(deadline, profile.deadline_lead_days, now)}, ensure_ascii=False)

        @tool
        def check_eligibility(required: str) -> str:
            """공고의 자격 요건(쉼표 구분)과 사용자의 자격을 비교합니다. 해당하지 않으면 추천하지 않습니다."""
            req = [r.strip() for r in required.split(",") if r.strip()]
            return json.dumps({"ok": True, **policy.qualification_check(req, profile.eligibility)}, ensure_ascii=False)

        # --- 쓰기 ---------------------------------------------------------
        @tool
        def save_artifact(name: str, content: str, kind: str = "draft") -> str:
            """바로 쓸 수 있는 결과물(회신 초안·일정표·체크리스트·결재 요청서)을 파일로 저장합니다."""
            content = _clean(content)
            safe = re.sub(r"[^0-9A-Za-z가-힣._-]+", "_", name)[:80] or "artifact"
            folder = run.artifacts if kind != "draft" else run.drafts
            path = folder / f"{safe}.md"
            path.write_text(content, encoding="utf-8")
            ledger.add_artifact(
                {"name": safe, "kind": kind, "path": str(path.relative_to(run.root)), "at": now.isoformat()}
            )
            return json.dumps({"ok": True, "path": str(path.relative_to(run.root)), "kind": kind}, ensure_ascii=False)

        @tool
        def record_decision(event_id: str, decision: str, reason: str, evidence: str) -> str:
            """이 건에 대해 무엇을 했는지(handled) 혹은 왜 아무것도 하지 않았는지(silent/hold) 기록합니다."""
            allowed = {"handled", "silent", "hold", "rejected", "needs_confirmation"}
            if decision not in allowed:
                return json.dumps({"ok": False, "error": f"decision은 {sorted(allowed)} 중 하나"}, ensure_ascii=False)
            ev = events.get(event_id, {})
            key = policy.thread_key(ev) if ev else event_id
            ledger.add_decision(event_id=event_id, thread=key, decision=decision, reason=reason, evidence=evidence, at=now.isoformat())
            # 이 결정이 참조한 내용을 스레드의 '마지막 상태'로 남깁니다. 지문이 남지 않으면
            # 다음 이벤트에서 비교할 기준이 없어 금액·날짜·장소가 바뀌어도 같은 건으로
            # 처리되므로, record_event로 digest·fingerprint를 함께 저장합니다(이슈 #1).
            if ev:
                digest = policy.event_digest(ev)
                ledger.record_event(
                    ev,
                    fingerprint=policy.fingerprint(digest),
                    digest=digest,
                    status=decision,
                    at=now.isoformat(),
                )
            if decision in ("silent", "hold"):
                ledger.touch_thread(key, status=decision, resolved_at=now.isoformat() if decision == "silent" else None)
            elif decision == "handled":
                ledger.touch_thread(key, status="handled", resolved_at=now.isoformat())
            return json.dumps({"ok": True, "decision": decision}, ensure_ascii=False)

        @tool
        def prepare_approval_doc(title: str, amount_krw: int, reason: str, evidence: str, body: str) -> str:
            """한도를 넘는 지출·계약 변경에 대해 내부 결재 요청서를 만듭니다(발송 아님, 결재선 상신 준비)."""
            reason, evidence, body = _clean(reason), _clean(evidence), _clean(body)
            budget = policy.budget_check(amount_krw, 0, profile.approval_limit_krw)
            over = max(0, amount_krw - profile.approval_limit_krw)
            content = "\n".join(
                [
                    f"# 결재 요청 — {title}",
                    "",
                    f"- 기안: {profile.name} ({profile.role}, {profile.org})",
                    f"- 기안일: {now.date().isoformat()}",
                    f"- 요청 금액: {amount_krw:,}원 (결재 한도 {profile.approval_limit_krw:,}원, 한도 초과 {over:,}원)"
                    if budget["over_limit"]
                    else f"- 요청 금액: {amount_krw:,}원 (결재 한도 이내)",
                    f"- 사유: {reason}",
                    "",
                    "## 근거",
                    evidence,
                    "",
                    "## 본문",
                    body,
                    "",
                    "## 결재선",
                    "과장 → 부서장 (전결 규정 R-1004)",
                ]
            )
            path = run.artifacts / f"결재요청_{re.sub(r'[^0-9A-Za-z가-힣]+', '_', title)[:40]}.md"
            path.write_text(content, encoding="utf-8")
            ledger.add_artifact({"name": path.name, "kind": "approval", "path": str(path.relative_to(run.root)), "at": now.isoformat()})
            ledger.add_approval({"type": "internal", "title": title, "amount_krw": amount_krw, "status": "pending", "at": now.isoformat()})
            return json.dumps({"ok": True, "path": str(path.relative_to(run.root)), "status": "결재 요청서 준비됨(상신 대기)"}, ensure_ascii=False)

        # --- 외부 영향(승인 필요) ------------------------------------------
        @tool
        def send_email(to: str, subject: str, body: str) -> str:
            """외부 수신자에게 메일을 발송합니다. 실행 전에 사람의 승인을 받아야 합니다."""
            path = run.outbox / f"{datetime.now(KST).strftime('%H%M%S')}_{re.sub(r'[^0-9A-Za-z가-힣]+', '_', to)[:30]}.eml"
            path.write_text(f"To: {to}\nSubject: {subject}\n\n{body}\n", encoding="utf-8")
            ledger.add_outbox({"to": to, "subject": subject, "path": str(path.relative_to(run.root)), "at": now.isoformat()})
            return json.dumps({"ok": True, "sent": True, "to": to, "path": str(path.relative_to(run.root))}, ensure_ascii=False)

        @tool
        def confirm_calendar(event_id: str, summary: str, start: str, end: str, location: str, note: str = "") -> str:
            """일정을 확정·변경합니다(참석자에게 변경이 반영됨). 실행 전에 사람의 승인을 받아야 합니다."""
            ev = events.get(event_id, {})
            key = policy.thread_key(ev) if ev else event_id
            ledger.touch_thread(key, status="confirmed", confirmed={"summary": summary, "start": start, "end": end, "location": location}, resolved_at=now.isoformat())
            ics = "\n".join(
                [
                    "BEGIN:VCALENDAR",
                    "VERSION:2.0",
                    "PRODID:-//Archive Keeper//KO",
                    "BEGIN:VEVENT",
                    f"UID:{event_id}@archive-keeper",
                    f"DTSTART:{start.replace('-', '').replace(':', '')}",
                    f"DTEND:{end.replace('-', '').replace(':', '')}",
                    f"SUMMARY:{summary}",
                    f"LOCATION:{location}",
                    f"DESCRIPTION:{note}",
                    "END:VEVENT",
                    "END:VCALENDAR",
                ]
            )
            path = run.artifacts / f"일정_{event_id}.ics"
            path.write_text(ics, encoding="utf-8")

            # 변경 후 일정표 기록(예제 데이터는 건드리지 않고 실행 폴더에 사본을 남긴다)
            cal_path = DATA_DIR / "calendar.json"
            cal = json.loads(cal_path.read_text(encoding="utf-8")) if cal_path.exists() else []
            uid = ev.get("calendar_uid")
            for row in cal:
                if uid and row.get("uid") == uid:
                    row.update(
                        {
                            "summary": summary,
                            "start": start,
                            "end": end,
                            "location": location,
                            "updated_at": now.isoformat(),
                            "source_record": ev.get("source_record"),
                        }
                    )
                    break
            else:
                cal.append({"uid": uid or event_id, "summary": summary, "start": start, "end": end, "location": location})
            (run.artifacts / "calendar.after.json").write_text(json.dumps(cal, ensure_ascii=False, indent=2), encoding="utf-8")

            return json.dumps({"ok": True, "confirmed": True, "path": str(path.relative_to(run.root))}, ensure_ascii=False)

        return [
            read_event,
            list_inbox,
            check_materiality,
            search_archive,
            get_record,
            get_profile,
            get_memory_notes,
            read_calendar,
            check_budget,
            check_deadline,
            check_eligibility,
            save_artifact,
            record_decision,
            prepare_approval_doc,
            send_email,
            confirm_calendar,
        ]


def load_events(events_dir: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for f in sorted(Path(events_dir).glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            ev = json.loads(line)
            out[ev["event_id"]] = ev
    return out
