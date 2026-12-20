#!/usr/bin/env python3
"""설명서(한국어·영어, 10쪽)를 만든다.

    python3 submissions/langchain-personal-agent-2026/build/description.py

- 숫자는 build/facts.json, records/, outputs/, docs/claims.json, docs/retracted.json 에서 읽는다.
- 각 쪽은 제목 + 문단 + 표·그림·목록이다.
- 결과: description.pdf, description.en.pdf, build/shots/desc-*.png(쪽 그림), build/shots/cover-*.png
"""

from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

from diagrams import structure_svg

ROOT = Path(__file__).resolve().parents[3]
SUB = Path(__file__).resolve().parents[1]
BUILD = SUB / "build"
SHOTS = BUILD / "shots"
DAY = ROOT / "outputs" / "day-2026-12-09"
CMP = ROOT / "outputs" / "profile-compare"

F = json.loads((BUILD / "facts.json").read_text(encoding="utf-8"))
CLAIMS = F["claims"]
RETRACTED = F["retracted"]["retracted"]
DAYROWS = F["day"]
TOT = F["totals"]
REC_DIR = SUB / "records"


def rec(rid: str) -> dict:
    return json.loads((REC_DIR / f"{rid}.json").read_text(encoding="utf-8"))


def grades() -> dict:
    """docs/fact-label.md 표의 등급 열을 순서대로 읽는다."""
    md = (ROOT / "docs" / "fact-label.md").read_text(encoding="utf-8")
    out = {}
    for line in md.splitlines():
        if line.startswith("| ") and line.count("|") >= 5:
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) >= 4 and re.match(r"^[A-E]$", cols[2]):
                out[len(out) + 1] = cols[2]
    return out


GR = grades()


def e(x) -> str:
    return escape(str(x))


