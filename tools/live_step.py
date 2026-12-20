"""live 모드에서 하루치 이벤트를 하나씩 실행하는 도우미.

`replay_day`는 day 디렉터리를 지우고 7개 이벤트를 한 번에 돌기 때문에
제한된 실행 시간 안에 끝내기 어렵다. 이 스크립트는 같은 `run_event`·
같은 ledger를 이어 쓰며 지정한 순번의 이벤트 하나만 실행한다.

    PYTHONPATH=src python3 tools/live_step.py 1 [provider:model]
    PYTHONPATH=src python3 tools/live_step.py summary

마지막 `summary`는 7개가 다 끝났을 때 `day-summary.md`를 만든다.
"""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from archive_keeper.runner import RunResult, run_event, write_day_summary
from archive_keeper.settings import DATA_DIR, KST, SCENARIO_DIR
from archive_keeper.store import Ledger
from archive_keeper.tools import ArchiveIndex, load_events

ROOT = Path(__file__).resolve().parent.parent
DAY = "2026-12-09"
DAY_DIR = ROOT / "outputs_live_20261220" / f"day-{DAY}"
RESULTS_DIR = DAY_DIR / "_live_results"
DEFAULT_MODEL = "google_genai:gemini-3.5-flash"


def _order() -> list[Path]:
    return sorted((SCENARIO_DIR / "day").glob("*.json"))


def _save_result(idx: int, res: RunResult) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    data = res.as_dict()
    data["subject"] = res.subject
    (RESULTS_DIR / f"{idx:02d}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _summary() -> None:
    order = _order()
    results: list[RunResult] = []
    for i in range(1, len(order) + 1):
        p = RESULTS_DIR / f"{i:02d}.json"
        if not p.exists():
            print(f"missing: {p.name}")
            return
        d = json.loads(p.read_text(encoding="utf-8"))
        results.append(
            RunResult(
                run_id=d["run_id"],
                event_id=d["event_id"],
                subject=d.get("subject", ""),
                decisions=d.get("decisions", []),
                artifacts=d.get("artifacts", []),
                approvals=d.get("approvals", []),
                action=d.get("action", ""),
                reason=d.get("reason", ""),
                trace_json=Path(d["trace_json"]) if d.get("trace_json") else None,
                trace_md=Path(d["trace_md"]) if d.get("trace_md") else None,
            )
        )
    write_day_summary(DAY_DIR, results, DAY, "live")
    print(f"day-summary.md written — {len(results)} events")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("usage: live_step.py <index 1-7 | summary> [model]")
    if sys.argv[1] == "summary":
        _summary()
        return

    idx = int(sys.argv[1])
    model = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_MODEL
    order = _order()
    path = order[idx - 1]
    scenario = json.loads(path.read_text(encoding="utf-8"))
    event_id = scenario["event_id"]
    run_id = f"{idx:02d}-{event_id}"

    DAY_DIR.mkdir(parents=True, exist_ok=True)
    ledger_path = DAY_DIR / "ledger.json"
    if not ledger_path.exists():
        shutil.copy(DATA_DIR / "seed" / "ledger.json", ledger_path)
    ledger = Ledger(ledger_path)
    events = load_events(DATA_DIR / "events")
    index = ArchiveIndex(DATA_DIR / "records")

    t0 = datetime.now()
    res = run_event(
        event_id=event_id,
        scenario=scenario,
        mode="live",
        model_name=model,
        profile_path=None,
        events=events,
        index=index,
        ledger=ledger,
        output_root=DAY_DIR,
        run_id=run_id,
        now=datetime.now(KST),
    )
    _save_result(idx, res)
    dt = (datetime.now() - t0).total_seconds()
    print(f"[{idx}/7] {event_id} -> {res.action} ({dt:.0f}s) :: {res.reason[:200]}")


if __name__ == "__main__":
    main()
