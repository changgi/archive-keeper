"""실행기 — 하루치 이벤트 재생, 승인 중단 처리, 산출물·기록 저장."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from langgraph.types import Command

from . import policy
from .agent import build_agent
from .profile import Profile, load_profile
from .settings import DATA_DIR, KST, OUTPUT_DIR, SCENARIO_DIR, RunPaths
from .store import Ledger
from .tools import ArchiveIndex, Toolbox, load_events
from .trace import TraceRecorder


@dataclass
class RunResult:
    run_id: str
    event_id: str
    subject: str = ""
    decisions: list[dict[str, Any]] = field(default_factory=list)
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    approvals: list[dict[str, Any]] = field(default_factory=list)
    action: str = ""
    reason: str = ""
    trace_json: Path | None = None
    trace_md: Path | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "event_id": self.event_id,
            "action": self.action,
            "reason": self.reason,
            "decisions": self.decisions,
            "artifacts": self.artifacts,
            "approvals": self.approvals,
            "trace_json": str(self.trace_json) if self.trace_json else None,
            "trace_md": str(self.trace_md) if self.trace_md else None,
        }


def _action_label(decisions: list[dict[str, Any]], artifacts: list[dict[str, Any]]) -> tuple[str, str]:
    if not decisions:
        if artifacts:
            return "prepared", f"산출물 {len(artifacts)}건 생성"
        return "silent", "기록된 결정 없음"
    last = decisions[-1]
    labels = {
        "handled": "행동 완료",
        "silent": "침묵(개입하지 않음)",
        "hold": "보류",
        "needs_confirmation": "확인 요청",
        "rejected": "승인 거절 반영",
    }
    action = last["decision"]
    return action, f"{labels.get(action, action)} — {last.get('reason', '')}"


def run_event(
    *,
    event_id: str,
    scenario: dict[str, Any],
    mode: str,
    model_name: str,
    profile_path: Path | None,
    events: dict[str, dict[str, Any]],
    index: ArchiveIndex,
    ledger: Ledger,
    output_root: Path,
    run_id: str,
    now: datetime | None = None,
) -> RunResult:
    now = now or datetime.now(KST)
    run = RunPaths(run_id=run_id, root=output_root / run_id).ensure()
    profile = load_profile(profile_path)

    dec_start = len(ledger.data["decisions"])
    art_start = len(ledger.data["artifacts"])
    app_start = len(ledger.data["approvals"])

    toolbox = Toolbox(
        run=run, ledger=ledger, profile=profile, index=index, events=events, now=now, mode=mode
    )
    agent = build_agent(toolbox=toolbox, profile=profile, mode=mode, model_name=model_name, scenario=scenario)

    ev = events[event_id]
    recorder = TraceRecorder(
        {
            "run_id": run_id,
            "title": ev.get("subject", event_id),
            "event_id": event_id,
            "thread_id": policy.thread_key(ev),
            "mode": mode,
            "model": model_name if mode == "live" else "replay-scripted",
            "started_at": now.isoformat(),
            "profile": str(profile_path or DATA_DIR / "profile.yaml"),
        }
    )
    recorder.mark("input", event=ev)

    mat = policy.materiality(ev, ledger.thread(policy.thread_key(ev)), ledger.all_fingerprints())
    recorder.meta["materiality"] = mat["status"]

    config = {"configurable": {"thread_id": f"{run_id}:{event_id}"}, "callbacks": [recorder]}
    kickoff = scenario.get(
        "kickoff",
        f"새 이벤트가 도착했습니다: {event_id}. 원문을 확인하고, 이 사람에게 지금 필요한 "
        f"행동이 있는지 판단해 다음 단계까지 준비하세요. 할 일이 없으면 이유를 남기고 끝내세요.",
    )

    approvals_script = list(scenario.get("approvals", []))
    result = agent.invoke({"messages": [{"role": "user", "content": kickoff}]}, config)

    guard = 0
    while "__interrupt__" in result and guard < 5:
        guard += 1
        interrupt = result["__interrupt__"][0]
        request = interrupt.value
        recorder.mark("approval_request", request=request)
        decisions_in = []
        for action in request.get("action_requests", []):
            name = action.get("name")
            spec = next((a for a in approvals_script if a.get("tool") == name), None)
            decision = (spec or {}).get("decision") or {"type": "reject", "message": "승인자가 없어 보류합니다."}
            decisions_in.append(decision)
            recorder.mark("approval_decision", tool=name, decision=decision, args=action.get("args"))
        result = agent.invoke(Command(resume={"decisions": decisions_in}), config)

    # --- 결과 집계 -------------------------------------------------------
    decisions = list(ledger.data["decisions"][dec_start:])
    artifacts = list(ledger.data["artifacts"][art_start:])
    approvals = list(ledger.data["approvals"][app_start:])
    action, reason = _action_label(decisions, artifacts)

    recorder.meta.update({"action": action, "reason": reason, "artifacts": artifacts, "decisions": decisions})
    recorder.mark("final", action=action, reason=reason, artifacts=[a.get("path") for a in artifacts])
    recorder.write(run.trace_json, run.trace_md)

    # 실행 결과 요약 파일
    (run.root / "result.json").write_text(
        json.dumps(
            {
                "run_id": run_id,
                "event_id": event_id,
                "subject": ev.get("subject"),
                "event": ev,
                "materiality": mat,
                "action": action,
                "reason": reason,
                "decisions": decisions,
                "artifacts": artifacts,
                "approvals": approvals,
                "outbox": ledger.outbox(),
                "final_message": _last_ai_text(result),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return RunResult(
        run_id=run_id,
        event_id=event_id,
        subject=ev.get("subject", ""),
        decisions=decisions,
        artifacts=artifacts,
        approvals=approvals,
        action=action,
        reason=reason,
        trace_json=run.trace_json,
        trace_md=run.trace_md,
    )


def _last_ai_text(result: dict[str, Any]) -> str:
    for msg in reversed(result.get("messages", [])):
        if getattr(msg, "type", "") == "ai" and getattr(msg, "content", ""):
            content = msg.content
            if isinstance(content, list):
                return " ".join(str(c.get("text", "")) for c in content if isinstance(c, dict))
            return str(content)
    return ""


# --------------------------------------------------------------------------
# 하루치 재생
# --------------------------------------------------------------------------
def replay_day(
    *,
    day: str = "2026-12-09",
    mode: str = "replay",
    model_name: str = "anthropic:claude-sonnet-4-5",
    profile_path: Path | None = None,
    data_dir: Path = DATA_DIR,
    output_root: Path = OUTPUT_DIR,
    scenario_dir: Path = SCENARIO_DIR,
    now: datetime | None = None,
) -> list[RunResult]:
    day_dir = output_root / f"day-{day}"
    if day_dir.exists():
        shutil.rmtree(day_dir)
    day_dir.mkdir(parents=True, exist_ok=True)

    # 시작 상태를 seed에서 복사 (재생은 항상 같은 지점에서 시작)
    seed = data_dir / "seed" / "ledger.json"
    ledger_path = day_dir / "ledger.json"
    if seed.exists():
        shutil.copy(seed, ledger_path)
    ledger = Ledger(ledger_path)

    events = load_events(data_dir / "events")
    index = ArchiveIndex(data_dir / "records")
    now = now or datetime.now(KST)

    results: list[RunResult] = []
    order = sorted(Path(scenario_dir / "day").glob("*.json"))
    for n, path in enumerate(order, start=1):
        scenario = json.loads(path.read_text(encoding="utf-8"))
        event_id = scenario["event_id"]
        run_id = f"{n:02d}-{event_id}"
        res = run_event(
            event_id=event_id,
            scenario=scenario,
            mode=mode,
            model_name=model_name,
            profile_path=profile_path,
            events=events,
            index=index,
            ledger=ledger,
            output_root=day_dir,
            run_id=run_id,
            now=now,
        )
        results.append(res)

    write_day_summary(day_dir, results, day, mode)
    return results


def write_day_summary(day_dir: Path, results: list[RunResult], day: str, mode: str) -> None:
    lines = [
        f"# {day} 하루 재생 결과 — 기록지기",
        "",
        f"- 모드: {mode}",
        f"- 이벤트 {len(results)}건",
        "",
        "| # | 이벤트 | 제목 | 판단한 행동 | 산출물 |",
        "|---|---|---|---|---|",
    ]
    for i, r in enumerate(results, start=1):
        arts = ", ".join(a.get("name", "") for a in r.artifacts) or "—"
        lines.append(f"| {i} | `{r.event_id}` | {r.subject} | **{r.action}** | {arts} |")
    lines += ["", "## 건별 이유", ""]
    for r in results:
        lines.append(f"### {r.event_id} — {r.action}")
        lines.append(f"{r.reason}")
        for d in r.decisions:
            lines.append(f"- 결정 `{d['decision']}`: {d.get('reason', '')}")
        for a in r.artifacts:
            lines.append(f"- 산출물 `{a['path']}`")
        lines.append("")
    (day_dir / "day-summary.md").write_text("\n".join(lines), encoding="utf-8")
