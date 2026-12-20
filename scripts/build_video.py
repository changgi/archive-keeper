"""시연 영상 빌드 — 제출용 빌더로 옮겼습니다.

    python3 submissions/langchain-personal-agent-2026/build/video/build_video.py [ko|en]

나레이션 문장은 submissions/langchain-personal-agent-2026/build/video/narration.json,
장면은 같은 폴더의 build_video.py, 음성은 제품 speech CLI 로 만듭니다.
결과: submissions/langchain-personal-agent-2026/demo.mp4, demo.en.mp4
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "submissions" / "langchain-personal-agent-2026" / "build" / "video" / "build_video.py"

if __name__ == "__main__":
    sys.argv[0] = str(BUILDER)
    runpy.run_path(str(BUILDER), run_name="__main__")
