#!/usr/bin/env python3
"""설명서와 영상에 넣을 화면 그림을 실제 실행 출력으로 만든다.

    python3 submissions/langchain-personal-agent-2026/build/shots.py

- build/day-stdout.txt : `python -m archive_keeper.cli day` 실제 표준출력
- build/compare-stdout.txt : `python -m archive_keeper.cli compare` 실제 표준출력
- outputs/ 의 결재 요청서·발주 초안·trace
"""
from __future__ import annotations

import html
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUB = Path(__file__).resolve().parents[1]
BUILD = SUB / "build"
SHOTS = BUILD / "shots"
DAY = ROOT / "outputs" / "day-2026-12-09"
CMP = ROOT / "outputs" / "profile-compare"

F = json.loads((BUILD / "facts.json").read_text(encoding="utf-8"))


def esc(x) -> str:
    return html.escape(str(x))


def capture(html_text: str, out: Path, w: int, h: int) -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        p = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        p.set_content(html_text, wait_until="load")
        p.wait_for_timeout(250)
        p.screenshot(path=str(out))
        b.close()


BASE_CSS = """
* { box-sizing: border-box; }
body { margin: 0; font-family: "Noto Sans KR", "Noto Sans CJK KR", sans-serif; background: #eef2f7; color: #0f172a; }
.win { width: 100%; height: 100%; padding: 18px; display: flex; flex-direction: column; gap: 10px; }
.bar { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #475569; }
.dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
.badge { margin-left: auto; font-size: 11.5px; font-weight: 700; padding: 3px 10px; border-radius: 99px; background: #dbeafe; color: #1e40af; }
.panel { background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; overflow: hidden; }
.term { background: #0b1220; color: #e2e8f0; padding: 12px 14px; font-family: "Noto Sans Mono CJK KR", monospace; font-size: 11.5px; line-height: 1.55; white-space: pre-wrap; }
.term .cmd { color: #93c5fd; }
.term .ok { color: #86efac; }
.mono { font-family: "Noto Sans Mono CJK KR", monospace; }
h4 { margin: 0; padding: 8px 12px; font-size: 12.5px; background: #f1f5f9; border-bottom: 1px solid #e2e8f0; color: #1e3a8a; }
.body { padding: 10px 12px; font-size: 11.5px; line-height: 1.55; }
.md { white-space: pre-wrap; }
.pill { display: inline-block; padding: 1px 7px; border-radius: 99px; background: #f1f5f9; border: 1px solid #cbd5e1; font-size: 10.5px; margin: 0 3px 3px 0; font-family: "Noto Sans Mono CJK KR", monospace; }
.pill.blue { background: #dbeafe; border-color: #93c5fd; color: #1e40af; }
.pill.amber { background: #fef3c7; border-color: #fcd34d; color: #92400e; }
.pill.green { background: #dcfce7; border-color: #86efac; color: #166534; }
.kpi { display: flex; gap: 6px; }
.kpi div { flex: 1; border: 1px solid #e2e8f0; border-radius: 7px; padding: 5px 6px; text-align: center; }
.kpi b { display: block; font-size: 15px; color: #1e40af; }
.kpi span { font-size: 9.5px; color: #64748b; }
table { width: 100%; border-collapse: collapse; font-size: 11px; }
th { text-align: left; background: #eff6ff; color: #1e3a8a; padding: 5px 7px; border-bottom: 1.5px solid #93c5fd; }
td { padding: 4px 7px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
"""