def table(headers: list[str], rows: list[list[str]], cls: str = "") -> str:
    h = "".join(f"<th>{c}</th>" for c in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>'


def kv_table(rows: list[tuple[str, str]]) -> str:
    return table(["항목", "내용"], [[f"<b>{k}</b>", v] for k, v in rows], "kv")


def chip(label: str, tone: str = "") -> str:
    return f'<span class="chip {tone}">{label}</span>'


CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: "Noto Sans KR", "Noto Sans CJK KR", "Liberation Sans", sans-serif; color: #1e293b;
       font-size: 12px; line-height: 1.54; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { width: 794px; height: 1123px; padding: 42px 54px 46px; position: relative; overflow: hidden;
        page-break-after: always; background: #ffffff; }
body.en { font-size: 11.2px; line-height: 1.48; }
.page:last-child { page-break-after: auto; }
.kicker { font-size: 11.5px; letter-spacing: .06em; color: #2563eb; font-weight: 700; margin-bottom: 4px; }
h1.title { font-size: 25.5px; line-height: 1.22; margin: 0 0 7px; color: #0f172a; letter-spacing: -0.01em; }
.lede { font-size: 12.5px; color: #334155; margin: 0 0 10px; }
h2 { font-size: 14.2px; margin: 13px 0 5px; color: #0f172a; border-left: 4px solid #2563eb; padding-left: 8px; }
h3 { font-size: 12.2px; margin: 9px 0 3px; color: #1e3a8a; }
p { margin: 0 0 7px; }
ul, ol { margin: 3px 0 6px; padding-left: 19px; }
li { margin-bottom: 2px; }
table { width: 100%; border-collapse: collapse; margin: 4px 0 7px; font-size: 10.4px; line-height: 1.44; }
th { background: #eff6ff; color: #1e3a8a; font-weight: 700; text-align: left; padding: 4px 7px; border-bottom: 1.5px solid #93c5fd; }
td { padding: 4px 7px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
tr:nth-child(even) td { background: #f8fafc; }
table.kv td:first-child { width: 100px; }
table.kv td:first-child b { color: #1e3a8a; }
.chip { display: inline-block; padding: 1px 8px; border-radius: 99px; font-size: 10.3px; font-weight: 700;
        background: #dcfce7; color: #166534; white-space: nowrap; }
.chip.warn { background: #fef3c7; color: #92400e; }
.chip.gray { background: #e2e8f0; color: #334155; }
.chip.blue { background: #dbeafe; color: #1e40af; }
.chip.red { background: #fee2e2; color: #991b1b; }
.callout { background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 8px; padding: 7px 11px; margin: 6px 0 7px; }
.callout.blue { background: #eff6ff; border-color: #bfdbfe; }
.callout.amber { background: #fffbeb; border-color: #fde68a; }
.callout .q { font-weight: 700; color: #0f172a; font-size: 12.4px; margin-bottom: 4px; }
.callout p { margin-bottom: 3px; }
pre { background: #0f172a; color: #e2e8f0; border-radius: 8px; padding: 7px 10px; font-size: 9.8px; line-height: 1.48;
      font-family: "Noto Sans Mono CJK KR", "Liberation Mono", monospace; white-space: pre-wrap; margin: 4px 0 7px; }
pre.light { background: #f8fafc; color: #0f172a; border: 1px solid #cbd5e1; }
code { font-family: "Noto Sans Mono CJK KR", "Liberation Mono", monospace; font-size: 10px; background: #f1f5f9; padding: 1px 3px; border-radius: 3px; }
.foot { position: absolute; left: 54px; right: 54px; bottom: 18px; display: flex; justify-content: space-between;
        font-size: 9.2px; color: #94a3b8; border-top: 1px solid #e2e8f0; padding-top: 6px; }
.fig { margin: 4px 0 6px; text-align: center; }
.fig svg, .fig img { width: 100%; height: auto; display: block; }
.fig img { border-radius: 8px; border: 1px solid #cbd5e1; }
.cap { font-size: 10px; color: #64748b; margin-top: 3px; text-align: left; }
.cover h1 { font-size: 46px; margin: 4px 0 6px; color: #0f172a; letter-spacing: -0.02em; }
.cover .sub { font-size: 15px; color: #334155; margin-bottom: 16px; line-height: 1.55; }
.cover .shots { margin: 8px 0 14px; border-radius: 10px; overflow: hidden; border: 1px solid #cbd5e1; }
.cover .shots img { width: 100%; display: block; }
.cover table.kv td:first-child { width: 96px; }
.statement { font-size: 10.6px; color: #64748b; margin-top: 12px; }
.two { display: flex; gap: 14px; }
.two > div { flex: 1; }
.num { font-size: 22px; font-weight: 800; color: #1e40af; line-height: 1.1; }
.stat { display: flex; gap: 8px; margin: 8px 0 10px; }
.stat div { flex: 1; border: 1px solid #cbd5e1; border-radius: 8px; padding: 7px 9px; background: #f8fafc; }
.stat .lb { font-size: 9.8px; color: #64748b; }
.small { font-size: 10.4px; color: #64748b; }
.checks { columns: 2; column-gap: 22px; font-size: 11px; }
.checks div { break-inside: avoid; margin-bottom: 2px; }
.ok { color: #166534; font-weight: 700; }
"""


def foot(lang: str, n: int, total: int = 10) -> str:
    if lang == "ko":
        return (f'<div class="foot"><span>기록지기(창기창기), 2026 LangChain Personal Agent Hackathon 제출작</span>'
                f'<span>{n} / {total}</span></div>')
    return (f'<div class="foot"><span>Archive Keeper (Team ChanggiChanggi), submission to the 2026 LangChain Personal Agent Hackathon</span>'
            f'<span>{n} / {total}</span></div>')


def page(inner: str, lang: str, n: int, cls: str = "") -> str:
    return f'<section class="page {cls}">{inner}{foot(lang, n)}</section>'


# ---------------------------------------------------------------------------
# 데이터에서 문장 조각 만들기
# ---------------------------------------------------------------------------
def day_table(lang: str) -> str:
    ko = lang == "ko"
    acts = {"handled": ("행동", "Action", ""), "silent": ("침묵", "Silent", "gray"), "rejected": ("승인 거절", "Rejected", "warn")}
    res = {
        "01-act": ("결재 요청서와 회신 초안을 만들고 발송은 보류", "Approval request and reply draft; sending held"),
        "02-silent": ("같은 스레드·같은 지문 → 아무 것도 만들지 않고 이유만 기록", "Same thread, same fingerprint: nothing created, reason recorded"),
        "03-act": ("확정 공지 R-1006과 대조해 장소만 변경. 공지에 없는 15시 변경설은 [확인 필요]. 일정표와 ICS", "Checked against confirmed notice R-1006; place changed only. The unconfirmed 15:00 change stays [to confirm]. Schedule and ICS"),
        "04-act": ("자격·마감 필터 → R-1008 1건만 체크리스트, 3건은 이유와 함께 제외", "Eligibility and deadline filter: checklist for R-1008 only; three excluded with reasons"),
        "05-act": ("공공누리 제1유형(R-1010)과 선례(R-1011) 근거로 회신 초안 → 승인 후 발송 1통", "Draft reply citing R-1010 and precedent R-1011; sent once after approval"),
        "06-rejected": ("승인 거절을 반영해 보내지 않고 결재 요청서와 후속 할 일 생성", "Approval rejected: not sent; approval request and follow-up created"),
        "07-silent": ("업무에 필요한 새 정보 없음 → 개입하지 않음", "No new information for the work: no intervention"),
    }
    items = {
        "01-act": ("수정 견적 1,240,000원 (원 계약 890,000원)", "Revised quote 1,240,000 KRW (original 890,000)"),
        "02-silent": ("같은 견적 메일 재전송", "Same quote mail resent"),
        "03-act": ("[전달] 회의 장소·시간 변경", "[Forward] Meeting place and time change"),
        "04-act": ("공모·교육 알림 4건", "Four contest and training notices"),
        "05-act": ("교육원 자료 사용 협조 요청", "Request to use training material"),
        "06-rejected": ("외부기관 자료 제공 협조 요청", "External request for training material"),
        "07-silent": ("월간 뉴스레터", "Monthly newsletter"),
    }
    rows = []
    for r in DAYROWS:
        rid = r["id"]
        a = acts[r["action"]]
        rows.append([
            str(int(rid[:2])),
            e(items[rid][0 if ko else 1]),
            chip(a[0 if ko else 1], a[2]),
            e(res[rid][0 if ko else 1]),
        ])
    head = ["#", "도착한 것", "판단", "결과"] if ko else ["#", "What arrived", "Decision", "Result"]
    return table(head, rows, "day")


def stats_table(lang: str) -> str:
    ko = lang == "ko"
    rows = []
    for r in DAYROWS:
        rows.append([r["id"][:2], str(r["tool_calls"]), str(r["model_calls"]), str(r["interrupts"]),
                     str(len(r["errors"])), e(r["action"])])
    rows.append(["<b>합계</b>" if ko else "<b>Total</b>", f"<b>{TOT['tool_calls']}</b>", f"<b>{TOT['model_calls']}</b>",
                 f"<b>{TOT['interrupts']}</b>", f"<b>{TOT['errors']}</b>",
                 f"<b>{TOT['handled']} / {TOT['silent']} / {TOT['rejected']}</b>"])
    head = (["기록", "도구 호출", "모델 호출", "승인 중단", "오류", "최종 행동"] if ko
            else ["Run", "Tool calls", "Model calls", "Interrupts", "Errors", "Final action"])
    return table(head, rows)


def records_table(lang: str) -> str:
    ko = lang == "ko"
    files = ["01-act", "02-silent", "03-act", "04-act", "05-act", "06-rejected", "07-silent", "b1-act"]
    names_ko = {
        "01-act": "한도 초과 수정 견적", "02-silent": "같은 견적 재전송", "03-act": "회의 장소·시간 변경 전달",
        "04-act": "공모·교육 알림 4건", "05-act": "교육자료 사용 협조 요청", "06-rejected": "외부기관 자료 제공 요청",
        "07-silent": "월간 뉴스레터", "b1-act": "한도 300만 프로필 비교",
    }
    names_en = {
        "01-act": "Over-limit revised quote", "02-silent": "Same quote resent", "03-act": "Meeting place and time change",
        "04-act": "Four contest and training notices", "05-act": "Request to use training material",
        "06-rejected": "External request for training material", "07-silent": "Monthly newsletter",
        "b1-act": "Same quote, 3M KRW limit profile",
    }
    outs = {
        "01-act": ("결재 요청서, 회신 초안", "approval request, reply draft"),
        "02-silent": ("—", "—"),
        "03-act": ("일정 변경점, ICS", "schedule change note, ICS"),
        "04-act": ("제출 체크리스트", "submission checklist"),
        "05-act": ("회신 초안, 발송본(.eml)", "reply draft, sent copy (.eml)"),
        "06-rejected": ("결재 요청서, 보류 초안", "approval request, held draft"),
        "07-silent": ("—", "—"),
        "b1-act": ("발주 요청 초안", "purchase order draft"),
    }
    rows = []
    for rid in files:
        r = rec(rid)
        rows.append([f"<code>{rid}.json</code>", e(names_ko[rid] if ko else names_en[rid]),
                     e(r["action"]), str(r["trace"]["summary"]["tool_call_count"]),
                     e(outs[rid][0 if ko else 1])])
    head = (["파일", "사건", "판단", "도구 호출", "산출물"] if ko
            else ["File", "Case", "Decision", "Tool calls", "Output"])
    return table(head, rows)


EN_CLAIMS = {
    "C01": "16 Deep Agents tools handle source lookup, calculation, outputs and records in one run",
    "C02": "7 events in one day are sorted by duplicate, materiality and eligibility rules (silence included)",
    "C03": "Lookup and amount calculation grounded on 15 sample records",
    "C04": "14 regression tests passed, 0 failed (duplicates, materiality, approval, rejection included)",
    "C05": "External sending and calendar confirmation do not run before approval; rejection switches to an alternative output",
    "C06": "Values that cannot be confirmed are never invented; they stay as [to confirm: …]",
}
EN_UNITS = {"개": "", "건": ""}


def claims_table(lang: str) -> str:
    ko = lang == "ko"
    rows = []
    for i, c in enumerate(CLAIMS["claims"], start=1):
        val = c.get("measured", {})
        if val:
            unit = val.get("unit", "") if ko else EN_UNITS.get(val.get("unit", ""), val.get("unit", ""))
            v = f"{val.get('value')} {unit}".strip()
        else:
            v = "—"
        ev = c.get("evidence") or "—"
        ev_short = ev.replace("https://github.com/changgi/archive-keeper/blob/main/", "")
        lvl = f'{c["level"]}/{c["origin"]}'
        claim_text = c["claim"] if ko else EN_CLAIMS.get(c["id"], c["claim"])
        rows.append([f'<b>{c["id"]}</b>', e(claim_text), e(v), f'{e(lvl)} · <b>{GR.get(i, "-")}</b>', f"<code>{e(ev_short)}</code>"])
    head = (["ID", "주장", "값", "등급", "근거"] if ko else ["ID", "Claim", "Value", "Grade", "Evidence"])
    return table(head, rows)


def retracted_table(lang: str) -> str:
    ko = lang == "ko"
    rows = []
    short = {
        "A-01": ("처리 완료 스레드의 후속 메일이 침묵으로 판정", "A follow-up on a handled thread was judged silent",
                 "지문이 없으면 new로 보게 고침. 이슈 #1, 회귀 테스트 3건 추가", "Fixed: missing digest now counts as new. Issue #1, three tests added"),
        "A-02": ("README의 «11 passed»", "README said “11 passed”", "실제 실행은 14 passed — 문서를 실행 결과로 바꿈", "Actual run is 14 passed; document now follows the run"),
        "A-03": ("«25~40분 → 30초» 시간 절감", "“25–40 min → 30 s” time saving", "합성 시나리오 추정 — 측정불가로 분리", "Estimate on synthetic data; moved to unmeasured"),
    }
    for r in RETRACTED:
        s = short[r["id"]]
        rows.append([e(s[0 if ko else 1]), f'{e(r["previous"])}', chip(r["current"], "warn" if r["current"] == "보류" else ""),
                     e(s[2 if ko else 3]), e(r["observed_at"])])
    head = (["항목", "이전", "현재", "사유", "확인일"] if ko else ["Item", "Before", "Now", "Reason", "Checked"])
    return table(head, rows)


# ---------------------------------------------------------------------------
# 쪽별 내용
# ---------------------------------------------------------------------------
def pages_ko() -> list[dict]:
    d01 = rec("01-act")
    clean_doc = (DAY / "01-evt-1209-001" / "artifacts" /
                 "결재요청_교육_교재_인쇄_계약금액_변경_890_000원_1_240_000원_.md").read_text(encoding="utf-8")
    sched_doc = (DAY / "03-evt-1209-003" / "artifacts" / "일정변경점_20261211_교육운영회의.md").read_text(encoding="utf-8")
    approval_b = (CMP / "B_한도300만" / "run" / "drafts" / "발주요청초안_한빛인쇄.md").read_text(encoding="utf-8")
    t01 = d01["trace"]["summary"]["tool_calls"]
    seq01 = " → ".join(t01)
    r06 = rec("06-rejected")
    seq06 = " → ".join(r06["trace"]["summary"]["tool_calls"])

    P = []

    # 1 표지
    P.append(dict(cls="cover", title="기록지기", html=f"""
<div class="kicker">2026 LangChain Personal Agent Hackathon 제출작</div>
<h1>기록지기</h1>
<div class="sub">도착한 메일과 공지를 원문과 규정에 비추어 판단하고,<br>결재 요청서·일정표·체크리스트·회신 초안을 만들어 두는<br>Deep Agents 기반 개인 에이전트</div>
<div class="shots"><img src="shots/cover-ko.png" alt="실제 실행 출력"></div>
{kv_table([
    ("팀명", "창기창기"),
    ("대상", "공공기관 기록물 담당 주무관 한 사람"),
    ("핵심 기능", "원문·근거 조회, 규칙 계산, 산출물 생성, 승인 관문, 실행 기록"),
    ("기반", "LangChain Deep Agents (Python), LangSmith, Python 3.12"),
    ("저장소", "github.com/changgi/archive-keeper"),
    ("제출 자료", "submissions/langchain-personal-agent-2026"),
])}
<div class="statement">본 산출물은 LangChain KR(랭체인코리아)이 주최하고 AIFactory(인공지능팩토리)가 주관하는 “2026 LangChain Personal Agent Hackathon”에 제출하기 위해 작성했습니다.</div>
"""))

    # 2 개요
    P.append(dict(title="개요", html=f"""
<p>기록지기는 공공기관 기록물 담당 주무관 한 사람을 위한 개인 에이전트입니다. 하루 동안 도착한 메일, 전달 메시지, 공모 알림, 뉴스레터를 받아 원문과 기록물 색인, 사용자 프로필을 대조해 지금 필요한 행동이 있는지 판단합니다. 행동이 필요하면 결재 요청서, 변경점이 표시된 일정표, 제출 체크리스트, 근거 각주가 붙은 회신 초안을 실제 파일로 만들고, 필요 없으면 아무것도 만들지 않은 채 이유만 기록합니다. 예제는 합성 데이터(가상 기관 한빛기록원)로 2026년 12월 9일 하루치 이벤트 7건을 재현 모드로 실행한 결과입니다. 7건 중 {TOT['handled']}건은 산출물을 만들었고, {TOT['silent']}건은 침묵했으며, {TOT['rejected']}건은 승인 거절을 반영했습니다.</p>
<h2>서비스 개요</h2>
{kv_table([
    ("주요 기능", "하루 이벤트 재생, 원문·근거 조회, 중복·중요도 판단, 금액 한도·마감·자격 계산, 산출물 생성, 승인 관문, 실행 기록"),
    ("입력", f"이벤트 {F['events_total']}건, 기록물 색인 {F['records_total']}건, 사용자 프로필 2종"),
    ("판단", f"Deep Agents 도구 {F['tools_total']}개(읽기 {F['tools_read']}, 계산 {F['tools_calc']}, 산출·기록 {F['tools_output_record']}, 외부 행동 {F['tools_external']})와 policy.py 규칙"),
    ("통제", "send_email·confirm_calendar는 HumanInTheLoop 승인 뒤에만 실행. 거절하면 보내지 않고 대안 산출물로 전환"),
    ("재현", "API 키 없이 재현 모드(--mode replay)로 같은 판단 궤적과 산출물을 다시 만듦"),
    ("대회", "2026 LangChain Personal Agent Hackathon (aifactory.space/ko/competitions/9326)"),
])}
<div class="callout blue">
  <div class="q">대회 주제: 내가 매번 묻지 않아도 무엇을 해야 하는지 알아차리고, 실제로 도움이 되는 다음 단계까지 준비할 수 있는가?</div>
  <ul>
    <li>알아차림: 이벤트 원문을 이전 결정(ledger.json)과 대조해 새 정보와 중요 변화만 처리하고, 중복과 뉴스레터는 이유를 남기고 침묵합니다.</li>
    <li>다음 단계: 결재 요청서, 일정표(ICS), 제출 체크리스트, 회신 초안을 만들고 외부로 나가는 행동은 승인 관문 앞에서 멈춥니다.</li>
  </ul>
</div>
<h2>요구 사항별 구현 내용</h2>
{table(["요구 사항", "구현 내용", "쪽"], [
    ["사용자", "공공기관 기록물 담당 주무관 한 사람. 프로필의 한도·리드타임·자격·관심·문체·승인 원칙으로 개인화", "7"],
    ["입력", f"하루치 이벤트 {F['events_total']}건과 기록물 색인 {F['records_total']}건. 재현 모드는 scenarios/의 모델 응답 순서를 재생", "3, 6"],
    ["판단", "Deep Agents가 도구 16개로 원문과 근거를 조회하고, 금액·마감·자격은 policy.py가 계산", "4, 6"],
    ["결과", "결재 요청서, 변경점 표시 일정표와 ICS, 제출 체크리스트, 근거 각주가 붙은 회신 초안", "5, 8"],
    ["통제", "외부 발송과 일정 확정은 승인 뒤에만 실행. 거절하면 대안 산출물로 전환", "8"],
    ["기록", "ledger.json, trace.json(LangSmith run tree 형식), trace.md, records/ 8건", "8, 9"],
])}
<h2>결과 요약</h2>
{kv_table([
    ("하루 재생", f"이벤트 {F['events_total']}건: 행동 {TOT['handled']}, 침묵 {TOT['silent']}, 승인 거절 {TOT['rejected']}. 도구 호출 {TOT['tool_calls']}회, 모델 호출 {TOT['model_calls']}회, 승인 중단 {TOT['interrupts']}건, 오류 {TOT['errors']}건"),
    ("회귀 테스트", f"{F['test_passed']}건 통과, 실패 {F['test_failed']}건 (pytest, 2026-12-15)"),
    ("도구", f"Deep Agents 도구 {F['tools_total']}개 (읽기 {F['tools_read']}, 계산 {F['tools_calc']}, 산출·기록 {F['tools_output_record']}, 외부 행동 {F['tools_external']})"),
    ("근거 기록물", f"예제 기록물 {F['records_total']}건 (계약·예산·규정·공지·공모·선례)"),
    ("개인화", "같은 수정 견적, 결재 한도 1,000,000원이면 결재 요청서 / 3,000,000원이면 발주 요청 초안"),
    ("신뢰 라벨", "AI-TFL 종합 등급 B (최저 E), claim 6건, 측정불가 3건, 철회·보류 3건"),
    ("실행 기록", "records/ 8건(재현) + records_live/ 7건(실모델 2026-12-20)"),
])}
"""))

    # 3 서비스 구성
    P.append(dict(title="서비스 구성", html=f"""
<p>기록지기는 Python 패키지 하나와 명령줄 실행기로 구성됩니다. create_deep_agent로 만든 에이전트 하나가 이벤트를 받아 도구를 스스로 고르고 호출합니다. 금액·마감·자격 같은 숫자는 LLM을 거치지 않고 policy.py가 계산하며, 외부로 나가는 두 도구는 HumanInTheLoop 승인 관문 뒤에 있습니다.</p>
<div class="fig">{structure_svg('ko')}<div class="cap">서비스 구성도. 재현 모드에서는 모델 응답만 시나리오를 따르고 나머지는 모두 실제 코드가 실행됩니다.</div></div>
<h2>구성 요소</h2>
{table(["구성 요소", "역할", "파일"], [
    ["에이전트", "Deep Agents 조립, 시스템 프롬프트, interrupt_on 승인 관문", "<code>src/archive_keeper/agent.py</code>"],
    ["정책 엔진", "내용 지문, 중복·중요 변화, 한도·마감·자격 계산 (LLM 없는 결정 규칙)", "<code>src/archive_keeper/policy.py</code>"],
    ["도구 16개", "읽기 8, 계산 3, 산출·기록 3, 외부 행동 2", "<code>src/archive_keeper/tools.py</code>"],
    ["실행기", "하루 재생, 승인 중단과 재개, 결과 집계, 프로필 비교", "<code>runner.py</code>, <code>cli.py</code>"],
    ["상태 저장", "스레드 상태·결정·승인·발송 이력(ledger.json) 원자적 저장", "<code>src/archive_keeper/store.py</code>"],
    ["추적", "LangChain 콜백을 LangSmith run tree 형식의 trace.json·trace.md로 기록", "<code>src/archive_keeper/trace.py</code>"],
    ["데이터", "프로필 2종, 기록물 15건, 이벤트 7건, 재현 시나리오 7건", "<code>data/</code>, <code>scenarios/</code>"],
])}
<h2>처리 절차</h2>
<ol>
  <li>이벤트 수신: <code>data/events</code>의 하루치 이벤트 7건을 순서대로 읽습니다.</li>
  <li>원문 확인: <code>read_event</code>로 원문을, <code>check_materiality</code>로 스레드 지문과 중요 변화를 확인합니다.</li>
  <li>근거 조회: <code>search_archive</code>로 기록물 색인을 찾고 <code>get_record</code>로 계약·예산·규정·공지 원문을 읽습니다.</li>
  <li>규칙 계산: <code>check_budget</code>(한도·증액 비율), <code>check_deadline</code>(마감·리드타임), <code>check_eligibility</code>(자격)로 숫자를 계산합니다.</li>
  <li>산출물 생성: <code>prepare_approval_doc</code>으로 결재 요청서를, <code>save_artifact</code>로 일정표(ICS)·체크리스트·회신 초안을 실제 파일로 만듭니다.</li>
  <li>승인 관문: <code>send_email</code>·<code>confirm_calendar</code>는 interrupt에서 멈추고, 승인하면 실행하며 거절하면 대안 산출물을 만듭니다.</li>
  <li>기록: <code>record_decision</code>으로 판단과 이유를 남기고, ledger.json과 trace.json·trace.md에 실행 전체를 저장합니다.</li>
</ol>
"""))

    # 4 Deep Agents 활용
    P.append(dict(title="Deep Agents 활용", html=f"""
<p>기록지기는 LangChain Deep Agents의 <code>create_deep_agent</code>로 에이전트를 만들고, 계획·도구·승인 관문·체크포인터를 그대로 사용합니다. 판단은 모델이 하되 숫자와 규칙은 <code>policy.py</code>가 계산하고, 외부로 나가는 두 도구만 <code>interrupt_on</code>으로 멈춥니다. 이 제출물의 실행 기록은 <code>--mode replay</code>로 만들었습니다. 모델 응답만 시나리오 파일에서 순서대로 재생되고, 도구 실행·계산·승인 관문·산출물·기록은 모두 실제 코드가 수행합니다.</p>
{table(["기능", "적용 내용", "코드"], [
    ["create_deep_agent", "에이전트 이름 <code>archive-keeper</code>, 시스템 프롬프트, 도구 16개, <code>interrupt_on</code>, InMemorySaver 체크포인터", "<code>agent.py</code>"],
    ["계획", "TodoListMiddleware로 실행마다 할 일 목록을 만들고 갱신 (<code>write_todos</code>)", "<code>agent.py</code>"],
    ["도구 — 읽기 8", "<code>read_event</code>, <code>list_inbox</code>, <code>check_materiality</code>, <code>search_archive</code>, <code>get_record</code>, <code>get_profile</code>, <code>get_memory_notes</code>, <code>read_calendar</code>", "<code>tools.py</code>"],
    ["도구 — 계산 3", "<code>check_budget</code>, <code>check_deadline</code>, <code>check_eligibility</code>", "<code>tools.py</code>"],
    ["도구 — 산출·기록 3", "<code>save_artifact</code>, <code>prepare_approval_doc</code>, <code>record_decision</code>", "<code>tools.py</code>"],
    ["도구 — 외부 행동 2", "<code>send_email</code>, <code>confirm_calendar</code>. HumanInTheLoop 승인 관문 뒤에서만 실행", "<code>agent.py</code>"],
    ["HumanInTheLoop", "<code>interrupt_on</code>에 두 외부 도구를 지정. approve만 실행하고 reject는 실행하지 않음", "<code>agent.py</code>"],
    ["추적", "LangChain 콜백(TraceRecorder)이 LangSmith run tree 형식으로 run마다 id·parent_id·run_type·inputs·outputs·status를 기록. LANGSMITH_API_KEY가 있으면 같은 실행이 LangSmith로 전송", "<code>trace.py</code>"],
    ["개인화", "시스템 프롬프트의 조직·직책·이름·목표·문체를 <code>data/profile.yaml</code>에서 채움", "<code>agent.py</code>, <code>profile.py</code>"],
])}
<h3>한 실행의 실제 도구 순서 (01번 실행, {len(t01)}회 호출)</h3>
<pre class="light">{e(seq01)}</pre>
<p class="small">모든 호출의 입력·출력·시각은 <code>outputs/day-2026-12-09/01-evt-1209-001/trace.json</code>에 남습니다. <code>trace.md</code>에서 같은 내용을 사람이 읽는 타임라인으로 볼 수 있습니다.</p>
<div class="callout">
<p><b>서브에이전트를 두지 않은 이유.</b> 기록관 업무는 한 사람의 판단 흐름이 끊기지 않고 이어지는 것이 중요하고, 이 대회의 배점 기준에도 서브에이전트 수나 연동 채널 수 항목은 없습니다. 그래서 하나의 깊은 에이전트와 도구 16개, 결정적 규칙으로 구성했습니다. 대신 각 도구가 실제 원문 파일과 상태(ledger)를 다루고, 실행마다 그 흔적을 남깁니다.</p>
</div>
"""))

    # 5 하루 재생 결과
    P.append(dict(title="하루 재생 결과", html=f"""
<p>2026년 12월 9일 하루치 이벤트 7건을 <code>python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00</code> 명령으로 재생한 결과입니다. 각 실행은 원문 확인, 근거 조회, 규칙 계산, 산출물, 기록의 순서를 따르고, 행동이 필요 없는 건은 이유만 남기고 침묵합니다. 4건은 산출물을 만들었고, 2건은 침묵했으며, 1건은 승인 거절을 반영했습니다.</p>
{day_table("ko")}
<h2>실행 통계</h2>
{stats_table("ko")}
<ul>
  <li>침묵 2건은 모두 <code>record_decision(decision="silent")</code>으로 이유가 남아 있습니다.</li>
  <li>승인 중단 3건(03 일정 확정, 05 메일 발송, 06 메일 발송)은 모두 응답 뒤 정상 종료됐습니다.</li>
  <li>승인 뒤 <code>outbox</code>에 발송본(.eml)이 생긴 것은 05번 건 1통뿐이고, 06번의 outbox 폴더는 비어 있습니다.</li>
  <li>모든 실행의 오류는 0건입니다.</li>
</ul>
<h2>산출물 예 — 변경점 표시 일정표 (03번 건)</h2>
<pre class="light">{e(sched_doc[:900])}</pre>
"""))

    # 6 판단 규칙
    P.append(dict(title="판단 규칙", html=f"""
<p>판단의 핵심은 이 건이 새로운지, 같은지, 무엇이 바뀌었는지입니다. 이 판단은 모델의 즉흥성에 맡기지 않고 <code>policy.py</code>의 결정 규칙으로 계산하며, <code>policy.py</code>의 공개 함수 14개 규칙을 회귀 테스트 {F['test_passed']}건으로 고정했습니다(2026-12-15, 실패 {F['test_failed']}건).</p>
<h3>1. 내용 지문</h3>
<p>제목의 Re:·[재]·Fwd:를 떼고 금액·날짜·장소·마감·자격 요건만 뽑아 정규화한 뒤 SHA-256 지문을 만듭니다. 메일 ID와 수신 시각처럼 재전송마다 달라지는 값은 제외합니다.</p>
{table(["두 이벤트", "지문", "판단"], [
    ["evt-1209-001 / evt-1209-002 «수정 견적 송부» vs «[재] 수정 견적 송부»", "동일", "duplicate — 아무것도 만들지 않음"],
    ["같은 견적, 금액만 1,400,000원으로 변경", "다름", "changed — amounts 변화 감지 후 재판단"],
    ["회의 장소만 대전에서 세종으로 변경", "다름", "changed — location 변화만 추출"],
])}
<h3>2. 세 가지 관문</h3>
{table(["관문", "규칙"], [
    ["중복", "스레드의 마지막 지문과 같거나, 다른 경로로 같은 지문이 이미 처리됐으면 duplicate"],
    ["해결 완료", "resolved_at이 있고 지문이 있으면 내용 변화가 없을 때만 resolved. 지문이 없으면 new로 봅니다(이슈 #1 수정)"],
    ["중요 변화", "금액·날짜·장소·마감·자격 중 하나라도 달라졌을 때만 changed로 다시 판단"],
])}
<h3>3. 공모 자격·마감·관심사 필터 (evt-1209-004)</h3>
{table(["공모", "마감", "자격", "결과"], [
    ["2027 전국 대학생 공공기록 활용 아이디어 공모전", "12-15 (6일)", "대학생·대학원생", "추천 안 함 — 자격 미달"],
    ["2026 기록관리 교육 콘텐츠 공모전", "12-18 (9일)", "공공기관 재직자·전문요원", "착수 — 자격 충족, 리드타임(7일) 안"],
    ["AI 기반 기록물 정리 아이디어 공모", "12-14 (5일)", "기업·법인", "추천 안 함 — 개인 참가 불가"],
    ["2027 공공데이터 활용 경진대회", "12-30 (21일)", "제한 없음", "보류 — 리드타임 밖"],
])}
<h3>4. 금액·마감·자격 계산과 확인 필요</h3>
<ul>
  <li><code>check_budget</code>: 금액과 기준 금액의 차이·비율을 계산하고, 프로필의 <code>approval_limit_krw</code>를 넘거나 증액이 10%를 넘으면 <code>needs_approval</code>로 표시합니다.</li>
  <li><code>check_deadline</code>: 마감까지 남은 일수와 프로필의 <code>deadline_lead_days</code>를 비교합니다.</li>
  <li><code>check_eligibility</code>: 공모의 자격 요건과 프로필의 <code>eligibility</code>를 맞춰 봅니다.</li>
  <li>확인하지 못한 값은 지어내지 않고 <code>[확인 필요: 무엇을 누구에게]</code>로 남깁니다. 예: 일정 변경점 문서의 15시 변경설.</li>
</ul>
<div class="checks">
  <div>· 제목 정규화</div><div>· 재전송 지문</div><div>· 금액 변경 지문</div><div>· 지문 없는 해결 완료 처리</div>
  <div>· 해결 완료 판정</div><div>· 중복 판정</div><div>· 신규·변경 판정</div><div>· 한도 초과·이내</div>
  <div>· 증액 비율</div><div>· 마감·리드타임</div><div>· 자격 관문</div><div>· 기록물 검색</div>
  <div>· 처리 완료 스레드 후속 메일</div><div>· 실행 산출물 존재</div>
</div>
"""))

    # 7 개인화
    P.append(dict(title="개인화", html=f"""
<p>개인화는 화면 문구가 아니라 행동의 분기로 보여 줍니다. 프로필 값 하나를 바꾸면 같은 수정 견적 이벤트에 대해 다른 산출물이 나옵니다. <code>python -m archive_keeper.cli compare</code>를 실행하면 같은 이벤트, 같은 도구, 같은 규칙으로 두 프로필을 비교하며, 분기는 시나리오가 아니라 <code>check_budget</code>의 실제 계산 결과를 읽어 일어납니다.</p>
{table(["프로필", "결재 한도", "check_budget 결과", "실제 행동", "산출물"], [
    ["A — 기본 설정<br><code>data/profile.yaml</code>", "1,000,000원", "240,000원 초과 · needs_approval", "결재 요청서 작성", "<code>artifacts/결재요청_…md</code>"],
    ["B — 위임전결 300만원<br><code>data/profile_limit300.yaml</code>", "3,000,000원", "한도 내", "발주 요청 초안 작성", "<code>drafts/발주요청초안_한빛인쇄.md</code>"],
])}
<div class="fig"><img src="shots/compare-ko.png" alt="개인화 비교 실행 결과"><div class="cap">outputs/profile-compare/compare.json 의 두 실행과 B 프로필의 발주 요청 초안(실제 출력).</div></div>
<h2>개인화에 쓰는 값</h2>
{table(["프로필 항목", "값(예시)", "바뀌면 달라지는 것"], [
    ["<code>approval_limit_krw</code>", "1,000,000", "결재 요청서와 발주 요청 초안 분기 (실행 기록 2건으로 확인)"],
    ["<code>deadline_lead_days</code>", "7", "공모를 지금 착수할지 다음 주에 다시 볼지 (테스트로 확인)"],
    ["<code>eligibility</code>", "공공기관 재직자, 개인, 성인, 기록물관리 전문요원", "자격 미달 공모를 추천할지"],
    ["<code>interests</code>", "기록관리 교육, 공공데이터, 고문서, 디지털 아카이브", "알림 4건을 어떤 순서로 볼지"],
    ["<code>tone</code>", "간결한 공문체, 존댓말, 근거 각주", "회신 초안의 문체"],
    ["<code>never_without_approval</code>", "대외 메일 발송, 일정 확정·변경 통보, 지출·계약 변경 집행", "승인 관문이 걸리는 행동"],
    ["개인 메모 <code>data/notes/2026-12.md</code>", "«대외 발송은 초안 → 결재 → 발송 순서»", "과거 결정과 같은 순서를 따름"],
])}
<p class="small">이 가운데 실행 기록(compare.json)으로 분기를 확인한 축은 결재 한도입니다. 나머지 항목은 프로필과 프롬프트, 테스트에 반영되어 있으나 각 축의 실행 기록을 따로 남기지는 않았습니다.</p>
"""))

    # 8 통제와 추적
    P.append(dict(title="통제와 추적", html=f"""
<p>외부로 나가는 두 행동(메일 발송, 일정 확정)은 HumanInTheLoop 승인 관문에서 멈춥니다. 승인 요청에는 받는 사람·제목·본문·도구 이름이 그대로 담기고, 승인자는 approve 또는 reject로 답합니다. 승인 전에는 도구가 실행되지 않으며, 거절하면 에이전트가 거절 사유를 읽고 대안 산출물을 만듭니다. 모든 run은 LangSmith run tree 형식으로 저장됩니다.</p>
<h2>승인 관문 (실행 기록으로 확인)</h2>
{table(["기록", "요청", "결정", "결과"], [
    ["03-act", "장소 변경 일정표 → <code>confirm_calendar</code>", chip("approve"), "일정 확정 반영, 변경점 문서와 ICS 생성"],
    ["05-act", "공공누리 회신 → <code>send_email</code>", chip("approve"), "발송 실행, <code>outbox/*.eml</code> 1통 생성"],
    ["06-rejected", "자료 제공 회신 → <code>send_email</code>", chip("reject", "warn"), "실행하지 않음. 결재 요청서와 후속 할 일로 전환, outbox 폴더 비어 있음"],
])}
<h2>대표 사례 — evt-1209-001 수정 견적</h2>
<div class="callout">
<p>인쇄 업체가 890,000원이던 견적을 1,240,000원으로 올렸을 때, 기록지기는 계약 R-1001, 예산 R-1003, 규정 R-1004를 조회하고 <code>check_budget</code>으로 결재 한도 1,000,000원을 240,000원 넘는다고 계산했습니다(증액 39.3%). 결재 요청서와 회신 초안을 만들고 발송은 하지 않았습니다. 예산 잔액 110,000원으로 증액분을 채우지 못하는 부분은 <code>[확인 필요: 재배정 가능 세부항목]</code>으로 남겼습니다.</p>
</div>
<h2>한 건의 추적 예 — evt-1209-006 (승인 거절)</h2>
{table(["단계", "내용"], [
    ["입력", "한빛시기록관의 교육 운영 자료 협조 요청 (수신 10:05, 희망 수신 12-11)"],
    ["읽은 근거", "R-1014 업무분장 — 결재선 담당→과장→부서장, 대외 발송은 부서장 결재 후"],
    ["도구 호출 (6회)", f"<code>{e(seq06)}</code>"],
    ["승인 결과", "reject — «대외 발송은 부서장 결재 후. 만족도 조사 원자료의 개인정보 포함 여부를 먼저 확인해야 합니다.»"],
    ["최종 행동", "발송하지 않음. 결재 요청서(<code>artifacts/결재요청_한빛시기록관_자료제공.md</code>)와 보류 초안, 비식별 처리 후속 할 일"],
    ["검증", "<code>outbox/</code> 폴더가 비어 있음 — 발송이 실제로 일어나지 않았음을 파일로 확인"],
])}
<h2>기록 형식</h2>
<ul>
  <li><code>trace.json</code>: run마다 <code>id</code>, <code>parent_id</code>, <code>run_type</code>(chain/llm/tool), <code>name</code>, <code>inputs</code>, <code>outputs</code>, <code>start_time</code>, <code>end_time</code>, <code>status</code></li>
  <li><code>marks</code>: input, approval_request, approval_decision, final — 실행 중 사건을 시각과 함께 남김</li>
  <li><code>ledger.json</code>: 스레드 상태, 내용 지문, 결정, 승인, 발송 이력 — 다음 이벤트의 중복·중요도 판정 근거</li>
</ul>
"""))

    # 9 실행 기록과 신뢰 라벨
    P.append(dict(title="실행 기록과 신뢰 라벨", html=f"""
<p>요구된 핵심 실행 기록 5건 이상에 대해 <code>records/</code> 8건(하루 7건과 개인화 비교 1건)을 남겼습니다. 각 파일에는 입력 원문, 판단과 근거, 도구 호출 요약, 산출물 내용, 최종 메시지가 들어 있습니다. 8건은 재현 모드(<code>--mode replay</code>)로 실행했고, 별도로 2026-12-20에 실제 모델(<code>google_genai:gemini-3.1-pro-preview</code>, 유료 Tier 1)로 같은 하루 7건을 <code>--mode live</code> 실행해 <code>records_live/</code>에 남겼습니다(도구 호출 90회, 모델 호출 58회, 오류 0건).</p>
{records_table("ko")}
<h2>신뢰 라벨 (AI-TFL)</h2>
<p>영양성분표처럼 이 출품작의 주장을 등급으로 찍어 둡니다. <code>docs/claims.json</code>을 <code>tools/claims_measure.py</code>로 저장소에서 다시 세어 만들었고, 종합 등급은 <b>B</b>(최저 E), claim 6건, 측정불가 3건입니다.</p>
{claims_table("ko")}
<h3>측정불가 (감점 없음)</h3>
<ul class="small">
  <li>실제 기관 데이터에서의 시간 절감(25~40분 → 30초) — 합성 시나리오 기준 추정, 실측하지 않음</li>
  <li>실제 메일·캘린더 시스템 연동 성공률 — 샌드박스 어댑터만 있음, 연동 전</li>
  <li>자유 추론 모드(--mode live)의 판단 정확도 — 표본 실행이 아직 없음</li>
</ul>
<h2>철회·보류 기록 (재검토 3건: 수정 2, 보류 1, 철회 0)</h2>
{retracted_table("ko")}
<p class="small">외부에서 지적받아 고친 기록을 남깁니다 — 이슈 #1 (Matt Abate, LangChain). 원문: <code>docs/retracted.json</code>, <code>docs/retracted.md</code></p>
"""))

    # 10 재현 방법과 한계
    P.append(dict(title="재현 방법과 한계", html=f"""
<p>API 키 없이 같은 결과를 재현할 수 있습니다. 재현 모드에서는 모델 응답만 <code>scenarios/</code>에 적힌 순서를 재생하고, 도구 실행·계산·승인 관문·산출물 생성은 실제 코드가 수행합니다. 검증하지 못한 부분은 아래 한계에 적었습니다.</p>
<h2>실행 명령</h2>
<pre>git clone https://github.com/changgi/archive-keeper &amp;&amp; cd archive-keeper
pip install -r requirements.txt
export PYTHONPATH=src
python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00      # 하루치 7건 재생
python -m archive_keeper.cli compare --now 2026-12-09T12:00:00+09:00  # 프로필 비교
python -m pytest -q tests                                             # {F['test_passed']} passed
python submissions/langchain-personal-agent-2026/replay.py            # 제출 재현 검사

# 실제 모델과 LangSmith 추적 (키 필요)
cp .env.example .env    # ANTHROPIC_API_KEY 등 입력
python -m archive_keeper.cli day --mode live --model anthropic:claude-sonnet-4-5</pre>
<h2>저장소 구성</h2>
{table(["경로", "내용"], [
    ["<code>src/archive_keeper/agent.py</code> · <code>policy.py</code>", "Deep Agents 조립, 시스템 프롬프트, interrupt_on 승인 관문 · 지문·중복·중요 변화·한도·마감·자격 규칙"],
    ["<code>src/archive_keeper/tools.py</code> · <code>trace.py</code>", "도구 16개 (읽기 8, 계산 3, 산출·기록 3, 외부 2) · LangChain 콜백을 LangSmith run tree 형식으로 기록"],
    ["<code>data/profile.yaml</code> · <code>records/</code>(15) · <code>events</code>(7)", "개인화 단일 출처 · 예제 기록물 · 하루치 이벤트"],
    ["<code>outputs/day-2026-12-09/</code>", "실행 산출물, trace와 result 7건, ledger, outbox"],
    ["<code>docs/claims.json</code> · <code>retracted.json</code>", "신뢰 라벨 · 철회·보류 기록"],
    ["<code>submissions/langchain-personal-agent-2026/</code>", "설명서, 시연 영상, 실행 기록, 재현 스크립트"],
])}
<h2>알려진 한계</h2>
{table(["한계", "내용"], [
    ["예제 데이터는 합성", "기관명·인물·문서번호는 모두 가상(한빛기록원)이며 실제 기록물이 아님"],
    ["샌드박스 어댑터", "발송은 outbox/*.eml, 일정 확정은 artifacts/*.ics 파일로 남음. 실제 메일·그룹웨어 연결은 어댑터 교체로 가능하지만 이 저장소에는 포함하지 않음"],
    ["재현 모드의 판단 순서", "모델 응답 순서는 시나리오 파일을 따름. 자유로운 추론은 --mode live에서만 일어남 — 2026-12-20 live 실행 7건은 records_live/"],
    ["첨부파일 본문", "PDF·HWP 첨부는 파일명만 참조. 견적서 본문 파싱은 범위 밖"],
    ["승인 UI", "승인자는 시나리오 파일로 지정. 실제 앱·메신저 승인 버튼은 다음 단계"],
    ["로컬 sLLM", "OpenAI 호환 로컬 엔드포인트(ARCHIVE_KEEPER_BASE_URL) 코드 경로는 있고 docs/OFFLINE_LOCAL_SLLM.md에 적었으나 실제로 돌려 보지 못함"],
])}
<h2>다음 단계</h2>
<ol>
  <li>실제 연동: 문서관리시스템·메일·캘린더 어댑터를 기관 시스템으로 교체. 승인 관문과 ledger 형식은 유지.</li>
  <li>승인 UI: 모바일 승인 카드에서 승인·거절·수정 후 실행. 거절 사유가 다음 판단의 근거가 됨.</li>
  <li>첨부 파싱: 견적서 PDF·HWP에서 금액과 품목 추출.</li>
</ol>
"""))
    return P


def pages_en() -> list[dict]:
    r06 = rec("06-rejected")
    seq06 = " → ".join(r06["trace"]["summary"]["tool_calls"])
    P = []
    P.append(dict(cls="cover", title="Archive Keeper", html=f"""
<div class="kicker">Submission to the 2026 LangChain Personal Agent Hackathon</div>
<h1>Archive Keeper</h1>
<div class="sub">A personal agent that reads what arrives today against<br>the original records and the rules, then prepares the next step:<br>approval requests, schedules, checklists and reply drafts</div>
<div class="shots"><img src="shots/cover-en.png" alt="Actual run output"></div>
{kv_table([
    ("Team", "ChanggiChanggi (창기창기)"),
    ("User", "A records officer in a public institution"),
    ("Core", "Source lookup, rule calculation, output generation, approval gate, run records"),
    ("Built on", "LangChain Deep Agents (Python), LangSmith, Python 3.12"),
    ("Repository", "github.com/changgi/archive-keeper"),
    ("Submission", "submissions/langchain-personal-agent-2026"),
])}
<div class="statement">This work was prepared as a submission to the 2026 LangChain Personal Agent Hackathon, hosted by LangChain KR and organized by AIFactory.</div>
"""))

    P.append(dict(title="Overview", html=f"""
<p>Archive Keeper is a personal agent for one person: a records officer who handles contracts, budgets, schedules and external requests in a public institution. Each day it reads the mail, forwarded messages, contest notices and newsletters that arrive, and checks them against the original text, the record index and the user profile to decide whether any action is needed now. When action is needed it writes real deliverables (approval request, schedule with the marked change, submission checklist, reply draft with citations); otherwise it creates nothing and records only the reason. The example uses synthetic data (the fictional Hanbit Archives) and replays seven events from 9 December 2026 in replay mode: {TOT['handled']} produced outputs, {TOT['silent']} stayed silent and {TOT['rejected']} reflected a rejected approval.</p>
<h2>Service summary</h2>
{kv_table([
    ("Main functions", "Day replay, source and evidence lookup, duplicate and materiality checks, budget/deadline/eligibility calculation, outputs, approval gate, run records"),
    ("Input", f"{F['events_total']} events, {F['records_total']} indexed records, 2 user profiles"),
    ("Decision", f"{F['tools_total']} Deep Agents tools (read {F['tools_read']}, calculate {F['tools_calc']}, write {F['tools_output_record']}, external {F['tools_external']}) and rules in policy.py"),
    ("Control", "send_email and confirm_calendar run only behind the HumanInTheLoop approval gate. A rejection turns into an alternative output"),
    ("Reproduce", "Replay mode (--mode replay) rebuilds the same decision path and outputs without any API key"),
])}
<div class="callout blue">
  <div class="q">Theme: Can an agent notice what needs to be done without being asked, and prepare a next step that actually helps?</div>
  <ul>
    <li>Noticing: event text is compared with earlier decisions (ledger.json). Only new information and material changes are handled; duplicates and newsletters stay silent with a recorded reason.</li>
    <li>Next step: approval requests, schedules (ICS), checklists and reply drafts, with anything leaving the organisation stopped at the approval gate.</li>
  </ul>
</div>
<h2>How each requirement is implemented</h2>
{table(["Requirement", "Implementation", "Page"], [
    ["User", "One records officer. Personalised by limits, lead time, eligibility, interests, tone and approval rules", "7"],
    ["Input", f"{F['events_total']} events for one day and {F['records_total']} records. Replay mode follows the model responses in scenarios/", "3, 6"],
    ["Decision", "Deep Agents calls 16 tools to read the event and evidence; budget, deadline and eligibility are calculated in policy.py", "4, 6"],
    ["Output", "Approval request, schedule with marked change and ICS, checklist, reply draft with citations", "5, 8"],
    ["Control", "Sending and calendar confirmation run only after approval. A rejection switches to an alternative output", "8"],
    ["Records", "ledger.json, trace.json (LangSmith run tree format), trace.md, 8 files under records/", "8, 9"],
])}
<h2>Results at a glance</h2>
{kv_table([
    ("Day replay", f"{F['events_total']} events: action {TOT['handled']}, silent {TOT['silent']}, rejected {TOT['rejected']}; {TOT['tool_calls']} tool calls, {TOT['model_calls']} model calls, {TOT['interrupts']} approval interrupts, {TOT['errors']} errors"),
    ("Regression tests", f"{F['test_passed']} passed, {F['test_failed']} failed (pytest, 15 December 2026)"),
    ("Tools", f"{F['tools_total']} Deep Agents tools (read {F['tools_read']}, calculate {F['tools_calc']}, write {F['tools_output_record']}, external {F['tools_external']})"),
    ("Source records", f"{F['records_total']} sample records (contracts, budgets, rules, notices, contests, precedents)"),
    ("Personalisation", "Same revised quote: 1,000,000 KRW limit gives an approval request; 3,000,000 KRW gives a purchase order draft"),
    ("Trust label", "AI-TFL grade B (lowest E), 6 claims, 3 unmeasured, 3 retracted or held"),
    ("Run records", "8 files under records/ (replay) + 7 under records_live/ (live model, 2026-12-20)"),
])}
"""))

    P.append(dict(title="Service architecture", html=f"""
<p>Archive Keeper is one Python package with a command-line runner. A single agent created with create_deep_agent receives each event and chooses and calls its tools on its own. Numbers such as budget limits, deadlines and eligibility are calculated by policy.py rather than by the language model, and the two tools that leave the organisation sit behind the HumanInTheLoop approval gate.</p>
<div class="fig">{structure_svg('en')}<div class="cap">Service diagram. In replay mode only the model responses follow the scenario; everything else is executed by real code.</div></div>
<h2>Components</h2>
{table(["Component", "Role", "File"], [
    ["Agent", "Deep Agents assembly, system prompt, interrupt_on approval gate", "<code>src/archive_keeper/agent.py</code>"],
    ["Policy engine", "Fingerprints, duplicate and material change checks, limit/deadline/eligibility calculation (no LLM)", "<code>src/archive_keeper/policy.py</code>"],
    ["16 tools", "Read 8, calculate 3, write 3, external 2", "<code>src/archive_keeper/tools.py</code>"],
    ["Runner", "Day replay, interrupt and resume, result collection, profile comparison", "<code>runner.py</code>, <code>cli.py</code>"],
    ["State", "Atomic storage of thread state, decisions, approvals and sending history (ledger.json)", "<code>src/archive_keeper/store.py</code>"],
    ["Tracing", "LangChain callbacks recorded as trace.json and trace.md in LangSmith run tree format", "<code>src/archive_keeper/trace.py</code>"],
    ["Data", "2 profiles, 15 records, 7 events, 7 replay scenarios", "<code>data/</code>, <code>scenarios/</code>"],
])}
<h2>Processing steps</h2>
<ol>
  <li>Receive: read the seven events for the day in <code>data/events</code> in order.</li>
  <li>Read the original: <code>read_event</code> reads the text; <code>check_materiality</code> checks the thread fingerprint and material change.</li>
  <li>Evidence: <code>search_archive</code> finds records; <code>get_record</code> reads contracts, budgets, rules and notices.</li>
  <li>Calculate: <code>check_budget</code> (limit, increase ratio), <code>check_deadline</code> (deadline, lead time), <code>check_eligibility</code> (eligibility).</li>
  <li>Outputs: <code>prepare_approval_doc</code> writes an approval request; <code>save_artifact</code> writes the schedule (ICS), checklist and reply draft as real files.</li>
  <li>Approval gate: <code>send_email</code> and <code>confirm_calendar</code> stop at an interrupt; approval runs them, rejection produces an alternative output.</li>
  <li>Record: <code>record_decision</code> stores the decision and reason; ledger.json and trace.json/trace.md keep the run.</li>
</ol>
"""))

    P.append(dict(title="Use of Deep Agents", html=f"""
<p>Archive Keeper is built with LangChain Deep Agents: <code>create_deep_agent</code> supplies the plan, tools, approval gate and checkpointer. The model makes the judgement, while numbers and rules are computed in <code>policy.py</code>, and only the two outbound tools are stopped by <code>interrupt_on</code>. Every run record in this submission was produced with <code>--mode replay</code>: only the model responses are replayed from the scenario files, while tool calls, calculations, the approval gate, outputs and records are all executed by real code.</p>
{table(["Feature", "How it is used", "Code"], [
    ["create_deep_agent", "Agent name <code>archive-keeper</code>, system prompt, 16 tools, <code>interrupt_on</code>, InMemorySaver checkpointer", "<code>agent.py</code>"],
    ["Planning", "TodoListMiddleware creates and updates the to-do list on each run (<code>write_todos</code>)", "<code>agent.py</code>"],
    ["Tools — read 8", "<code>read_event</code>, <code>list_inbox</code>, <code>check_materiality</code>, <code>search_archive</code>, <code>get_record</code>, <code>get_profile</code>, <code>get_memory_notes</code>, <code>read_calendar</code>", "<code>tools.py</code>"],
    ["Tools — calculate 3", "<code>check_budget</code>, <code>check_deadline</code>, <code>check_eligibility</code>", "<code>tools.py</code>"],
    ["Tools — write 3", "<code>save_artifact</code>, <code>prepare_approval_doc</code>, <code>record_decision</code>", "<code>tools.py</code>"],
    ["Tools — external 2", "<code>send_email</code>, <code>confirm_calendar</code>. Run only behind the HumanInTheLoop approval gate", "<code>agent.py</code>"],
    ["HumanInTheLoop", "Both external tools are listed in <code>interrupt_on</code>. Only approve runs them; reject does not", "<code>agent.py</code>"],
    ["Tracing", "A LangChain callback (TraceRecorder) stores each run in LangSmith run tree format with id, parent_id, run_type, inputs, outputs and status. With LANGSMITH_API_KEY the same run is sent to LangSmith", "<code>trace.py</code>"],
    ["Personalisation", "Organisation, role, name, goals and tone in the system prompt come from <code>data/profile.yaml</code>", "<code>agent.py</code>, <code>profile.py</code>"],
])}
<h3>Actual tool order of one run (run 01, {len(t01 := rec('01-act')['trace']['summary']['tool_calls'])} calls)</h3>
<pre class="light">{e(' → '.join(t01))}</pre>
<p class="small">Inputs, outputs and times of every call are stored in <code>outputs/day-2026-12-09/01-evt-1209-001/trace.json</code>, and the same content is shown as a readable timeline in <code>trace.md</code>.</p>
<div class="callout">
<p><b>Why no subagents.</b> Records work depends on one person's line of reasoning continuing without a break, and the hackathon scoring has no item for the number of subagents or connected channels. The design is therefore one deep agent with 16 tools and deterministic rules. Each tool works on real source files and the ledger state, and leaves a trace on every run.</p>
</div>
"""))

    P.append(dict(title="A day replayed", html=f"""
<p>This is the result of replaying seven events from 9 December 2026 with <code>python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00</code>. Each run follows the same order: read the event, collect evidence, calculate rules, write outputs, record. Where no action is needed the agent stays silent and records only the reason. Four events produced outputs, two stayed silent and one reflected a rejected approval.</p>
{day_table("en")}
<h2>Run statistics</h2>
{stats_table("en")}
<ul>
  <li>Both silent cases have a reason stored by <code>record_decision(decision="silent")</code>.</li>
  <li>The three approval interrupts (03 calendar confirmation, 05 mail send, 06 mail send) all finished normally after a decision.</li>
  <li>The only sent copy (.eml) in <code>outbox</code> comes from the approved run 05; run 06's outbox folder is empty.</li>
  <li>All runs completed with zero errors.</li>
</ul>
<h2>Example output: schedule with the marked change (run 03)</h2>
<pre class="light">{e((DAY / '03-evt-1209-003' / 'artifacts' / '일정변경점_20261211_교육운영회의.md').read_text(encoding='utf-8')[:430])}</pre>
"""))

    P.append(dict(title="Decision rules", html=f"""
<p>The core question is whether an event is new, the same, or changed. This is not left to the model's improvisation: it is computed by the rules in <code>policy.py</code>, whose 14 public functions are pinned by {F['test_passed']} regression tests (15 December 2026, {F['test_failed']} failed).</p>
<h3>1. Content fingerprint</h3>
<p>Reply prefixes (Re:, Fwd:) are removed from the subject, and only amounts, dates, places, deadlines and eligibility are extracted and normalised before a SHA-256 fingerprint is made. Values that differ on every resend, such as the message ID and received time, are excluded.</p>
{table(["Two events", "Fingerprint", "Decision"], [
    ["evt-1209-001 / evt-1209-002: “revised quote” vs “[resend] revised quote”", "same", "duplicate — nothing is created"],
    ["Same quote with only the amount changed to 1,400,000 KRW", "different", "changed — amount change detected, judged again"],
    ["Meeting place changed from Daejeon to Sejong only", "different", "changed — only the place change is extracted"],
])}
<h3>2. Three gates</h3>
{table(["Gate", "Rule"], [
    ["Duplicate", "Same as the thread's last fingerprint, or the same fingerprint was already handled by another route → duplicate"],
    ["Resolved", "With resolved_at and a recorded digest, resolved only when nothing material changed. Without a digest it is treated as new (fix for issue #1)"],
    ["Material change", "Only when one of amount, date, place, deadline or eligibility changed → changed, judged again"],
])}
<h3>3. Contest eligibility, deadline and interest filter (evt-1209-004)</h3>
{table(["Contest", "Deadline", "Eligibility", "Result"], [
    ["2027 National Student Public Records Idea Contest", "15 Dec (6 days)", "Students, graduate students", "Not recommended — ineligible"],
    ["2026 Records Management Training Content Contest", "18 Dec (9 days)", "Public-sector staff, records specialists", "Started — eligible, within 7-day lead time"],
    ["AI Records Organising Idea Contest", "14 Dec (5 days)", "Companies, corporations", "Not recommended — individuals cannot enter"],
    ["2027 Public Data Contest", "30 Dec (21 days)", "Open", "Held — outside lead time"],
])}
<h3>4. Amount, deadline and eligibility calculation, and open items</h3>
<ul>
  <li><code>check_budget</code> computes the difference and ratio between the amount and the baseline, and marks <code>needs_approval</code> when the profile's <code>approval_limit_krw</code> is exceeded or the increase exceeds 10%.</li>
  <li><code>check_deadline</code> compares days left with the profile's <code>deadline_lead_days</code>.</li>
  <li><code>check_eligibility</code> matches contest requirements against the profile's <code>eligibility</code>.</li>
  <li>A value that cannot be confirmed is never filled in; it stays as <code>[to confirm: what, with whom]</code>, for example the unconfirmed 15:00 change in the schedule note.</li>
</ul>
<div class="checks">
  <div>· Subject normalisation</div><div>· Resend fingerprint</div><div>· Amount change fingerprint</div><div>· Resolved without digest</div>
  <div>· Resolved judgment</div><div>· Duplicate judgment</div><div>· New and changed judgment</div><div>· Limit over and under</div>
  <div>· Increase ratio</div><div>· Deadline and lead time</div><div>· Eligibility gate</div><div>· Record search</div>
  <div>· Follow-up on a handled thread</div><div>· Run outputs exist</div>
</div>
"""))

    P.append(dict(title="Personalisation", html=f"""
<p>Personalisation is shown by a change in behaviour, not by wording on a screen. Changing one value in the profile produces a different output for the same revised-quote event. Running <code>python -m archive_keeper.cli compare</code> compares two profiles with the same event, the same tools and the same rules; the branch is driven by the actual result of <code>check_budget</code>, not by the scenario.</p>
{table(["Profile", "Approval limit", "check_budget result", "Action", "Output"], [
    ["A — default<br><code>data/profile.yaml</code>", "1,000,000 KRW", "240,000 KRW over · needs_approval", "Write approval request", "<code>artifacts/결재요청_…md</code>"],
    ["B — delegated limit 3,000,000<br><code>data/profile_limit300.yaml</code>", "3,000,000 KRW", "Within limit", "Write purchase order draft", "<code>drafts/발주요청초안_한빛인쇄.md</code>"],
])}
<div class="fig"><img src="shots/compare-en.png" alt="Profile comparison output"><div class="cap">The two runs in outputs/profile-compare/compare.json and profile B's purchase order draft (actual output).</div></div>
<h2>Values used for personalisation</h2>
{table(["Profile field", "Example value", "What changes"], [
    ["<code>approval_limit_krw</code>", "1,000,000", "Approval request vs purchase order draft (verified by 2 run records)"],
    ["<code>deadline_lead_days</code>", "7", "Start a contest now or look again next week (verified by tests)"],
    ["<code>eligibility</code>", "Public-sector staff, individual, adult, records specialist", "Whether an ineligible contest is recommended"],
    ["<code>interests</code>", "Records training, public data, old documents, digital archives", "Order in which four notices are reviewed"],
    ["<code>tone</code>", "Concise official style, polite, cited", "Tone of the reply draft"],
    ["<code>never_without_approval</code>", "External mail, calendar confirmation or change notice, spending or contract change", "Actions held at the approval gate"],
    ["Personal note <code>data/notes/2026-12.md</code>", "“External sending goes draft → approval → send”", "Follows the same order as earlier decisions"],
])}
<p class="small">Of these, the approval limit is the axis whose branch is confirmed by run records (compare.json). The other fields are reflected in the profile, the prompt and tests, but no separate run record was kept for each axis.</p>
"""))

    P.append(dict(title="Control and trace", html=f"""
<p>The two outbound actions (sending mail and confirming a calendar event) stop at the HumanInTheLoop approval gate. The approval request carries the recipients, subject, body and tool name as they are, and the approver answers approve or reject. No tool runs before approval; on rejection the agent reads the reason and produces an alternative output. Every run is stored in LangSmith run tree format.</p>
<h2>Approval gate (verified by run records)</h2>
{table(["Record", "Request", "Decision", "Result"], [
    ["03-act", "Schedule change → <code>confirm_calendar</code>", chip("approve"), "Calendar confirmed; change note and ICS created"],
    ["05-act", "Reply on public licence → <code>send_email</code>", chip("approve"), "Sent; one <code>outbox/*.eml</code> created"],
    ["06-rejected", "Reply on data request → <code>send_email</code>", chip("reject", "warn"), "Not executed. Approval request and follow-up created; outbox folder empty"],
])}
<h2>Representative case — evt-1209-001 revised quote</h2>
<div class="callout">
<p>When the print vendor raised a quote from 890,000 KRW to 1,240,000 KRW, Archive Keeper read contract R-1001, budget R-1003 and rule R-1004, and <code>check_budget</code> calculated that it exceeds the 1,000,000 KRW approval limit by 240,000 KRW (a 39.3% increase). It wrote an approval request and a reply draft and did not send anything. Because the 110,000 KRW budget balance cannot cover the increase, that part stays as <code>[to confirm: budget line for reallocation]</code>.</p>
</div>
<h2>Trace of one case — evt-1209-006 (rejected approval)</h2>
{table(["Step", "Content"], [
    ["Input", "Hanbit City Archives requests training material (received 10:05, requested by 11 Dec)"],
    ["Evidence read", "R-1014 division of duties: approval line staff → manager → director; external mail goes after director approval"],
    ["Tool calls (6)", f"<code>{e(seq06)}</code>"],
    ["Approval result", "reject — “External sending goes after director approval. First check whether the raw survey data contains personal information.”"],
    ["Final action", "Not sent. Approval request (<code>artifacts/결재요청_한빛시기록관_자료제공.md</code>), held draft and a de-identification follow-up"],
    ["Verification", "<code>outbox/</code> folder is empty — file evidence that nothing was sent"],
])}
<h2>Record format</h2>
<ul>
  <li><code>trace.json</code>: per run <code>id</code>, <code>parent_id</code>, <code>run_type</code> (chain/llm/tool), <code>name</code>, <code>inputs</code>, <code>outputs</code>, <code>start_time</code>, <code>end_time</code>, <code>status</code></li>
  <li><code>marks</code>: input, approval_request, approval_decision, final — events during the run with timestamps</li>
  <li><code>ledger.json</code>: thread state, content fingerprints, decisions, approvals and sending history — the basis for duplicate and materiality checks on the next event</li>
</ul>
"""))

    P.append(dict(title="Run records and trust label", html=f"""
<p>For the required minimum of five key run records, <code>records/</code> holds eight files (seven for the day and one for the profile comparison). Each file contains the input text, decision and evidence, a summary of tool calls, output content and the final message. The eight files under <code>records/</code> are replay runs. Seven live runs (2026-12-20, <code>gemini-3.1-pro-preview</code>, paid Tier 1) are in <code>records_live/</code>.</p>
{records_table("en")}
<h2>Trust label (AI-TFL)</h2>
<p>Like a nutrition label, each claim of this submission carries a grade. The label is computed from the repository by <code>tools/claims_measure.py</code> into <code>docs/claims.json</code>: overall grade <b>B</b> (lowest E), 6 claims and 3 unmeasured items.</p>
{claims_table("en")}
<h3>Unmeasured (no penalty)</h3>
<ul class="small">
  <li>Time saved on real institutional data (25–40 min → 30 s): estimate on synthetic data, not measured</li>
  <li>Integration success rate with real mail and calendar systems: sandbox adapter only, not integrated</li>
  <li>Judgement accuracy of free reasoning (--mode live): no sample run yet</li>
</ul>
<h2>Retracted and held items (3 reviewed: 2 corrected, 1 held, 0 withdrawn)</h2>
{retracted_table("en")}
<p class="small">Corrections made after outside feedback are recorded — see issue #1 (Matt Abate, LangChain). Source: <code>docs/retracted.json</code>, <code>docs/retracted.md</code>.</p>
"""))

    P.append(dict(title="Reproduction and limits", html=f"""
<p>The same results can be reproduced without any API key. In replay mode only the model responses follow the order in <code>scenarios/</code>; tool execution, calculation, the approval gate and output generation are performed by real code. What was not verified is listed under limits below.</p>
<h2>Commands</h2>
<pre>git clone https://github.com/changgi/archive-keeper &amp;&amp; cd archive-keeper
pip install -r requirements.txt
export PYTHONPATH=src
python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00      # replay 7 events
python -m archive_keeper.cli compare --now 2026-12-09T12:00:00+09:00  # compare profiles
python -m pytest -q tests                                             # {F['test_passed']} passed
python submissions/langchain-personal-agent-2026/replay.py            # replay check

# live model and LangSmith tracing (needs a key)
cp .env.example .env    # enter ANTHROPIC_API_KEY etc.
python -m archive_keeper.cli day --mode live --model anthropic:claude-sonnet-4-5</pre>
<h2>Repository layout</h2>
{table(["Path", "Content"], [
    ["<code>src/archive_keeper/agent.py</code>", "Deep Agents assembly, prompt, interrupt_on approval gate"],
    ["<code>src/archive_keeper/policy.py</code>", "Fingerprints, duplicate and material change, limit/deadline/eligibility rules"],
    ["<code>src/archive_keeper/tools.py</code> · <code>trace.py</code>", "16 tools (8/3/3/2) · callbacks to LangSmith run tree format"],
    ["<code>data/profile.yaml</code> · <code>data/records/</code> (15) · <code>events</code> (7)", "Single source of personalisation · sample records · one day of events"],
    ["<code>outputs/day-2026-12-09/</code>", "Outputs, 7 traces and results, ledger, outbox"],
    ["<code>docs/claims.json</code> · <code>retracted.json</code>", "Trust label · retracted and held items"],
    ["<code>submissions/langchain-personal-agent-2026/</code>", "Description, demo videos, run records, replay script"],
])}
<h2>Known limits</h2>
{table(["Limit", "Detail"], [
    ["Synthetic data", "All names, organisations and document numbers are fictional (Hanbit Archives); no real record is included"],
    ["Sandbox adapters", "Sending goes to outbox/*.eml and calendar confirmation to artifacts/*.ics. Real systems need adapter replacement, not included here"],
    ["Replay decisions", "Model response order follows scenarios/. Free reasoning is only in --mode live — 7 live records from 2026-12-20 are in records_live/"],
    ["Attachments", "PDF and HWP attachments are referenced by name only. Parsing a quote document is out of scope"],
    ["Approval UI", "The approver is set in the scenario file. A real app or messenger approval button is a next step"],
    ["Local sLLM", "An OpenAI-compatible local endpoint (ARCHIVE_KEEPER_BASE_URL) is coded and documented in docs/OFFLINE_LOCAL_SLLM.md, but was not executed"],
])}
<h2>Next steps</h2>
<ol>
  <li>Real integration: replace document management, mail and calendar adapters. The approval gate and ledger format stay.</li>
  <li>Approval UI: approve, reject or edit-and-run on a mobile card.</li>
  <li>Attachment parsing: extract amounts and items from quote PDFs and HWP files.</li>
</ol>
"""))
    return P


# ---------------------------------------------------------------------------
# 렌더링
# ---------------------------------------------------------------------------
def build_html(pages: list[dict], lang: str) -> str:
    sections = []
    for i, p in enumerate(pages, start=1):
        if p.get("cls") == "cover":
            inner = p["html"]
        else:
            inner = f'<div class="kicker">기록지기 · 2026 LangChain Personal Agent Hackathon</div><h1 class="title">{e(p["title"])}</h1>{p["html"]}' if lang == "ko" else \
                    f'<div class="kicker">Archive Keeper · 2026 LangChain Personal Agent Hackathon</div><h1 class="title">{e(p["title"])}</h1>{p["html"]}'
        sections.append(page(inner, lang, i, p.get("cls", "")))
    return f'<!doctype html><html lang="{lang}" class="{lang}"><head><meta charset="utf-8"><title>Archive Keeper — description ({lang})</title><style>{CSS}</style></head><body class="{lang}">{"".join(sections)}</body></html>'


def main() -> None:
    from playwright.sync_api import sync_playwright
    import fitz

    SHOTS.mkdir(parents=True, exist_ok=True)
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for lang, pages, out in (("ko", pages_ko(), SUB / "description.pdf"), ("en", pages_en(), SUB / "description.en.pdf")):
            html = build_html(pages, lang)
            hp = BUILD / f"description.{lang}.html"
            hp.write_text(html, encoding="utf-8")
            pg = browser.new_page(viewport={"width": 794, "height": 1123})
            pg.goto(hp.as_uri())
            pg.wait_for_timeout(300)
            over = pg.evaluate("""() => [...document.querySelectorAll('.page')].map((p,i)=>({page:i+1, over:p.scrollHeight-p.clientHeight, h:p.scrollHeight}))""")
            pg.pdf(path=str(out), format="A4", print_background=True, prefer_css_page_size=True)
            pg.close()
            doc = fitz.open(str(out))
            pages_png = []
            for idx, page_obj in enumerate(doc):
                pix = page_obj.get_pixmap(dpi=72)
                pth = SHOTS / f"desc-{lang}-p{idx+1:02d}.png"
                pix.save(str(pth))
                pages_png.append(str(pth))
            # contact sheet 2 x 5
            from PIL import Image
            ims = [Image.open(p) for p in pages_png]
            w, h = ims[0].size
            sheet = Image.new("RGB", (w * 5, h * 2), "white")
            for i, im in enumerate(ims[:10]):
                sheet.paste(im, ((i % 5) * w, (i // 5) * h))
            sheet.save(SHOTS / f"desc-{lang}-sheet.jpg", quality=80)
            results[lang] = {"pdf_pages": len(doc), "overflow": [o for o in over if o["over"] > 1], "pdf": str(out)}
        browser.close()
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
