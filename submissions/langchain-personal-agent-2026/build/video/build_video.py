#!/usr/bin/env python3
"""시연 영상(한국어 demo.mp4 · 영어 demo.en.mp4)을 만든다.

    python3 submissions/langchain-personal-agent-2026/build/video/build_video.py [ko|en]

- 나레이션 문장: build/video/narration.json (같은 순서, 같은 문장 수)
- 음성: 제품 speech CLI (/opt/pickle-cli/speech) 로 문장마다 합성 → 앞뒤 무음 제거
- 화면: 실제 실행 출력(records/, outputs/, build/day-stdout.txt)으로 장면을 그려 Playwright 로 캡처
- 자막: 나레이션 문장 그대로. 그림은 PIL 로 합성
- 최종 인코딩: 3분 미만, 1.95MB 이하 (2-pass), 무음 1초 초과 없음 검사
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SUB = Path(__file__).resolve().parents[2]
BUILD = SUB / "build"
DAY = ROOT / "outputs" / "day-2026-12-09"
CMP = ROOT / "outputs" / "profile-compare"
WORK = Path(os.environ.get("VIDEO_WORK", ROOT / ".video-work"))
SPEECH = os.environ.get("SPEECH_CLI", "/opt/pickle-cli/speech")

W, H, FPS = 1280, 720, 10
LIMIT = 1_830_000
AB_KBPS = 32
def _find_font(bold: bool) -> str:
    """자막 글꼴 — 환경변수, 널리 쓰는 경로, fontconfig 순으로 찾는다."""
    env = os.environ.get("SUBTITLE_FONT_BOLD" if bold else "SUBTITLE_FONT")
    cands = [env] if env else []
    cands += ["/workspace/.fonts/NotoSansKR-700.ttf" if bold else "/workspace/.fonts/NotoSansKR-400.ttf",
              "/usr/share/fonts/truetype/noto/NotoSansKR-Bold.otf" if bold else "/usr/share/fonts/truetype/noto/NotoSansKR-Regular.otf"]
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans KR:bold" if bold else "Noto Sans KR"],
                             capture_output=True, text=True).stdout.strip()
        if out:
            cands.append(out)
    except OSError:
        pass
    return next((p for p in cands if p and Path(p).exists()), "")


FONT_BOLD = _find_font(True)
FONT_REG = _find_font(False)

NARR = json.loads((BUILD / "video" / "narration.json").read_text(encoding="utf-8"))
FACTS = json.loads((BUILD / "facts.json").read_text(encoding="utf-8"))
RECS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((SUB / "records").glob("*.json"))}
DAY_STDOUT = (BUILD / "day-stdout.txt").read_text(encoding="utf-8")

SEGMENTS = ["n1", "n2", "n3", "n4", "n5", "n6", "n7", "n8"]
# 구간 안에서 화면이 바뀌는 지점(구간 길이에 대한 비율)
STEP_AT = {
    "n1": [0.0],
    "n2": [0.0],
    "n3": [0.0, 0.42],
    "n4": [0.0, 0.50],
    "n5": [0.0, 0.34, 0.66],
    "n6": [0.0, 0.46],
    "n7": [0.0, 0.48],
    "n8": [0.0],
}
LABEL = {  # 화면 왼쪽 위 작은 표기
    "ko": {"kicker": "기록지기 · 2026 LangChain Personal Agent Hackathon 제출작", "badge": "재현 모드(replay) · 실제 앱 출력 · 라이브 호출 없음"},
    "en": {"kicker": "Archive Keeper · 2026 LangChain Personal Agent Hackathon", "badge": "Replay mode · actual app output · no live call"},
}


def e(x) -> str:
    return html.escape(str(x))


def md_text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 장면 HTML
# ---------------------------------------------------------------------------
CSS = """
* { box-sizing: border-box; }
html, body { margin:0; padding:0; }
body { width:1280px; height:720px; overflow:hidden; background:#eef2f7; color:#0f172a;
       font-family:"Noto Sans KR","Noto Sans CJK KR",sans-serif; }
