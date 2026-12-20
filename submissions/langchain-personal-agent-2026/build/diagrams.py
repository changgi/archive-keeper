#!/usr/bin/env python3
"""설명서와 영상이 함께 쓰는 구조도 SVG."""
from __future__ import annotations

from html import escape


def structure_svg(lang: str = "ko", compact: bool = False) -> str:
    ko = lang == "ko"
    T = {
        "inputs": ("입력", "Inputs"),
        "profile": ("사용자 프로필", "User profile"),
        "profile_sub": ("profile.yaml", "profile.yaml"),
        "records": ("기록물 색인", "Record index"),
        "records_sub": ("records/ 15건", "records/ 15 files"),
        "events": ("이벤트", "Events"),
        "events_sub": ("events/ 7건", "events/ 7 items"),
        "agent": ("Deep Agents (create_deep_agent)", "Deep Agents (create_deep_agent)"),
        "plan": ("계획  write_todos", "Plan  write_todos"),
        "read": ("읽기 8", "Read 8"),
        "read_list": (
            "read_event · list_inbox · check_materiality · search_archive · get_record · get_profile · get_memory_notes · read_calendar",
            "read_event · list_inbox · check_materiality · search_archive · get_record · get_profile · get_memory_notes · read_calendar",
        ),
        "read_list_c": ("원문 · 받은함 · 중복 판정 · 기록 검색 · 원문 조회 · 프로필 · 메모 · 일정",
                       "event · inbox · materiality · archive search · record · profile · notes · calendar"),
        "calc": ("계산 3", "Calculate 3"),
        "calc_list": ("check_budget · check_deadline · check_eligibility", "check_budget · check_deadline · check_eligibility"),
        "out": ("산출·기록 3", "Write 3"),
        "out_list": ("save_artifact · prepare_approval_doc · record_decision", "save_artifact · prepare_approval_doc · record_decision"),
        "ext": ("외부 행동 2 (승인 관문 뒤)", "External 2 (behind approval gate)"),
        "ext_list": ("send_email · confirm_calendar", "send_email · confirm_calendar"),
        "gate": ("HumanInTheLoop 승인 관문  interrupt", "HumanInTheLoop approval gate  interrupt"),
        "gate_sub": ("approve → 실행   reject → 실행 안 함, 대안 산출물", "approve → run   reject → not run, alternative output"),
        "res1": ("산출물", "Outputs"),
        "res1_sub": ("결재 요청서 · 일정표(ICS) · 체크리스트 · 회신 초안", "approval request · schedule (ICS) · checklist · reply draft"),
        "res2": ("ledger.json", "ledger.json"),
        "res2_sub": ("스레드 상태 · 결정 · 승인", "thread state · decisions · approvals"),
        "res3": ("trace.json · trace.md", "trace.json · trace.md"),
        "res3_sub": ("LangSmith run tree 형식 실행 기록", "run record in LangSmith run tree format"),
    }

    def t(k: str) -> str:
        return escape(T[k][0 if ko else 1])

    W, H = 1120, 590
    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
             f'font-family="\'Noto Sans KR\',\'Noto Sans CJK KR\',sans-serif">')
    s.append('<defs><marker id="ar" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">'
             '<path d="M0,0 L9,4.5 L0,9 z" fill="#64748b"/></marker></defs>')
    s.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f8fafc"/>')
    # top row: three inputs
    boxes = [(20, "profile", "profile_sub"), (395, "records", "records_sub"), (770, "events", "events_sub")]
    for x, k, sub in boxes:
        s.append(f'<rect x="{x}" y="18" width="330" height="66" rx="10" fill="#ffffff" stroke="#94a3b8" stroke-width="1.5"/>')
        s.append(f'<text x="{x+165}" y="47" text-anchor="middle" font-size="18" font-weight="700" fill="#0f172a">{t(k)}</text>')
        s.append(f'<text x="{x+165}" y="69" text-anchor="middle" font-size="14" fill="#475569">{t(sub)}</text>')
        s.append(f'<line x1="{x+165}" y1="84" x2="{x+165}" y2="110" stroke="#64748b" stroke-width="1.5" marker-end="url(#ar)"/>')
    # agent container
    s.append('<rect x="20" y="112" width="1080" height="284" rx="14" fill="#ffffff" stroke="#1e40af" stroke-width="2"/>')
    s.append(f'<rect x="20" y="112" width="1080" height="40" rx="14" fill="#1e40af"/>')
    s.append(f'<text x="40" y="139" font-size="18" font-weight="700" fill="#ffffff">{t("agent")}</text>')
    s.append(f'<text x="1070" y="139" text-anchor="end" font-size="15" fill="#dbeafe">{t("plan")}</text>')
    # tool rows
    lsz = 19 if compact else 14.5
    rsz = 18 if compact else 16
    rows = [("read", "read_list_c" if compact else "read_list", 168), ("calc", "calc_list", 226), ("out", "out_list", 284)]
    for name, lst, y in rows:
        s.append(f'<rect x="40" y="{y}" width="140" height="40" rx="8" fill="#eff6ff" stroke="#93c5fd"/>')
        s.append(f'<text x="110" y="{y+27}" text-anchor="middle" font-size="{rsz}" font-weight="700" fill="#1e3a8a">{t(name)}</text>')
        s.append(f'<text x="196" y="{y+27}" font-size="{lsz}" fill="#1e293b">{t(lst)}</text>')
    # approval gate row
    s.append('<rect x="40" y="336" width="620" height="46" rx="8" fill="#fef3c7" stroke="#d97706"/>')
    s.append(f'<text x="56" y="355" font-size="{16 if compact else 15}" font-weight="700" fill="#92400e">{t("gate")}</text>')
    s.append(f'<text x="56" y="375" font-size="{14.5 if compact else 13}" fill="#92400e">{t("gate_sub")}</text>')
    s.append('<rect x="676" y="336" width="404" height="46" rx="8" fill="#f1f5f9" stroke="#cbd5e1"/>')
    s.append(f'<text x="692" y="355" font-size="{15 if compact else 14}" font-weight="700" fill="#334155">{t("ext")}</text>')
    s.append(f'<text x="692" y="375" font-size="{14.5 if compact else 13}" fill="#475569">{t("ext_list")}</text>')
    # bottom outputs
    outs = [(20, "res1", "res1_sub"), (395, "res2", "res2_sub"), (770, "res3", "res3_sub")]
    for x, k, sub in outs:
        s.append(f'<line x1="{x+165}" y1="396" x2="{x+165}" y2="424" stroke="#64748b" stroke-width="1.5" marker-end="url(#ar)"/>')
        s.append(f'<rect x="{x}" y="426" width="330" height="78" rx="10" fill="#f0fdf4" stroke="#4ade80" stroke-width="1.5"/>')
        s.append(f'<text x="{x+165}" y="458" text-anchor="middle" font-size="17" font-weight="700" fill="#14532d">{t(k)}</text>')
        s.append(f'<text x="{x+165}" y="484" text-anchor="middle" font-size="13" fill="#166534">{t(sub)}</text>')
    # caption
    cap = ("재현 모드: 모델 응답만 시나리오대로 재생. 도구 실행·계산·승인 관문·산출물·기록은 실제 코드."
           if ko else
           "Replay mode: only model responses are scripted. Tool calls, calculations, the approval gate, outputs and records run in real code.")
    if not compact:
        s.append(f'<text x="560" y="546" text-anchor="middle" font-size="15" fill="#475569">{escape(cap)}</text>')
    s.append('</svg>')
    return "\n".join(s)


if __name__ == "__main__":
    import sys
    print(structure_svg(sys.argv[1] if len(sys.argv) > 1 else "ko"))
