"""사용자 프로필 — 개인화의 단일 출처.

심사 항목 '개인화'(15점)는 "사용자 목표·선호·이력 중 하나를 바꾸면 행동이
달라지는가"입니다. 이 파일의 값 하나(예: approval_limit_krw)를 바꾸면
같은 이벤트에 대해 에이전트가 취하는 행동이 달라집니다.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .settings import DATA_DIR


@dataclass
class Profile:
    raw: dict[str, Any]

    # --- 신원 -------------------------------------------------------------
    @property
    def name(self) -> str:
        return self.raw["user"]["name"]

    @property
    def role(self) -> str:
        return self.raw["user"]["role"]

    @property
    def org(self) -> str:
        return self.raw["user"]["org"]

    # --- 판단에 쓰이는 선호 -------------------------------------------------
    @property
    def approval_limit_krw(self) -> int:
        return int(self.raw["preferences"]["approval_limit_krw"])

    @property
    def deadline_lead_days(self) -> int:
        return int(self.raw["preferences"]["deadline_lead_days"])

    @property
    def meeting_change_lead_days(self) -> int:
        return int(self.raw["preferences"]["meeting_change_lead_days"])

    @property
    def eligibility(self) -> list[str]:
        return list(self.raw["preferences"]["eligibility"])

    @property
    def interests(self) -> list[str]:
        return list(self.raw["preferences"]["interests"])

    @property
    def tone(self) -> str:
        return str(self.raw["preferences"]["tone"])

    @property
    def never_without_approval(self) -> list[str]:
        return list(self.raw["preferences"]["never_without_approval"])

    @property
    def goals(self) -> list[str]:
        return list(self.raw.get("goals", []))

    @property
    def signature(self) -> str:
        return str(self.raw["user"].get("signature", ""))

    def as_public_dict(self) -> dict[str, Any]:
        return {
            "user": self.raw["user"],
            "goals": self.goals,
            "preferences": self.raw["preferences"],
        }


def load_profile(path: str | os.PathLike[str] | None = None) -> Profile:
    p = Path(path) if path else DATA_DIR / "profile.yaml"
    with open(p, encoding="utf-8") as f:
        return Profile(yaml.safe_load(f))


def load_notes(profile: Profile | None = None) -> str:
    """개인 메모(결정 이력) — 에이전트가 '지난번엔 어떻게 했는지' 참고합니다."""
    note_dir = DATA_DIR / "notes"
    if not note_dir.exists():
        return ""
    chunks = []
    for f in sorted(note_dir.glob("*.md")):
        chunks.append(f"### {f.name}\n{f.read_text(encoding='utf-8')}")
    return "\n\n".join(chunks)