.stage { position:relative; width:1280px; height:720px; padding:70px 44px 130px; }
.kicker { position:absolute; left:44px; top:22px; font-size:14px; color:#64748b; letter-spacing:.02em; }
.badge { position:absolute; right:44px; top:18px; font-size:15px; font-weight:700; padding:6px 14px;
         border-radius:99px; background:#dbeafe; color:#1e40af; border:1px solid #93c5fd; }
.stage.dark { background:#0b1220; color:#e2e8f0; }
.stage.dark .kicker { color:#64748b; }
h2 { font-size:27px; margin:0 0 14px; letter-spacing:-0.01em; }
.row { display:flex; gap:16px; }
.panel { background:#fff; border:1px solid #cbd5e1; border-radius:12px; overflow:hidden; box-shadow:0 10px 28px rgba(15,23,42,.08); }
.panel > h3 { margin:0; padding:9px 14px; font-size:15px; color:#1e3a8a; background:#f1f5f9; border-bottom:1px solid #e2e8f0; }
.panel .in { padding:12px 14px; font-size:15px; line-height:1.55; }
.mono { font-family:"Noto Sans Mono CJK KR","Liberation Mono",monospace; }
.term { background:#0b1220; color:#e2e8f0; padding:14px 16px; font-family:"Noto Sans Mono CJK KR",monospace;
        font-size:14px; line-height:1.62; white-space:pre-wrap; }
.term .cmd { color:#93c5fd; }
table { width:100%; border-collapse:collapse; font-size:14px; line-height:1.45; }
th { text-align:left; background:#eff6ff; color:#1e3a8a; padding:6px 8px; border-bottom:1.5px solid #93c5fd; }
td { padding:6px 8px; border-bottom:1px solid #e2e8f0; vertical-align:top; }
.pill { display:inline-block; padding:1px 8px; border-radius:99px; font-size:12.5px; font-weight:700; margin:0 3px 4px 0;
        font-family:"Noto Sans Mono CJK KR",monospace; background:#f1f5f9; border:1px solid #cbd5e1; }
.pill.blue { background:#dbeafe; border-color:#93c5fd; color:#1e40af; }
.pill.green { background:#dcfce7; border-color:#86efac; color:#166534; }
.pill.amber { background:#fef3c7; border-color:#fcd34d; color:#92400e; }
.pill.red { background:#fee2e2; border-color:#fca5a5; color:#991b1b; }
.kpi { display:flex; gap:10px; }
.kpi div { flex:1; border:1px solid #e2e8f0; border-radius:10px; padding:8px 10px; text-align:center; background:#f8fafc; }
.kpi b { display:block; font-size:26px; color:#1e40af; line-height:1.15; }
.kpi span { font-size:12.5px; color:#64748b; }
.callout { background:#fffbeb; border:1px solid #fcd34d; border-radius:10px; padding:9px 13px; font-size:14.5px; color:#78350f; }
.callout.blue { background:#eff6ff; border-color:#bfdbfe; color:#1e3a8a; }
.callout.green { background:#f0fdf4; border-color:#86efac; color:#166534; }
.small { font-size:13px; color:#64748b; }
pre.md { margin:0; font-family:"Noto Sans KR"; font-size:13.5px; line-height:1.55; white-space:pre-wrap; }
.title-wrap { padding-top:120px; }
.title-wrap h1 { font-size:110px; line-height:1.05; margin:0 0 22px; letter-spacing:-0.03em; color:#f8fafc; }
.title-wrap .sub { font-size:29px; line-height:1.5; color:#cbd5e1; margin-bottom:46px; }
.title-wrap .meta { font-size:18px; color:#64748b; line-height:1.7; }
.gate { border:2px solid #d97706; background:#fffbeb; border-radius:12px; padding:12px 14px; }
.gate h3 { margin:0 0 8px; font-size:16px; color:#92400e; }
.arrow { text-align:center; font-size:22px; color:#64748b; margin:2px 0; }
"""


def chrome(lang: str, inner: str, dark: bool = False, badge: bool = True) -> str:
    lb = LABEL[lang]
    b = f'<div class="badge">{e(lb["badge"])}</div>' if badge else ""
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body><div class="stage{" dark" if dark else ""}"><div class="kicker">{e(lb["kicker"])}</div>{b}{inner}</div></body></html>')


def scene_n1(lang: str, step: int) -> str:
    ko = lang == "ko"
    if ko:
        h = ('<div class="title-wrap"><h1>기록지기</h1>'
             '<div class="sub">기록관리 담당자의 하루를 대신 읽고,<br>근거를 붙여 다음 단계까지 준비하는 개인 에이전트</div>'
             '<div class="meta">LangChain Deep Agents · LangSmith · Python<br>팀 창기창기 · github.com/changgi/archive-keeper</div></div>')
    else:
        h = ('<div class="title-wrap"><h1>Archive Keeper</h1>'
             '<div class="sub">It reads a records officer\'s day and prepares the next step,<br>with the evidence attached</div>'
             '<div class="meta">LangChain Deep Agents · LangSmith · Python<br>Team ChanggiChanggi · github.com/changgi/archive-keeper</div></div>')
    return chrome(lang, h, dark=True, badge=False)


def _diagram(lang: str) -> str:
    sys.path.insert(0, str(BUILD))
    from diagrams import structure_svg
    svg = structure_svg(lang, compact=True)
    return svg.replace('<svg ', '<svg style="width:1040px;height:auto;display:block;margin:0 auto;" ', 1)


def scene_n2(lang: str, step: int) -> str:
    ko = lang == "ko"
    title = "서비스 구성" if ko else "Service architecture"
    return chrome(lang, f'<h2>{e(title)}</h2><div style="margin-top:2px">{_diagram(lang)}</div>')


def scene_n3(lang: str, step: int) -> str:
    ko = lang == "ko"
    lines = [l for l in DAY_STDOUT.splitlines() if l.strip()]
    cmd = "$ python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00"
    term = e(cmd) + "\n" + e("\n".join(lines))
    day = FACTS["day"]
    acts = {"handled": ("행동", "Action", "green"), "silent": ("침묵", "Silent", ""), "rejected": ("승인 거절", "Rejected", "amber")}
    res_short_ko = {
        "01-act": "결재 요청서 · 회신 초안 (발송 보류)",
        "02-silent": "같은 스레드·같은 지문 — 이유만 기록",
        "03-act": "확정 공지 대조 · 일정표 · ICS · [확인 필요]",
        "04-act": "자격·마감 필터 → 1건 체크리스트",
        "05-act": "승인 후 회신 발송 1통",
        "06-rejected": "승인 거절 → 발송 안 함 · 결재 요청서",
        "07-silent": "새 정보 없음 — 개입 안 함",
    }
    res_short_en = {
        "01-act": "Approval request, reply draft (sending held)",
        "02-silent": "Same thread, same fingerprint — reason only",
        "03-act": "Checked notice · schedule · ICS · to confirm",
        "04-act": "Eligibility filter → 1 checklist",
        "05-act": "Sent once after approval",
        "06-rejected": "Rejected → not sent · approval request",
        "07-silent": "Nothing new — no action",
    }
    rows = []
    for r in day:
        a = acts[r["action"]]
        rows.append(f'<tr><td><b>{r["id"][:2]}</b></td><td>{e(a[0 if ko else 1])}</td>'
                    f'<td>{e((res_short_ko if ko else res_short_en)[r["id"]])}</td></tr>')
    extra = ""
    if step >= 1:
        extra = (f'<div class="callout green" style="margin-top:12px">{"침묵 2건, 승인 거절 1건. 모두 이유와 함께 기록되었습니다." if ko else "2 silent, 1 rejected. Each has a recorded reason."}</div>')
    h = (f'<div class="row"><div class="panel" style="flex:1.25"><h3>{"실제 실행 출력 — 하루 재생 (replay)" if ko else "Actual output — day replay (replay)"}</h3>'
         f'<div class="term">{term}</div></div>'
         f'<div class="panel" style="flex:1"><h3>{"일곱 건의 판단" if ko else "Seven decisions"}</h3><div class="in">'
         f'<table><tr><th>#</th><th>{"판단" if ko else "Decision"}</th><th>{"결과" if ko else "Result"}</th></tr>{"".join(rows)}</table>{extra}</div></div></div>')
    return chrome(lang, h)


def scene_n4(lang: str, step: int) -> str:
    ko = lang == "ko"
    r06 = RECS["06-rejected"]
    r05 = RECS["05-act"]
    seq06 = " → ".join(r06["trace"]["summary"]["tool_calls"])
    if step == 0:
        h = (f'<h2>{"승인 관문 — HumanInTheLoop interrupt" if ko else "Approval gate — HumanInTheLoop interrupt"}</h2>'
             f'<div class="row"><div class="gate" style="flex:1.15">'
             f'<h3>{"승인 요청 — send_email" if ko else "Approval request — send_email"}</h3>'
             f'<table>'
             f'<tr><th style="width:120px">{"요청" if ko else "Request"}</th><td>{"한빛시기록관에 회신 메일 발송" if ko else "Send reply mail to Hanbit City Archives"}</td></tr>'
             f'<tr><th>{"받는 사람" if ko else "To"}</th><td class="mono">support@hanbitcity.example</td></tr>'
             f'<tr><th>{"제목" if ko else "Subject"}</th><td>{"[회신] 교육 운영 자료 협조 요청 건" if ko else "[Reply] Request for training material"}</td></tr>'
             f'<tr><th>{"결정" if ko else "Decision"}</th><td><span class="pill red">reject</span><br>{"대외 발송은 부서장 결재 후. 만족도 조사 원자료의 개인정보 포함 여부를 먼저 확인해야 합니다." if ko else "External mail after director approval. Check whether the survey data contains personal information first."}</td></tr>'
             f'<tr><th>{"결과" if ko else "Result"}</th><td><b>{"발송하지 않음" if ko else "Not sent"}</b> — {"대신 결재 요청서와 후속 할 일을 만듭니다." if ko else "an approval request and follow-up are prepared instead."}</td></tr>'
             f'</table></div>'
             f'<div class="panel" style="flex:.9"><h3>{"발송 폴더 확인 — outbox" if ko else "Outbox check"}</h3><div class="in">'
             f'<div style="margin-bottom:10px"><b>05-evt-1209-005</b> <span class="pill green">approve</span><br>'
             f'<span class="mono" style="font-size:13px">outbox/075819_edu_hanbitedu_example.eml</span></div>'
             f'<div><b>06-evt-1209-006</b> <span class="pill red">reject</span><br>'
             f'<span class="mono" style="font-size:13px">outbox/ {"(비어 있음)" if ko else "(empty)"}</span></div>'
             f'<div class="callout blue" style="margin-top:14px">{"승인한 05번 건만 발송본이 생겼고, 거절한 06번 건은 보내지 않았습니다." if ko else "Only the approved run 05 produced a sent copy; the rejected run 06 sent nothing."}</div>'
             f'</div></div></div>')
        return chrome(lang, h)
    # step 1: trace
    marks = r06["trace"]["marks"]
    dec = next((m for m in marks if m.get("kind") == "approval_decision"), {})
    rec_lines = [
        "## 실행 기록 — evt-1209-006",
        "mode: replay · model: replay-scripted",
        "## 도구 호출 (6회)",
        seq06,
        "## 승인·중단",
        f"approval_request  →  send_email  →  to: support@hanbitcity.example",
        f"approval_decision →  reject",
        f"final             →  action: rejected",
    ]
    h = (f'<h2>{"실행 기록에 남는 것 — trace.json · trace.md" if ko else "What the run record keeps — trace.json · trace.md"}</h2>'
         f'<div class="row"><div class="panel" style="flex:1.3"><h3>outputs/day-2026-12-09/06-evt-1209-006/trace.md</h3>'
         f'<div class="term" style="font-size:14.5px">{e(chr(10).join(rec_lines))}</div></div>'
         f'<div class="panel" style="flex:1"><h3>{"기록 형식" if ko else "Record format"}</h3><div class="in">'
         f'<p><b>trace.json</b> — LangSmith run tree {"형식" if ko else "format"}</p>'
         f'<p class="mono" style="font-size:12.5px">id · parent_id · run_type · name · inputs · outputs · start_time · end_time · status</p>'
         f'<p><b>marks</b> — input · approval_request · approval_decision · final</p>'
         f'<p><b>ledger.json</b> — {"스레드 상태 · 지문 · 결정 · 승인 · 발송 이력" if ko else "thread state · fingerprint · decisions · approvals · sends"}</p>'
         f'<div class="callout" style="margin-top:8px">{"모든 실행이 같은 형식이라, 심사자는 근거와 도구 호출, 하지 않은 일까지 따라갈 수 있습니다." if ko else "Every run uses the same format, so a reviewer can follow the evidence, the tool calls and what was not done."}</div>'
         f'</div></div></div>')
    return chrome(lang, h)


def scene_n5(lang: str, step: int) -> str:
    ko = lang == "ko"
    r01 = RECS["01-act"]
    ev = r01["event"]
    tools = r01["trace"]["summary"]["tool_calls"]
    doc = md_text(DAY / "01-evt-1209-001" / "artifacts" /
                  "결재요청_교육_교재_인쇄_계약금액_변경_890_000원_1_240_000원_.md")
    left = (f'<div class="panel" style="flex:1"><h3>{"도착한 메일 — evt-1209-001" if ko else "Arrived — evt-1209-001"}</h3>'
            f'<div class="in"><div class="small">{e(ev["sender"])}<br><b>{e(ev["subject"])}</b></div><hr style="border:none;border-top:1px solid #e2e8f0;margin:8px 0">'
            f'<pre class="md">{e(ev["body"])}</pre></div></div>')
    if step == 0:
        right = (f'<div class="panel" style="flex:1"><h3>{"도구 호출 — 원문 확인" if ko else "Tool calls — read the event"}</h3><div class="in">'
                 + "".join(f'<span class="pill blue">{e(t)}</span>' for t in tools[:4])
                 + f'<p style="margin-top:12px">{"에이전트가 할 일 목록을 만들고, 프로필과 이벤트 원문을 읽고, 중복·중요도를 확인합니다." if ko else "The agent writes its to-do list, reads the profile and the event, then checks whether the item is new or material."}</p>'
                 + f'<div class="callout blue">{"모든 호출의 입력과 결과는 trace.json 에 남습니다." if ko else "Inputs and results of every call are kept in trace.json."}</div></div></div>')
        return chrome(lang, f'<h2>{"수정 견적 한 건 — 원문 확인" if ko else "One revised quote — read the event"}</h2><div class="row">{left}{right}</div>')
    if step == 1:
        right = (f'<div class="panel" style="flex:1"><h3>{"근거 조회와 계산 — check_budget" if ko else "Evidence and calculation — check_budget"}</h3><div class="in">'
                 + "".join(f'<span class="pill{" blue" if t in ("search_archive","check_budget") else ""}">{e(t)}</span>' for t in tools[4:10])
                 + '<table><tr><th>근거</th><th>내용</th></tr>'
                 + '<tr><td>R-1001 계약</td><td>890,000원 · 납품 2026-12-16</td></tr>'
                 + '<tr><td>R-1003 예산</td><td>편성 1,000,000원 · 잔액 110,000원</td></tr>'
                 + '<tr><td>R-1004 규정</td><td>변경 10% 초과 또는 100만원 초과 시 재결재</td></tr></table>'
                 + f'<div class="kpi" style="margin-top:12px"><div><b>1,000,000</b><span>{"결재 한도" if ko else "approval limit"}</span></div>'
                 f'<div><b>240,000</b><span>{"한도 초과" if ko else "over limit"}</span></div><div><b>39.3%</b><span>{"증액 비율" if ko else "increase"}</span></div></div>'
                 + '</div></div>')
        return chrome(lang, f'<h2>{"수정 견적 한 건 — 근거와 계산" if ko else "One revised quote — evidence and calculation"}</h2><div class="row">{left}{right}</div>')
    # step 2: outputs
    excerpt = "\n".join(doc.splitlines()[:9])
    right = (f'<div class="panel" style="flex:1"><h3>{"산출물 — 결재 요청서 · 회신 초안 · 발송 보류" if ko else "Outputs — approval request, reply draft, sending held"}</h3><div class="in">'
             + "".join(f'<span class="pill green">{e(t)}</span>' for t in tools[9:])
             + f'<pre class="md" style="margin-top:8px;font-size:12.5px">{e(excerpt)}</pre>'
             + f'<div class="callout" style="margin-top:6px">{"예산 재배정 항목은 [확인 필요] 로 남겼고, 외부 발송은 하지 않았습니다." if ko else "The budget reallocation is left as to be confirmed; nothing was sent."}</div>'
             + '</div></div>')
    return chrome(lang, f'<h2>{"수정 견적 한 건 — 다음 단계까지 준비" if ko else "One revised quote — prepared to the next step"}</h2><div class="row">{left}{right}</div>')


def scene_n6(lang: str, step: int) -> str:
    ko = lang == "ko"
    r03 = RECS["03-act"]
    ev = r03["event"]
    r1006 = json.loads((ROOT / "data" / "records" / "R-1006.json").read_text(encoding="utf-8"))
    sched = md_text(DAY / "03-evt-1209-003" / "artifacts" / "일정변경점_20261211_교육운영회의.md")
    left = (f'<div class="panel" style="flex:1"><h3>{"전달 메시지 — evt-1209-003" if ko else "Forwarded message — evt-1209-003"}</h3>'
            f'<div class="in"><div class="small">{e(ev["sender"])} · {e(ev["subject"])}</div><hr style="border:none;border-top:1px solid #e2e8f0;margin:8px 0">'
            f'<pre class="md">{e(ev["body"])}</pre></div></div>')
    if step == 0:
        right = (f'<div class="panel" style="flex:1"><h3>{"확정 공지 — R-1006 (2026-12-09 08:40)" if ko else "Confirmed notice — R-1006 (9 Dec 2026, 08:40)"}</h3>'
                 f'<div class="in"><pre class="md">{e(r1006["content"])}</pre>'
                 f'<div class="callout blue" style="margin-top:8px">{"전달 메시지의 «15시» 변경설은 공지에 없습니다." if ko else "The “15:00” change mentioned in the message is not in the notice."}</div></div></div>')
        return chrome(lang, f'<h2>{"정정 — 전달 메시지를 확정 공지와 대조" if ko else "Correction — check the message against the confirmed notice"}</h2><div class="row">{left}{right}</div>')
    table_part = sched[sched.find("| 항목"):sched.find("근거")].strip()
    rows = [r for r in table_part.splitlines() if r.strip()]
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], cells[1:]
    tbl = "<table><tr>" + "".join(f"<th>{e(c)}</th>" for c in head) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{e(c)}</td>" for c in row) + "</tr>" for row in body) + "</table>"
    right = (f'<div class="panel" style="flex:1"><h3>{"산출물 — 일정 변경점 (artifacts/일정변경점_….md)" if ko else "Output — schedule change note (artifacts/…md)"}</h3>'
             f'<div class="in">{tbl}'
             f'<div class="callout" style="margin-top:10px">[확인 필요: {"시각 변경 여부, 교육운영팀 이지훈 주무관에게 확인" if ko else "time change, ask the training team"}]</div>'
             f'<p class="small" style="margin-top:8px">{"근거: 확정 공지 R-1006 · 기존 공지 R-1005 · 전달 메시지 evt-1209-003" if ko else "Evidence: confirmed notice R-1006 · earlier notice R-1005 · message evt-1209-003"}</p>'
             f'</div></div>')
    return chrome(lang, f'<h2>{"정정 — 공지에 있는 것만 바꾸고, 없는 것은 확인 필요" if ko else "Correction — change only what the notice confirms; leave the rest to confirm"}</h2><div class="row">{left}{right}</div>')


def scene_n7(lang: str, step: int) -> str:
    ko = lang == "ko"
    b_doc = md_text(CMP / "B_한도300만" / "run" / "drafts" / "발주요청초안_한빛인쇄.md")
    rows = [
        ("A · 1,000,000", "240,000원 초과 · needs_approval" if ko else "240,000 over · needs_approval",
         "artifacts/결재요청_….md", "결재 요청서" if ko else "Approval request"),
        ("B · 3,000,000", "한도 내" if ko else "within limit",
         "drafts/발주요청초안_한빛인쇄.md", "발주 요청 초안" if ko else "Purchase order draft"),
    ]
    trs = "".join(f'<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td class="mono" style="font-size:12.5px">{d}</td></tr>' for a, b, c, d in rows)
    left = (f'<div class="panel" style="flex:1.15"><h3>{"같은 이벤트, 다른 프로필 — compare.json" if ko else "Same event, two profiles — compare.json"}</h3>'
            f'<div class="in"><table><tr><th>{"프로필" if ko else "Profile"}</th><th>check_budget</th><th>{"행동" if ko else "Action"}</th><th>{"산출물" if ko else "Output"}</th></tr>{trs}</table>'
            f'<p class="small" style="margin-top:10px">{"같은 시나리오·같은 도구·같은 규칙. 분기는 check_budget의 실제 계산 결과로 일어납니다." if ko else "Same scenario, tools and rules. The branch comes from the real check_budget result."}</p></div></div>')
    if step == 0:
        right = (f'<div class="panel" style="flex:1"><h3>{"개인화의 단일 출처 — data/profile.yaml" if ko else "Single source — data/profile.yaml"}</h3><div class="in">'
                 f'<p><b>approval_limit_krw</b><br>A: 1,000,000 → B: 3,000,000</p>'
                 f'<p><b>deadline_lead_days</b> 7 · <b>eligibility</b> {"공공기관 재직자, 기록물관리 전문요원" if ko else "public-sector staff, records specialist"}</p>'
                 f'<p><b>tone</b> {"간결한 공문체, 존댓말, 근거 각주" if ko else "concise official style, polite, cited"}</p>'
                 f'<div class="callout blue">{"프로필 값 하나를 바꾸면 같은 견적에도 다른 산출물이 나옵니다." if ko else "Change one profile value and the same quote produces a different output."}</div>'
                 f'</div></div>')
        return chrome(lang, f'<h2>{"개인화 — 같은 사건, 다른 설정, 다른 행동" if ko else "Personalisation — same event, different setting, different action"}</h2><div class="row">{left}{right}</div>')
    right = (f'<div class="panel" style="flex:1"><h3>{"B 프로필 산출물 — 발주 요청 초안" if ko else "Profile B output — purchase order draft"}</h3>'
             f'<div class="in"><pre class="md">{e(b_doc)}</pre></div></div>')
    return chrome(lang, f'<h2>{"개인화 — 같은 사건, 다른 설정, 다른 행동" if ko else "Personalisation — same event, different setting, different action"}</h2><div class="row">{left}{right}</div>')


def scene_n8(lang: str, step: int) -> str:
    ko = lang == "ko"
    bullets = (
        ["기록관리 담당자의 하루를 대신 읽고, 근거를 붙여 다음 단계까지 준비",
         "원문 조회 · 규칙 계산 · 승인 관문 · 모든 판단은 실행 기록",
         "LangChain Deep Agents · LangSmith · Python",
         "github.com/changgi/archive-keeper · 팀 창기창기"]
        if ko else
        ["Reads a records officer's day and prepares the next step with evidence",
         "Source lookup · rule calculation · approval gate · every decision recorded",
         "LangChain Deep Agents · LangSmith · Python",
         "github.com/changgi/archive-keeper · Team ChanggiChanggi"]
    )
    lis = "".join(f'<div style="font-size:25px;line-height:1.55;margin-bottom:14px;color:#e2e8f0">— {e(b)}</div>' for b in bullets)
    h = (f'<div class="title-wrap" style="padding-top:70px"><h1 style="font-size:78px">{"기록지기" if ko else "Archive Keeper"}</h1>'
         f'<div style="margin-top:22px">{lis}</div></div>')
    return chrome(lang, h, dark=True, badge=False)


SCENES = {"n1": scene_n1, "n2": scene_n2, "n3": scene_n3, "n4": scene_n4, "n5": scene_n5, "n6": scene_n6, "n7": scene_n7, "n8": scene_n8}


# ---------------------------------------------------------------------------
# 렌더·합성
# ---------------------------------------------------------------------------
def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def dur_of(path: Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(r.stdout.strip())


def render_shots(lang: str, work: Path) -> dict:
    from playwright.sync_api import sync_playwright
    shots = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for seg in SEGMENTS:
            for i in range(len(STEP_AT[seg])):
                html_text = SCENES[seg](lang, i)
                hp = work / f"{lang}-{seg}-{i}.html"
                hp.write_text(html_text, encoding="utf-8")
                pg.goto(hp.as_uri())
                pg.wait_for_timeout(200)
                out = work / f"{lang}-{seg}-{i}.png"
                pg.screenshot(path=str(out))
                # 넘침 점검: stage 의 scrollHeight
                over = pg.evaluate("() => { const s=document.querySelector('.stage'); return s.scrollHeight - 720; }")
                if over and over > 2:
                    print(f"OVERFLOW {lang} {seg} step {i}: {over}px", file=sys.stderr)
                shots[(seg, i)] = out
        b.close()
    return shots


def synth_sentence(text: str, voice: str, out: Path, tempo: float = 1.0) -> None:
    key = hashlib.sha1(f"{voice}|{tempo}|{text}".encode()).hexdigest()[:12]
    mp3 = out.parent / f"raw-{key}.mp3"
    wav = out.parent / f"trim-{key}.wav"
    if not wav.exists():
        r = run([SPEECH, text, "--voice", voice, "--out", str(mp3)], timeout=180)
        if r.returncode != 0 or not mp3.exists():
            raise RuntimeError(f"speech failed: {r.stdout[-300:]} {r.stderr[-300:]}")
        af = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
              "silenceremove=start_periods=1:start_threshold=-45dB,areverse,")
        if abs(tempo - 1.0) > 1e-3:
            af += f"atempo={tempo},"
        af += "aresample=24000"
        r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-af", af,
                 "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-300:])
        mp3.unlink(missing_ok=True)
    shutil.copy(wav, out)


def build_timeline(lang: str, work: Path) -> dict:
    spec = NARR[lang]
    voice = spec["voice"]
    tempo = float(spec.get("tempo", 1.0))
    tdir = work / "tts"
    tdir.mkdir(parents=True, exist_ok=True)
    gap_s, gap_seg = 0.24, 0.45
    t = 0.0
    segs = []
    timeline = []  # (start, end, text, seg)
    for si, seg in enumerate(SEGMENTS):
        sents = spec[seg]
        seg_start = t
        items = []
        for i, text in enumerate(sents):
            wp = tdir / f"{lang}-{seg}-{i}-{hashlib.sha1(f'{tempo}|{text}'.encode()).hexdigest()[:8]}.wav"
            if not wp.exists():
                synth_sentence(text, voice, wp, tempo)
            d = dur_of(wp)
            items.append({"text": text, "file": str(wp), "start": t, "end": t + d, "dur": d})
            t += d + (gap_s if i < len(sents) - 1 else 0.0)
        seg_end = t
        segs.append({"id": seg, "start": seg_start, "end": seg_end, "sentences": items})
        for it in items:
            timeline.append((it["start"], it["end"], it["text"], seg))
        t = seg_end + (gap_seg if si < len(SEGMENTS) - 1 else 0.0)
    return {"lang": lang, "voice": voice, "duration": round(t, 3), "segments": segs, "timeline": timeline}


def assemble_audio(tl: dict, work: Path) -> Path:
    SR = 24000
    total = int(round((tl["duration"] + 0.3) * SR))
    buf = bytearray(total * 2)
    for seg in tl["segments"]:
        for s in seg["sentences"]:
            data = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", s["file"], "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                                  capture_output=True).stdout
            off = int(round(s["start"] * SR)) * 2
            buf[off:off + len(data)] = data
    out = work / f"{tl['lang']}-narration.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(bytes(buf))
    tl["duration"] = round(total / SR, 3)
    return out


def wrap_text(d, text, font, maxw):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        n = (cur + " " + w).strip()
        if d.textlength(n, font=font) <= maxw:
            cur = n
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def compose_frames(lang: str, tl: dict, shots: dict, work: Path, audio: Path) -> Path:
    from PIL import Image, ImageDraw, ImageFont
    fonts = {s: ImageFont.truetype(FONT_BOLD, s) for s in (26, 27, 28, 29)}
    font = fonts[29 if lang == "ko" else 27]
    fps = FPS
    dur = tl["duration"]
    nframes = int(dur * fps) + 1
    # each segment's steps
    seg_steps = {}
    for seg in tl["segments"]:
        sid = seg["id"]
        fr = STEP_AT[sid]
        sd = seg["end"] - seg["start"]
        seg_steps[sid] = [(seg["start"] + f * sd, i) for i, f in enumerate(fr)]
    # subtitle intervals (sentence itself; visible until next sentence starts or +0.25s)
    subs = []
    for idx, (st, en, text, seg) in enumerate(tl["timeline"]):
        nxt = tl["timeline"][idx + 1][0] if idx + 1 < len(tl["timeline"]) else dur + 1
        subs.append((max(0.0, st - 0.05), min(en + 0.22, nxt - 0.06), text))

    # pre-compose each unique (shot, subtitle) pair
    base_cache = {}
    frame_cache = {}
    mid = work / f"{lang}-mid.mp4"
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
        "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", str(mid)
    ], stdin=subprocess.PIPE)
    saved_frames = []
    for i in range(nframes):
        t = i / fps
        seg_id = None
        for seg in tl["segments"]:
            if seg["start"] - 0.001 <= t <= seg["end"] + 0.65:
                seg_id = seg["id"]
        # choose last segment that has started
        active = None
        for seg in tl["segments"]:
            if t >= seg["start"] - 0.001:
                active = seg["id"]
        step_i = 0
        if active:
            for ts, si in seg_steps[active]:
                if t >= ts - 0.001:
                    step_i = si
        shot = shots[(active or "n1", step_i)]
        sub = None
        for a, b, text in subs:
            if a <= t < b:
                sub = text
                break
        key = (shot, sub)
        if key not in frame_cache:
            if shot not in base_cache:
                base_cache[shot] = Image.open(shot).convert("RGB")
            im = base_cache[shot].copy()
            if sub:
                d = ImageDraw.Draw(im, "RGBA")
                lines = wrap_text(d, sub, font, maxw=1130)
                if len(lines) > 2:  # 3줄이면 가운데서 나눔
                    k = (len(lines) + 1) // 2
                    lines = [" ".join(lines[:k]), " ".join(lines[k:])]
                lh = 39 if lang == "ko" else 36
                tw = max(d.textlength(x, font=font) for x in lines)
                bw, bh = tw + 44, lh * len(lines) + 20
                bx, by = (W - bw) / 2, H - 16 - bh
                d.rounded_rectangle((bx, by, bx + bw, by + bh), 14, fill=(15, 23, 42, 232))
                for n, x in enumerate(lines):
                    d.text((W / 2, by + 10 + lh * n + lh / 2), x, font=font, fill=(255, 255, 255, 255), anchor="mm")
            frame_cache[key] = im.tobytes()
        ff.stdin.write(frame_cache[key])
        if abs(t - round(t)) < 1e-6 and int(round(t)) % 12 == 0 and len(saved_frames) < 16:
            saved_frames.append((t, active or "n1", sub))
    ff.stdin.close()
    ff.wait()
    # contact sheet from composed frames
    from PIL import Image as I2
    cols = 4
    thumbs = []
    for (t, seg, sub) in saved_frames[:12]:
        # regenerate the composed image for the sample time
        shot = shots[(seg, next((si for ts, si in reversed(seg_steps[seg]) if t >= ts - 0.001), 0))] if seg in seg_steps else shots[("n1", 0)]
        im = I2.open(shot).convert("RGB").resize((480, 270))
        thumbs.append(im)
    if thumbs:
        rows = (len(thumbs) + cols - 1) // cols
        sheet = I2.new("RGB", (480 * cols, 270 * rows), "white")
        for n, im in enumerate(thumbs):
            sheet.paste(im, ((n % cols) * 480, (n // cols) * 270))
        sheet.save(work / f"{lang}-sheet.jpg", quality=82)
    return mid


def finalize(lang: str, mid: Path, audio: Path, dur: float, out: Path) -> dict:
    # 두 패스 인코딩이 목표보다 조금 넘게 쓰는 것을 감안해 여유를 둔다
    vb = int((LIMIT * 8 / dur - AB_KBPS * 1000 - 2500) / 1000) - 16
    vid = mid.parent / f"{lang}-vid.mp4"
    for p in (1, 2):
        args = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mid), "-r", "5",
                "-vf", "scale=1152:648:flags=lanczos", "-c:v", "libx264", "-preset", "veryslow",
                "-x264-params", "keyint=900:rc-lookahead=250:aq-mode=3", "-b:v", f"{vb}k",
                "-pass", str(p), "-passlogfile", str(mid.parent / f"{lang}-2pass"), "-an", "-pix_fmt", "yuv420p"]
        if p == 1:
            args += ["-f", "null", "/dev/null"]
        else:
            args += ["-movflags", "+faststart", str(vid)]
        r = run(args)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-500:])
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-i", str(audio), "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-b:a", f"{AB_KBPS}k", "-ac", "1", "-ar", "24000", "-t", f"{dur:.3f}",
             "-movflags", "+faststart", str(out)])
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-500:])
    size = out.stat().st_size
    # silencedetect
    r = run(["ffmpeg", "-hide_banner", "-i", str(out), "-af", "silencedetect=noise=-38dB:d=1.0", "-f", "null", "-"])
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-500:])
    sil = [(float(a), float(b)) for a, b in zip(re.findall(r"silence_start: ([\d.]+)", r.stderr),
                                                 re.findall(r"silence_duration: ([\d.]+)", r.stderr))]
    info = {"lang": lang, "file": str(out), "duration_s": round(dur_of(out), 1), "bytes": size,
            "video_kbps": vb, "audio_kbps": AB_KBPS, "silences_1s": sil}
    return info


def main() -> None:
    langs = sys.argv[1:] or ["ko", "en"]
    WORK.mkdir(parents=True, exist_ok=True)
    results = {}
    for lang in langs:
        work = WORK / lang
        work.mkdir(parents=True, exist_ok=True)
        tl = build_timeline(lang, work)
        audio = assemble_audio(tl, work)
        shots = render_shots(lang, work)
        # 샷은 타임라인 뒤에 찍어도 되지만, 합성 전에 필요
        mid = compose_frames(lang, tl, shots, work, audio)
        out = SUB / ("demo.mp4" if lang == "ko" else "demo.en.mp4")
        info = finalize(lang, mid, audio, tl["duration"], out)
        info["sentences"] = sum(len(s["sentences"]) for s in tl["segments"])
        info["segments"] = {s["id"]: round(s["end"] - s["start"], 1) for s in tl["segments"]}
        results[lang] = info
        (BUILD / "video" / f"timings-{lang}.json").write_text(
            json.dumps({"voice": tl["voice"], "duration": tl["duration"],
                        "segments": [{"id": s["id"], "start": round(s["start"], 2), "end": round(s["end"], 2),
                                      "sentences": [{"start": round(x["start"], 2), "end": round(x["end"], 2), "text": x["text"]}
                                                    for x in s["sentences"]]} for s in tl["segments"]]},
                       ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
