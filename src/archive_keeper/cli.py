"""명령줄 실행기.

  python -m archive_keeper.cli day                # 2026-12-09 하루 재생(7건)
  python -m archive_keeper.cli compare            # 같은 이벤트, 다른 프로필 → 다른 행동
  python -m archive_keeper.cli day --mode live    # 실제 모델로 실행(LANGSMITH 추적 포함)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from .profile import load_profile
from .runner import replay_day, run_event, write_day_summary
from .settings import DATA_DIR, KST, OUTPUT_DIR, SCENARIO_DIR, RunPaths
from .store import Ledger
from .tools import ArchiveIndex, load_events


def _enable_langsmith() -> None:
    """LANGSMITH_API_KEY가 있으면 LangChain 자체 추적을 켭니다(코드 변경 없음)."""
    if os.environ.get("LANGSMITH_API_KEY") and not os.environ.get("LANGSMITH_TRACING"):
        os.environ["LANGSMITH_TRACING"] = "true"
    os.environ.setdefault("LANGSMITH_PROJECT", "archive-keeper")


def cmd_day(args: argparse.Namespace) -> None:
    _enable_langsmith()
    results = replay_day(
        day=args.day,
        mode=args.mode,
        model_name=args.model,
        profile_path=Path(args.profile) if args.profile else None,
        output_root=Path(args.output),
        now=datetime.fromisoformat(args.now) if args.now else None,
    )
    print(f"\n하루 재생 완료 — {len(results)}건")
    for r in results:
        print(f"  · {r.event_id:16s} {r.action:10s} {r.reason[:70]}")


def cmd_compare(args: argparse.Namespace) -> None:
    """같은 이벤트(수정 견적)를 두 프로필로 실행해 행동 차이를 보여줍니다."""
    _enable_langsmith()
    out = Path(args.output) / "profile-compare"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    events = load_events(DATA_DIR / "events")
    index = ArchiveIndex(DATA_DIR / "records")
    scenario = json.loads((SCENARIO_DIR / "compare" / "quote_limit300.json").read_text(encoding="utf-8"))  # 동일 시나리오, 분기는 도구 결과로
    now = datetime.fromisoformat(args.now) if args.now else datetime.now(KST)

    rows = []
    for label, profile_file in (("A_한도100만", "profile.yaml"), ("B_한도300만", "profile_limit300.yaml")):
        ledger = Ledger(out / label / "ledger.json")
        ledger.save()
        res = run_event(
            event_id="evt-1209-001",
            scenario=scenario,
            mode=args.mode,
            model_name=args.model,
            profile_path=DATA_DIR / profile_file,
            events=events,
            index=index,
            ledger=ledger,
            output_root=out / label,
            run_id="run",
            now=now,
        )
        prof = load_profile(DATA_DIR / profile_file)
        rows.append(
            {
                "profile": label,
                "approval_limit_krw": prof.approval_limit_krw,
                "action": res.action,
                "reason": res.reason,
                "artifacts": [a.get("path") for a in res.artifacts],
                "trace": str(res.trace_json),
            }
        )
    (out / "compare.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    md = ["# 개인화 비교 — 같은 이벤트, 다른 설정", "", "| 프로필 | 결재 한도 | 행동 | 산출물 |", "|---|---|---|---|"]
    for r in rows:
        md.append(
            f"| {r['profile']} | {r['approval_limit_krw']:,}원 | **{r['action']}** | {', '.join(r['artifacts']) or '—'} |"
        )
    (out / "compare.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="archive-keeper", description="기록지기 — 기록관을 위한 개인 에이전트")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--mode", choices=["replay", "live"], default=os.environ.get("ARCHIVE_KEEPER_MODE", "replay"))
        sp.add_argument("--model", default=os.environ.get("ARCHIVE_KEEPER_MODEL", "anthropic:claude-sonnet-4-5"))
        sp.add_argument("--profile", default=None, help="프로필 YAML 경로(기본 data/profile.yaml)")
        sp.add_argument("--output", default=str(OUTPUT_DIR))
        sp.add_argument("--now", default=None, help="기준 시각(ISO). 재현 시 고정")

    d = sub.add_parser("day", help="하루치 이벤트 재생")
    d.add_argument("--day", default="2026-12-09")
    common(d)
    d.set_defaults(func=cmd_day)

    c = sub.add_parser("compare", help="프로필 개인화 비교")
    common(c)
    c.set_defaults(func=cmd_compare)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
