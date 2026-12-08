"""3분 시연 영상 빌드 — 실제 실행 산출물을 화면으로 캡처해 내레이션과 합칩니다.

요구사항: ffmpeg, playwright(chromium), gTTS
실행: python scripts/build_video.py
결과: docs/기록지기_시연영상.mp4
"""

from __future__ import annotations

import html
import re
import json
import subprocess
import tempfile
from pathlib import Path

from gtts import gTTS
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DAY = ROOT / "outputs" / "day-2026-12-09"
CMP = ROOT / "outputs" / "profile-compare"
OUT = ROOT / "docs" / "기록지기_시연영상.mp4"

W, H = 1920, 1080


def read(path: Path, limit: int | None = None) -> str:
    text = path.read_text(encoding="utf-8")
    return text[:limit] if limit else text


def esc(text: str) -> str:
    return html.escape(text)



def _inline(text: str) -> str:
    """**굵게**·`코드` 표시를 화면용 HTML로 바꿉니다."""
    out = esc(text)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"`(.+?)`", r"<span class='code'>\1</span>", out)
    return out


def md_doc(md: str) -> str:
    """마크다운 문서를 읽기 좋은 화면으로(영상용)."""
    html_lines = []
    for line in md.splitlines():
        raw = line.rstrip()
        if not raw.strip():
            html_lines.append("<div style='height:9px'></div>")
        elif raw.startswith("## "):
            html_lines.append(f"<div class='dh'>{_inline(raw[3:])}</div>")
        elif raw.startswith("# "):
            html_lines.append(f"<div class='dh1'>{_inline(raw[2:])}</div>")
        elif raw.lstrip().startswith("- "):
            html_lines.append(f"<div class='li'>· {_inline(raw.lstrip()[2:])}</div>")
        else:
            html_lines.append(f"<div>{_inline(raw)}</div>")
    return "<div class='doc'>" + "".join(html_lines) + "</div>"


def md_table(md: str) -> str:
    """마크다운 표를 HTML 표로 바꿉니다(영상 화면용). 표가 없으면 코드 블록으로 출력합니다."""
    rows = [l for l in md.splitlines() if l.strip().startswith("|")]
    rows = [r for r in rows if not set(r.replace("|", "").strip()) <= set("-: ")]
    if len(rows) < 2:
        return f"<div class='doc'>{esc(md)}</div>"
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], cells[1:]
    return (
        "<table><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr>"
        + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in row) + "</tr>" for row in body)
        + "</table>"
    )


