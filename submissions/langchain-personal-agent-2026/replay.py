#!/usr/bin/env python3
"""기록지기 제출물 재현 검사 — API 키 없이 같은 판단과 산출물이 다시 나오는지 확인한다.

    python3 submissions/langchain-personal-agent-2026/replay.py

하는 일
  1. `python -m archive_keeper.cli day` 와 `compare` 를 임시 폴더에 다시 실행한다(재현 모드).
  2. 7건의 최종 행동, 산출물, 발송 폴더(outbox) 상태가 제출 기록과 같은지 확인한다.
  3. `pytest -q tests` 로 회귀 테스트 14건을 확인한다.
  4. 결과를 eval/replay-result.json 에 남기고, 하나라도 다르면 종료 코드 1.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUB = Path(__file__).resolve().parent
NOW = "2026-12-09T12:00:00+09:00"

EXPECTED = [
    ("01-evt-1209-001", "handled", ["artifacts/결재요청", "drafts/회신초안"], 0),
    ("02-evt-1209-002", "silent", [], 0),
    ("03-evt-1209-003", "handled", ["artifacts/일정변경점"], 0),
    ("04-evt-1209-004", "handled", ["artifacts/제출체크리스트"], 0),
    ("05-evt-1209-005", "handled", ["drafts/회신초안"], 1),
    ("06-evt-1209-006", "rejected", ["drafts/회신초안", "artifacts/결재요청"], 0),
    ("07-evt-1209-007", "silent", [], 0),
]


def sh(cmd: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env or os.environ)


def main() -> int:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    checks: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="archive-keeper-replay-") as td:
        out = Path(td) / "out"
        r1 = sh([sys.executable, "-m", "archive_keeper.cli", "day", "--now", NOW, "--output", str(out)], env)
        r2 = sh([sys.executable, "-m", "archive_keeper.cli", "compare", "--now", NOW, "--output", str(out)], env)
        checks.append({"name": "cli day exit 0", "ok": r1.returncode == 0, "detail": r1.stdout.strip().splitlines()[-1] if r1.stdout.strip() else r1.stderr[-200:]})
        checks.append({"name": "cli compare exit 0", "ok": r2.returncode == 0})
        day_dir = out / "day-2026-12-09"
        for run_id, action, artifact_prefixes, outbox_n in EXPECTED:
            d = day_dir / run_id
            res = json.loads((d / "result.json").read_text(encoding="utf-8")) if (d / "result.json").exists() else {}
            paths = [a.get("path", "") for a in res.get("artifacts", [])]
            ok_action = res.get("action") == action
            ok_art = all(any(p.startswith(pre) for p in paths) for pre in artifact_prefixes)
            ob = d / "outbox"
            n_ob = len(list(ob.glob("*"))) if ob.exists() else 0
            ok_ob = n_ob == outbox_n
            checks.append({"name": f"{run_id} {action}", "ok": ok_action and ok_art and ok_ob,
                           "detail": {"action": res.get("action"), "artifacts": paths, "outbox_files": n_ob}})
        checks.append({"name": "03 ICS created after calendar approval",
                       "ok": any((day_dir / "03-evt-1209-003" / "artifacts").glob("*.ics"))})
        cmp_md = (out / "profile-compare" / "compare.md").read_text(encoding="utf-8")
        checks.append({"name": "profile A over limit -> approval request", "ok": "A_한도100만" in cmp_md and "결재요청" in cmp_md})
        checks.append({"name": "profile B within limit -> purchase order draft", "ok": "B_한도300만" in cmp_md and "발주요청초안" in cmp_md})

    pt = sh([sys.executable, "-m", "pytest", "-q", "tests"], env)
    m = re.search(r"(\d+) passed", pt.stdout)
    f = re.search(r"(\d+) failed", pt.stdout)
    passed = int(m.group(1)) if m else 0
    failed = int(f.group(1)) if f else 0
    checks.append({"name": "pytest", "ok": passed >= 14 and failed == 0, "detail": {"passed": passed, "failed": failed}})
    recs = sorted(p.name for p in (SUB / "records").glob("*.json"))
    checks.append({"name": "records >= 5", "ok": len(recs) >= 5, "detail": recs})

    ok = all(c["ok"] for c in checks)
    result = {"ok": ok, "mode": "replay", "now": NOW, "checks": checks}
    (SUB / "eval").mkdir(exist_ok=True)
    (SUB / "eval" / "replay-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    for c in checks:
        print(("PASS " if c["ok"] else "FAIL ") + c["name"])
    print(json.dumps({"ok": ok, "checks": len(checks), "failed": sum(1 for c in checks if not c["ok"])}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
