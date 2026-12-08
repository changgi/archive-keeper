"""경로·환경 설정.

모든 경로는 저장소 루트 기준이며, 환경변수로 덮어쓸 수 있습니다.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("ARCHIVE_KEEPER_DATA", REPO_ROOT / "data"))
OUTPUT_DIR = Path(os.environ.get("ARCHIVE_KEEPER_OUTPUT", REPO_ROOT / "outputs"))
SCENARIO_DIR = Path(os.environ.get("ARCHIVE_KEEPER_SCENARIOS", REPO_ROOT / "scenarios"))

DEFAULT_MODEL = os.environ.get("ARCHIVE_KEEPER_MODEL", "anthropic:claude-sonnet-4-5")


def now_kst() -> datetime:
    """실행 시각. ARCHIVE_KEEPER_NOW 로 고정하면 재현이 완전해집니다."""
    fixed = os.environ.get("ARCHIVE_KEEPER_NOW")
    if fixed:
        return datetime.fromisoformat(fixed)
    return datetime.now(KST)


@dataclass(frozen=True)
class RunPaths:
    run_id: str
    root: Path

    @property
    def artifacts(self) -> Path:
        return self.root / "artifacts"

    @property
    def drafts(self) -> Path:
        return self.root / "drafts"

    @property
    def outbox(self) -> Path:
        return self.root / "outbox"

    @property
    def trace_json(self) -> Path:
        return self.root / "trace.json"

    @property
    def trace_md(self) -> Path:
        return self.root / "trace.md"

    @property
    def ledger(self) -> Path:
        return self.root / "ledger.json"

    def ensure(self) -> "RunPaths":
        for d in (self.root, self.artifacts, self.drafts, self.outbox):
            d.mkdir(parents=True, exist_ok=True)
        return self