def frame(section: str, title: str, left_html: str, right_html: str = "", dark: bool = False) -> str:
    bg = "#101a17" if dark else "#f7f5ef"
    fg = "#f3efe4" if dark else "#1a1a18"
    accent = "#c9b48a" if dark else "#16352b"
    right = f'<div class="screen">{right_html}</div>' if right_html else ""
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
    html,body{{margin:0;width:{W}px;height:{H}px;background:{bg};color:{fg};
      font-family:"Noto Sans KR","Noto Sans CJK KR",sans-serif;}}
    .wrap{{display:flex;height:{H}px;padding:74px 84px;gap:54px;box-sizing:border-box;align-items:center}}
    .left{{flex:{'1' if right_html else '1'};max-width:{'760px' if right_html else '1400px'}}}
    .sec{{font-size:22px;letter-spacing:.22em;color:{accent};text-transform:uppercase;margin-bottom:26px}}
    h1{{font-family:"Noto Serif KR","Noto Serif CJK KR",serif;font-size:{'82px' if not right_html else '54px'};
      line-height:1.22;margin:0 0 30px;color:{'#f3efe4' if dark else '#16352b'}}}
    .body{{font-size:26px;line-height:1.75;color:{'#d9d2c2' if dark else '#33332e'}}}
    table{{border-collapse:collapse;width:100%;font-size:22px;margin-top:10px}}
    th,td{{border-bottom:1px solid {'#3a4742' if dark else '#ddd8cc'};padding:11px 14px;text-align:left;vertical-align:top}}
    th{{color:{accent};font-weight:600}}
    .tag{{display:inline-block;border:1px solid {accent};border-radius:10px;padding:2px 14px;font-size:19px}}
    .screen{{flex:1;background:#fffdf8;border-radius:18px;padding:38px 42px;height:820px;overflow:hidden;
      box-shadow:0 24px 60px rgba(0,0,0,.18);color:#1a1a18}}
    .screen h2{{font-family:"Noto Serif KR",serif;font-size:30px;margin:0 0 20px;color:#16352b}}
    .doc{{font-size:20px;line-height:1.66;color:#2b2b26}}\n    .doc .dh{{font-weight:700;color:#16352b;margin-top:8px}}\n    .doc .dh1{{font-family:"Noto Serif KR",serif;font-size:24px;font-weight:700;color:#16352b;margin-bottom:10px}}\n    .doc .code{{font-family:"Noto Sans Mono CJK KR",monospace;font-size:18px;background:#f1eee6;padding:1px 5px;border-radius:4px}}
    .badge{{display:inline-block;font-size:18px;padding:4px 12px;border-radius:8px;background:#e8efe9;color:#16352b;margin-right:8px}}
    .bad{{background:#fbe9e3;color:#a8442a}}
    .kpi{{font-family:"Noto Serif KR",serif;font-size:64px;color:#16352b}}
    .kpi-label{{font-size:20px;color:#6b6659}}
    .grid{{display:flex;gap:40px;margin-top:26px}}
    </style></head><body><div class="wrap">
    <div class="left"><div class="sec">{esc(section)}</div><h1>{esc(title)}</h1><div class="body">{left_html}</div></div>
    {right}</div></body></html>"""


def build_scenes() -> list[dict]:
    approval = read(DAY / "01-evt-1209-001" / "artifacts" / "결재요청_교육_교재_인쇄_계약금액_변경_890_000원_1_240_000원_.md", 1500)
    sched = read(DAY / "03-evt-1209-003" / "artifacts" / "일정변경점_20261211_교육운영회의.md", 1200)
    trace06 = read(DAY / "06-evt-1209-006" / "trace.md")
    marks = [line for line in trace06.splitlines() if "approval" in line][:3]
    compare = read(CMP / "compare.md")

    rows = json.loads((DAY / "day-summary.json").read_text(encoding="utf-8")) if (DAY / "day-summary.json").exists() else None
    day_rows = [
        ("1", "수정 견적 1,240,000원", "행동", "결재 요청서 + 회신 초안"),
        ("2", "같은 견적 재전송", "침묵", "—"),
        ("3", "회의 장소·시간 변경 전달", "정정", "변경점 일정표 + ICS"),
        ("4", "공모 알림 4건", "선별", "체크리스트 1건"),
        ("5", "자료 사용 협조 요청", "승인", "회신 초안 + 발송"),
        ("6", "자료 제공 협조 요청", "거절", "결재 요청서"),
        ("7", "월간 뉴스레터", "침묵", "—"),
    ]
    day_table = "<table><tr><th>#</th><th>도착한 것</th><th>판단</th><th>결과</th></tr>" + "".join(
        f"<tr><td>{n}</td><td>{esc(item)}</td><td><span class='tag'>{esc(tag)}</span></td><td>{esc(out)}</td></tr>"
        for n, item, tag, out in day_rows
    ) + "</table>"

    return [
        dict(
            section="2026 LangChain Personal Agent Hackathon",
            title="기록지기",
            left="<p>기록관의 하루를 대신 읽고,<br>근거를 붙여 다음 단계까지 준비하는<br>개인 에이전트</p>"
                 "<div class='grid'><div><div class='kpi'>7</div><div class='kpi-label'>하루 이벤트 실행 기록</div></div>"
                 "<div><div class='kpi'>2</div><div class='kpi-label'>승인 관문</div></div>"
                 "<div><div class='kpi'>11</div><div class='kpi-label'>판단 규칙 테스트</div></div></div>",
            narration="기록관리 담당자의 하루를 대신 읽는 개인 에이전트, 기록지기입니다. "
                      "도착한 메일과 공지를 원문과 규정에 비추어 판단하고, 다음 단계까지 준비해 둡니다.",
            dark=True,
        ),
        dict(
            section="01 문제",
            title="확인 노동이 하루를 먹는다",
            left="<p>수정 견적 하나에도 원 계약서·예산·규정을 다시 찾습니다.<br>"
                 "건당 25분에서 40분. 같은 메일은 또 열어 보고,<br>자격 미달 공모도 다시 읽습니다.</p>"
                 "<p>문제는 일이 아니라 <b>매번 다시 확인하는 일</b>입니다.</p>",
            narration="기록관의 하루는 확인 노동입니다. 수정 견적 하나에도 원 계약서와 예산, 규정을 다시 찾아야 하고, "
                      "이 확인에만 건당 이십오 분에서 사십 분이 듭니다. 같은 메일은 또 열어 보고, 자격이 맞지 않는 공모도 다시 읽습니다.",
            dark=False,
        ),
        dict(
            section="02 하루 재생",
            title="일곱 건 중 두 건은 조용히 넘긴다",
            left=day_table,
            narration="기록지기는 하루 일곱 건을 받아, 두 건은 조용히 넘기고 다섯 건은 바로 쓸 수 있는 문서로 바꿉니다. "
                      "결재 요청서, 정정된 일정표, 제출 체크리스트, 근거가 붙은 회신 초안입니다.",
            dark=False,
        ),
        dict(
            section="03 정상 작동",
            title="한도를 넘으면 결재 요청서까지",
            left="<p>89만 원이던 견적이 <b>124만 원</b>으로 올라왔습니다.<br>"
                 "원 계약서, 예산 잔액 11만 원, 재결재 규정을 조회하고<br>"
                 "<b>24만 원 초과</b>를 계산합니다.</p>"
                 "<p>결재 요청서와 업체 회신 초안을 만들고,<br><b>발송은 하지 않습니다.</b></p>"
                 "<p style='font-size:22px;color:#6b6659'>도구 12회 · 근거 3건(R-1001·R-1003·R-1004)</p>",
            right=f"<h2>산출물 — 결재 요청서</h2>{md_doc(approval)}",
            narration="먼저 정상 작동입니다. 팔십구만 원이던 견적이 백이십사만 원으로 올라왔습니다. "
                      "원 계약서와 예산 잔액, 재결재 규정을 조회한 뒤, 한도를 이십사만 원 넘는다고 계산하고 결재 요청서를 만듭니다. "
                      "발송은 하지 않습니다.",
            dark=False,
        ),
        dict(
            section="04 정정",
            title="구두 전달과 공지를 대조한다",
            left="<p>“장소가 세종청사로, 시간도 15시로 바뀐 것 같다”는 전달.</p>"
                 "<p>확정 공지를 확인하니 장소는 바뀌었지만 <b>시간 변경은 없습니다.</b></p>"
                 "<p>일정은 확정 공지대로 고치고, 15시 변경설은 <b>[확인 필요]</b>로 남깁니다.</p>"
                 "<p style='font-size:22px;color:#6b6659'>추측으로 채우지 않는 것이 판단의 일부입니다.</p>",
            right=f"<h2>산출물 — 변경점 표시 일정표</h2>{md_table(sched)}",
            narration="다음은 정정 장면입니다. 장소가 바뀌었다는 전달을 받으면 확정 공지와 대조합니다. "
                      "장소는 바뀌었지만 전달에 있던 십오 시 변경은 공지에 없습니다. "
                      "그래서 시각은 바꾸지 않고 확인 필요로 남깁니다.",
            dark=False,
        ),
        dict(
            section="05 통제",
            title="승인이 거절되면 보내지 않는다",
            left="<p>대외 발송과 일정 확정은 승인 관문을 지납니다.</p>"
                 "<p>승인자는 전문을 보고 판단합니다.<br>거절하면 도구는 실행되지 않고,<br>"
                 "에이전트는 <b>결재 요청서와 후속 할 일</b>로 바꿉니다.</p>"
                 "<p style='font-size:22px;color:#6b6659'>검증: outbox 폴더가 비어 있음</p>",
            right="""<h2>승인 카드 — send_email</h2>
              <table>
                <tr><th style='width:26%'>요청</th><td>한빛시기록관에 회신 메일 발송</td></tr>
                <tr><th>받는 사람</th><td>support@hanbitcity.example</td></tr>
                <tr><th>제목</th><td>[회신] 교육 운영 자료 협조 요청 건</td></tr>
                <tr><th>결정</th><td><span class='badge bad'>reject</span> 대외 발송은 부서장 결재 후. 개인정보 포함 여부 확인 필요</td></tr>
                <tr><th>결과</th><td>발송되지 않음 · 대신 <b>결재 요청서</b>와 후속 할 일 생성</td></tr>
                <tr><th>검증</th><td><span class='badge'>outbox/ 비어 있음</span> <span class='badge'>trace.json · approval_decision</span></td></tr>
              </table>
              <div class='doc' style='margin-top:26px;font-size:17px'>06-evt-1209-006/trace.md · 07:58:20 approval_decision → reject</div>""",
            narration="외부 발송은 승인 관문을 지납니다. 승인되면 발송하고, 거절되면 보내지 않습니다. "
                      "거절 사유를 읽고 결재 요청서와 후속 할 일로 바꿉니다. 발송 폴더가 비어 있는 것으로 확인됩니다.",
            dark=False,
        ),
        dict(
            section="06 개인화",
            title="같은 사건, 다른 설정, 다른 행동",
            left="<p>결재 한도를 100만 원에서 300만 원으로 바꾸면,<br>같은 견적에 대해 다른 산출물이 나옵니다.</p>"
                 "<p style='font-size:22px;color:#6b6659'>같은 시나리오·같은 도구·같은 규칙. 분기는 도구의 실제 계산 결과로.</p>",
            right=f"<h2>profile-compare/compare.md</h2>{md_table(compare)}"
                  "<div style='margin-top:26px'><span class='badge'>A · 한도 100만 → 결재 요청서</span>"
                  "<span class='badge'>B · 한도 300만 → 발주 초안</span></div>",
            narration="개인화는 행동으로 증명합니다. 결재 한도를 백만 원에서 삼백만 원으로 바꾸면, 같은 견적에 대해 결재 요청서 대신 발주 초안이 나옵니다.",
            dark=False,
        ),
        dict(
            section="기록지기",
            title="확인하고, 만들고, 건드리지 않을 것은 두고 온다",
            left="<p>Python · LangChain Deep Agents · LangSmith<br>"
                 "github.com/changgi/archive-keeper</p>"
                 "<p style='font-size:24px;color:#c9b48a'>팀 창기창기 · 송창기</p>",
            narration="확인하고, 만들고, 건드리지 않을 것은 건드리지 않습니다. 기록지기였습니다.",
            dark=True,
        ),
    ]


def render_frames(scenes: list[dict], work: Path) -> list[Path]:
    paths = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for i, sc in enumerate(scenes):
            hp = work / f"scene{i:02d}.html"
            hp.write_text(frame(sc["section"], sc["title"], sc["left"], sc.get("right", ""), sc.get("dark", False)),
                          encoding="utf-8")
            page.goto(hp.as_uri())
            page.wait_for_timeout(250)
            shot = work / f"scene{i:02d}.png"
            page.screenshot(path=str(shot))
            paths.append(shot)
        browser.close()
    return paths


def tts(scenes: list[dict], work: Path) -> list[Path]:
    cache = ROOT / "build" / "video-audio"
    cache.mkdir(parents=True, exist_ok=True)
    out = []
    for i, sc in enumerate(scenes):
        mp3 = cache / f"nar{i:02d}.mp3"
        if not mp3.exists() or mp3.stat().st_size < 2000:
            gTTS(sc["narration"], lang="ko").save(str(mp3))
        out.append(mp3)
    return out


def duration(path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def assemble(frames: list[Path], audios: list[Path], work: Path) -> Path:
    segs = []
    for i, (img, aud) in enumerate(zip(frames, audios)):
        dur = duration(aud) + 1.4
        seg = work / f"seg{i:02d}.mp4"
        fade_out = max(0.0, dur - 0.7)
        vf = f"scale={W}:{H},fade=t=in:st=0:d=0.6,fade=t=out:st={fade_out:.2f}:d=0.7,format=yuv420p"
        subprocess.run(
            ["ffmpeg", "-y", "-loop", "1", "-i", str(img), "-i", str(aud),
             "-af", f"adelay=500|500,apad=pad_dur=0.9",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30",
             "-c:a", "aac", "-b:a", "160k", "-t", f"{dur:.2f}", "-vf", vf, str(seg)],
            check=True, capture_output=True,
        )
        segs.append(seg)
    listfile = work / "concat.txt"
    listfile.write_text("\n".join(f"file '{s}'" for s in segs), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
         "-c", "copy", "-movflags", "+faststart", str(OUT)],
        check=True, capture_output=True,
    )
    return OUT


def main() -> None:
    import sys

    OUT.parent.mkdir(parents=True, exist_ok=True)
    scenes = build_scenes()
    if "--tts-only" in sys.argv:
        audios = tts(scenes, Path(tempfile.gettempdir()))
        print(json.dumps({"tts": [str(a) for a in audios], "total_s": round(sum(duration(a) for a in audios), 1)},
                         ensure_ascii=False))
        return
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        frames = render_frames(scenes, work)
        audios = tts(scenes, work)
        out = assemble(frames, audios, work)
    print(json.dumps({"video": str(out), "duration_s": round(duration(out), 1),
                      "scenes": len(scenes)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