def cover_html(lang: str, day_stdout: str) -> str:
    ko = lang == "ko"
    d01 = json.loads((SUB / "records" / "01-act.json").read_text(encoding="utf-8"))
    tools = d01["trace"]["summary"]["tool_calls"]
    out_lines = [l for l in day_stdout.splitlines() if l.strip()]
    term = "\n".join(out_lines)
    doc = (DAY / "01-evt-1209-001" / "artifacts" /
           "결재요청_교육_교재_인쇄_계약금액_변경_890_000원_1_240_000원_.md").read_text(encoding="utf-8")
    doc_excerpt = "\n".join(doc.splitlines()[:12])
    pill = "".join(f'<span class="pill{" blue" if i in (4, 8, 9) else ""}">{esc(t)}</span>' for i, t in enumerate(tools))
    title = "실제 실행 출력 · 재현 모드(replay) · 2026-12-09 하루" if ko else "Actual run output · replay mode · one day, 9 Dec 2026"
    t1 = "하루 재생 완료 — 7건" if ko else "day replay — 7 events"
    kpis = (("7", "이벤트"), ("4", "행동"), ("2", "침묵"), ("1", "승인 거절")) if ko else \
           (("7", "events"), ("4", "action"), ("2", "silent"), ("1", "rejected"))
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{BASE_CSS}
.win {{ width:1120px; height:600px; }}
.grid {{ display:flex; gap:10px; flex:1; min-height:0; }}
.col {{ display:flex; flex-direction:column; gap:10px; min-height:0; }}
.term {{ font-size:11px; }}
</style></head><body><div class="win">
<div class="bar"><span class="dot" style="background:#f87171"></span><span class="dot" style="background:#fbbf24"></span><span class="dot" style="background:#34d399"></span><span class="mono">archive-keeper — {esc(t1)}</span><span class="badge">{esc(title)}</span></div>
<div class="grid">
  <div class="col" style="flex:1.18">
    <div class="panel" style="flex:1"><h4>$ python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00</h4><div class="term">{esc(term)}</div></div>
    <div class="panel"><h4>{'실행 순서 — 01번 수정 견적 (도구 12회)' if ko else 'Tool order — run 01 revised quote (12 calls)'}</h4><div class="body">{pill}</div></div>
  </div>
  <div class="col" style="flex:1">
    <div class="panel"><h4>{'결과 요약' if ko else 'Result summary'}</h4><div class="body">
      <div class="kpi">{''.join(f'<div><b>{v}</b><span>{l}</span></div>' for v,l in kpis)}</div>
      <p style="margin:8px 0 4px"><b>evt-1209-001</b> · <span class="pill green">handled</span> {'결재 한도 1,000,000원을 240,000원 초과 · 증액 39.3%' if ko else 'over the 1,000,000 KRW limit by 240,000 · +39.3%'}</p>
      <p style="margin:0;color:#475569">{'근거 R-1001 계약 · R-1003 예산 · R-1004 규정 / 산출물 결재 요청서, 회신 초안 / 발송 보류' if ko else 'Evidence R-1001 contract · R-1003 budget · R-1004 rule / outputs: approval request, reply draft / sending held'}</p>
    </div></div>
    <div class="panel" style="flex:1"><h4>{'산출물 — 결재 요청서 (artifacts/…md)' if ko else 'Output — approval request (artifacts/…md)'}</h4><div class="body md">{esc(doc_excerpt)}</div></div>
  </div>
</div>
</div></body></html>"""


def compare_html(lang: str) -> str:
    ko = lang == "ko"
    b_doc = (CMP / "B_한도300만" / "run" / "drafts" / "발주요청초안_한빛인쇄.md").read_text(encoding="utf-8")
    rows = [
        ("A · 1,000,000", "1,000,000원" if ko else "1,000,000 KRW", "240,000원 초과 · needs_approval" if ko else "240,000 over · needs_approval",
         "artifacts/결재요청_….md"),
        ("B · 3,000,000", "3,000,000원" if ko else "3,000,000 KRW", "한도 내" if ko else "within limit",
         "drafts/발주요청초안_한빛인쇄.md"),
    ]
    trs = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td class='mono'>{d}</td></tr>" for a, b, c, d in rows)
    head = ("프로필", "결재 한도", "check_budget 결과", "산출물") if ko else ("Profile", "Limit", "check_budget result", "Output")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{BASE_CSS}
.win {{ width:1120px; height:420px; }}
</style></head><body><div class="win">
<div class="bar"><span class="mono">archive-keeper — python -m archive_keeper.cli compare</span><span class="badge">{'실제 실행 출력 · 재현 모드(replay)' if ko else 'Actual run output · replay mode'}</span></div>
<div style="display:flex;gap:10px;flex:1;min-height:0">
  <div class="panel" style="flex:1.05"><h4>{'같은 이벤트, 다른 프로필 — compare.json' if ko else 'Same event, two profiles — compare.json'}</h4><div class="body"><table><tr><th>{head[0]}</th><th>{head[1]}</th><th>{head[2]}</th><th>{head[3]}</th></tr>{trs}</table>
  <p style="margin:8px 0 0;color:#475569">{'같은 시나리오·같은 도구·같은 규칙. 분기는 check_budget의 실제 계산 결과로.' if ko else 'Same scenario, tools and rules. The branch comes from the real check_budget result.'}</p></div></div>
  <div class="panel" style="flex:1"><h4>{'B 프로필 산출물 — drafts/발주요청초안_한빛인쇄.md' if ko else 'Profile B output — drafts/발주요청초안_한빛인쇄.md'}</h4><div class="body md">{esc(b_doc)}</div></div>
</div></div></body></html>"""


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    day_stdout = (BUILD / "day-stdout.txt").read_text(encoding="utf-8")
    for lang in ("ko", "en"):
        capture(cover_html(lang, day_stdout), SHOTS / f"cover-{lang}.png", 1120, 600)
        capture(compare_html(lang), SHOTS / f"compare-{lang}.png", 1120, 420)
    print("shots written:", sorted(p.name for p in SHOTS.glob("*.png")))


if __name__ == "__main__":
    main()
