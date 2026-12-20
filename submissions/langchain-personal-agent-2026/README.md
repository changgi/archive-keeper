# 기록지기

**한국어** | [English](README.en.md)

도착한 메일과 공지를 원문과 규정에 비추어 판단하고, 결재 요청서·일정표·체크리스트·회신 초안을 만들어 두는 Deep Agents 기반 개인 에이전트입니다.

팀명: **창기창기**

![실제 실행 출력](build/shots/cover-ko.png)

> **대회 제출작.** 본 산출물은 LangChain KR(랭체인코리아)이 주최하고 AIFactory(인공지능팩토리)가 주관하는 “2026 LangChain Personal Agent Hackathon”에 제출하기 위해 작성했습니다.

| 항목 | 내용 |
|---|---|
| 대회 | [2026 LangChain Personal Agent Hackathon](https://aifactory.space/ko/competitions/9326) (AIFactory 9326) |
| 주최·주관 | LangChain KR(랭체인코리아) 주최, AIFactory(인공지능팩토리) 주관 |
| 과제 | LangChain Deep Agents 로 한 사람의 업무를 돕는 개인 에이전트 구현 |
| 대회 주제 | “내가 매번 묻지 않아도 무엇을 해야 하는지 알아차리고, 실제로 도움이 되는 다음 단계까지 준비할 수 있는가?” |
| 구현 내용 | 도착한 이벤트를 원문·기록물·프로필에 비추어 판단하고, 다음 단계 문서를 만들어 두며, 외부로 나가는 행동은 승인 관문에서 멈춤 |
| 마감 | 2026-12-22 20:00 KST (일정 연장 반영) |

## 개요

기록지기는 공공기관 기록물 담당 주무관 한 사람을 위한 개인 에이전트입니다. 하루 동안 도착한 메일, 전달 메시지, 공모 알림, 뉴스레터를 받아 원문과 기록물 색인, 사용자 프로필을 대조해 지금 필요한 행동이 있는지 판단합니다. 행동이 필요하면 결재 요청서, 변경점이 표시된 일정표, 제출 체크리스트, 근거 각주가 붙은 회신 초안을 실제 파일로 만들고, 필요 없으면 아무것도 만들지 않은 채 이유만 기록합니다. 예제는 합성 데이터(가상 기관 한빛기록원)로 2026년 12월 9일 하루치 이벤트 7건을 재현 모드로 실행한 결과입니다. 7건 중 4건은 산출물을 만들었고, 2건은 침묵했으며, 1건은 승인 거절을 반영했습니다.

### 서비스 개요

| 항목 | 내용 |
|---|---|
| 주요 기능 | 하루 이벤트 재생, 원문·근거 조회, 중복·중요도 판단, 금액 한도·마감·자격 계산, 산출물 생성, 승인 관문, 실행 기록 |
| 입력 | 이벤트 7건, 기록물 색인 15건, 사용자 프로필 2종 |
| 판단 | Deep Agents 도구 16개(읽기 8, 계산 3, 산출·기록 3, 외부 행동 2)와 `policy.py` 규칙 |
| 통제 | `send_email`·`confirm_calendar` 는 HumanInTheLoop 승인 뒤에만 실행. 거절하면 보내지 않고 대안 산출물로 전환 |
| 재현 | API 키 없이 재현 모드(`--mode replay`)로 같은 판단 궤적과 산출물을 다시 만듦 |

### 대회 주제

> 내가 매번 묻지 않아도 무엇을 해야 하는지 알아차리고, 실제로 도움이 되는 다음 단계까지 준비할 수 있는가?

- **알아차림**: 이벤트 원문을 이전 결정(`ledger.json`)과 대조해 새 정보와 중요 변화만 처리하고, 중복과 뉴스레터는 이유를 남기고 침묵합니다.
- **다음 단계**: 결재 요청서, 일정표(ICS), 제출 체크리스트, 회신 초안을 만들고 외부로 나가는 행동은 승인 관문 앞에서 멈춥니다.

### 요구 사항별 구현 내용

| 요구 사항 | 구현 내용 | 쪽 |
|---|---|---|
| 사용자 | 공공기관 기록물 담당 주무관 한 사람. 프로필의 한도·리드타임·자격·관심·문체·승인 원칙으로 개인화 | 7 |
| 입력 | 하루치 이벤트 7건과 기록물 색인 15건. 재현 모드는 `scenarios/` 의 모델 응답 순서를 재생 | 3, 6 |
| 판단 | Deep Agents 가 도구 16개로 원문과 근거를 조회하고, 금액·마감·자격은 `policy.py` 가 계산 | 4, 6 |
| 결과 | 결재 요청서, 변경점 표시 일정표와 ICS, 제출 체크리스트, 근거 각주가 붙은 회신 초안 | 5, 8 |
| 통제 | 외부 발송과 일정 확정은 승인 뒤에만 실행. 거절하면 대안 산출물로 전환 | 8 |
| 기록 | `ledger.json`, `trace.json`(LangSmith run tree 형식), `trace.md`, `records/` 8건 | 8, 9 |

### 결과 요약

| 항목 | 측정값 |
|---|---|
| 하루 재생 | 이벤트 7건: 행동 4, 침묵 2, 승인 거절 1. 도구 호출 52회, 모델 호출 60회, 승인 중단 3건, 오류 0건 |
| 회귀 테스트 | 14건 통과, 실패 0건 (pytest, 2026-12-15) |
| 도구 | Deep Agents 도구 16개 (읽기 8, 계산 3, 산출·기록 3, 외부 행동 2) |
| 근거 기록물 | 예제 기록물 15건 (계약·예산·규정·공지·공모·선례) |
| 개인화 | 같은 수정 견적, 결재 한도 1,000,000원이면 결재 요청서 / 3,000,000원이면 발주 요청 초안 |
| 신뢰 라벨 | AI-TFL 종합 등급 B(최저 E), claim 6건, 측정불가 3건, 철회·보류 3건 |
| 실행 기록 | `records/` 8건(재현) + `records_live/` 7건(실모델 2026-12-20) |

## 제출 자료

- **설명서(10쪽)**: [한국어](description.pdf), [English](description.en.pdf)
- **시연 영상(음성 해설·자막)**: [한국어 demo.mp4](demo.mp4) 2분 25초(145.4초), [English demo.en.mp4](demo.en.mp4) 2분 17초(137.2초). 음성 해설은 제품 `speech` CLI 로 문장별 합성(한국어 `ko-kr-storyteller-9`, 영어 `Aoede`)했고, 자막은 나레이션 문장 그대로입니다. 화면은 모두 재현 모드 실행 출력이며 실시간 모델 호출(`--mode live`)은 포함하지 않았습니다.
- **실행 기록 8건**: [records/](records) — 입력 원문, 판단과 근거, 도구 호출 요약, 산출물 내용, 최종 메시지
- **실제 모델 실행 기록 7건**: [records_live/](records_live) — `google_genai:gemini-3.1-pro-preview`(유료 Tier 1, thinking_level=low)로 2026-12-20 같은 하루 7건을 실행. 도구 호출 90회·모델 호출 58회·오류 0건 ([build/facts_live.json](build/facts_live.json))
- **검증 자료**: [eval/](eval) — `claims.json`, `claims.md`, `retracted.md`, `day-summary.md`, `tests.txt`, `replay-result.json`
- **재현 스크립트**: [replay.py](replay.py)
- **빌드**: [build/video/narration.json](build/video/narration.json), [build/video/build_video.py](build/video/build_video.py), [build/description.py](build/description.py), [build/shots.py](build/shots.py), [build/make_records.py](build/make_records.py)
- **예제 데이터**: `data/` — 인물·업체·기관·금액은 모두 가상의 자료(한빛기록원)

## 서비스 구성

기록지기는 Python 패키지 하나와 명령줄 실행기로 구성됩니다. `create_deep_agent` 로 만든 에이전트 하나가 이벤트를 받아 도구를 스스로 고르고 호출합니다. 금액·마감·자격 같은 숫자는 LLM 을 거치지 않고 `policy.py` 가 계산하며, 외부로 나가는 두 도구는 HumanInTheLoop 승인 관문 뒤에 있습니다.

![서비스 구성도](build/svg/structure-ko.svg)

| 구성 요소 | 역할 | 파일 |
|---|---|---|
| 에이전트 | Deep Agents 조립, 시스템 프롬프트, `interrupt_on` 승인 관문 | `src/archive_keeper/agent.py` |
| 정책 엔진 | 내용 지문, 중복·중요 변화, 한도·마감·자격 계산 (LLM 없는 결정 규칙) | `src/archive_keeper/policy.py` |
| 도구 16개 | 읽기 8, 계산 3, 산출·기록 3, 외부 행동 2 | `src/archive_keeper/tools.py` |
| 실행기 | 하루 재생, 승인 중단과 재개, 결과 집계, 프로필 비교 | `runner.py`, `cli.py` |
| 상태 저장 | 스레드 상태·결정·승인·발송 이력(`ledger.json`) 원자적 저장 | `src/archive_keeper/store.py` |
| 추적 | LangChain 콜백을 LangSmith run tree 형식의 `trace.json`·`trace.md` 로 기록 | `src/archive_keeper/trace.py` |
| 데이터 | 프로필 2종, 기록물 15건, 이벤트 7건, 재현 시나리오 7건 | `data/`, `scenarios/` |

### 처리 절차

1. **이벤트 수신**: `data/events` 의 하루치 이벤트 7건을 순서대로 읽습니다.
2. **원문 확인**: `read_event` 로 원문을, `check_materiality` 로 스레드 지문과 중요 변화를 확인합니다.
3. **근거 조회**: `search_archive` 로 기록물 색인을 찾고 `get_record` 로 계약·예산·규정·공지 원문을 읽습니다.
4. **규칙 계산**: `check_budget`(한도·증액 비율), `check_deadline`(마감·리드타임), `check_eligibility`(자격)로 숫자를 계산합니다.
5. **산출물 생성**: `prepare_approval_doc` 으로 결재 요청서를, `save_artifact` 로 일정표(ICS)·체크리스트·회신 초안을 실제 파일로 만듭니다.
6. **승인 관문**: `send_email`·`confirm_calendar` 는 interrupt 에서 멈추고, 승인하면 실행하며 거절하면 대안 산출물을 만듭니다.
7. **기록**: `record_decision` 으로 판단과 이유를 남기고, `ledger.json` 과 `trace.json`·`trace.md` 에 실행 전체를 저장합니다.

## Deep Agents 활용

기록지기는 LangChain Deep Agents 의 `create_deep_agent` 로 에이전트를 만들고, 계획·도구·승인 관문·체크포인터를 그대로 사용합니다. 판단은 모델이 하되 숫자와 규칙은 `policy.py` 가 계산하고, 외부로 나가는 두 도구만 `interrupt_on` 으로 멈춥니다. 이 제출물의 실행 기록은 `--mode replay` 로 만들었습니다. 모델 응답만 시나리오 파일에서 순서대로 재생되고, 도구 실행·계산·승인 관문·산출물·기록은 모두 실제 코드가 수행합니다.

| 기능 | 적용 내용 | 코드 |
|---|---|---|
| `create_deep_agent` | 에이전트 이름 `archive-keeper`, 시스템 프롬프트, 도구 16개, `interrupt_on`, InMemorySaver 체크포인터 | `agent.py` |
| 계획 | `TodoListMiddleware` 로 실행마다 할 일 목록을 만들고 갱신 (`write_todos`) | `agent.py` |
| 도구 — 읽기 8 | `read_event`, `list_inbox`, `check_materiality`, `search_archive`, `get_record`, `get_profile`, `get_memory_notes`, `read_calendar` | `tools.py` |
| 도구 — 계산 3 | `check_budget`, `check_deadline`, `check_eligibility` | `tools.py` |
| 도구 — 산출·기록 3 | `save_artifact`, `prepare_approval_doc`, `record_decision` | `tools.py` |
| 도구 — 외부 행동 2 | `send_email`, `confirm_calendar`. HumanInTheLoop 승인 관문 뒤에서만 실행 | `agent.py` |
| HumanInTheLoop | `interrupt_on` 에 두 외부 도구를 지정. approve 만 실행하고 reject 는 실행하지 않음 | `agent.py` |
| 추적 | LangChain 콜백(TraceRecorder)이 LangSmith run tree 형식으로 run 마다 `id`·`parent_id`·`run_type`·`inputs`·`outputs`·`status` 기록. `LANGSMITH_API_KEY` 가 있으면 같은 실행이 LangSmith 로 전송 | `trace.py` |
| 개인화 | 시스템 프롬프트의 조직·직책·이름·목표·문체를 `data/profile.yaml` 에서 채움 | `agent.py`, `profile.py` |

**한 실행의 실제 도구 순서 (01번 실행, 12회 호출)**

```
write_todos → get_profile → read_event → check_materiality → search_archive → get_record(R-1001)
→ get_record(R-1003) → get_record(R-1004) → check_budget → prepare_approval_doc → save_artifact → record_decision
```

모든 호출의 입력·출력·시각은 `outputs/day-2026-12-09/01-evt-1209-001/trace.json` 에 남습니다. `trace.md` 에서 같은 내용을 사람이 읽는 타임라인으로 볼 수 있습니다.

서브에이전트를 두지 않은 이유: 기록관 업무는 한 사람의 판단 흐름이 끊기지 않고 이어지는 것이 중요하고, 이 대회의 배점 기준에도 서브에이전트 수나 연동 채널 수 항목은 없습니다. 그래서 하나의 깊은 에이전트와 도구 16개, 결정적 규칙으로 구성했습니다. 대신 각 도구가 실제 원문 파일과 상태(ledger)를 다루고, 실행마다 그 흔적을 남깁니다.

## 하루 재생 결과

2026년 12월 9일 하루치 이벤트 7건을 `python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00` 명령으로 재생한 결과입니다. 각 실행은 원문 확인, 근거 조회, 규칙 계산, 산출물, 기록의 순서를 따르고, 행동이 필요 없는 건은 이유만 남기고 침묵합니다. 4건은 산출물을 만들었고, 2건은 침묵했으며, 1건은 승인 거절을 반영했습니다.

| # | 도착한 것 | 판단 | 결과 |
|---|---|---|---|
| 1 | 수정 견적 1,240,000원 (원 계약 890,000원) | **행동** | 한도 1,000,000원 초과 240,000원 + 증액 39.3% → 재결재 대상. 결재 요청서와 회신 초안, 발송 보류 |
| 2 | 같은 견적 메일 재전송 | **침묵** | 같은 스레드·같은 지문 → 아무것도 만들지 않고 이유만 기록 |
| 3 | [전달] 회의 장소·시간 변경 | **행동** | 확정 공지 R-1006 과 대조해 장소만 변경. 공지에 없는 15시 변경설은 `[확인 필요]`. 일정표·ICS |
| 4 | 공모·교육 알림 4건 | **행동** | 자격·마감 필터 → R-1008 1건만 체크리스트, 3건은 이유와 함께 제외 |
| 5 | 교육원 자료 사용 협조 요청 | **행동** | 공공누리 제1유형(R-1010)과 선례(R-1011) 근거로 회신 초안 → 승인 후 발송 1통 |
| 6 | 외부기관 자료 제공 협조 요청 | **승인 거절** | 승인 거절을 반영해 보내지 않고 결재 요청서와 후속 할 일 생성 |
| 7 | 월간 뉴스레터 | **침묵** | 업무에 필요한 새 정보 없음 → 개입하지 않음 |

### 실행 통계

| 기록 | 도구 호출 | 모델 호출 | 승인 중단 | 오류 | 최종 행동 |
|---|---:|---:|---:|---:|---|
| 01 | 12 | 13 | 0 | 0 | handled |
| 02 | 2 | 3 | 0 | 0 | silent |
| 03 | 9 | 10 | 1 | 0 | handled |
| 04 | 13 | 14 | 0 | 0 | handled |
| 05 | 8 | 9 | 1 | 0 | handled |
| 06 | 6 | 8 | 1 | 0 | rejected |
| 07 | 2 | 3 | 0 | 0 | silent |
| **합계** | **52** | **60** | **3** | **0** | **4 / 2 / 1** |

- 침묵 2건은 모두 `record_decision(decision="silent")` 으로 이유가 남아 있습니다.
- 승인 중단 3건(03 일정 확정, 05 메일 발송, 06 메일 발송)은 모두 응답 뒤 정상 종료됐습니다.
- 승인 뒤 `outbox` 에 발송본(`.eml`)이 생긴 것은 05번 건 1통뿐이고, 06번의 outbox 폴더는 비어 있습니다.
- 모든 실행의 오류는 0건입니다.

## 판단 규칙

판단의 핵심은 이 건이 새로운지, 같은지, 무엇이 바뀌었는지입니다. 이 판단은 모델의 즉흥성에 맡기지 않고 `policy.py` 의 결정 규칙으로 계산하며, `policy.py` 의 공개 함수 14개 규칙을 회귀 테스트 14건으로 고정했습니다(2026-12-15, 실패 0건).

**1. 내용 지문** — 제목의 Re:·[재]·Fwd: 를 떼고 금액·날짜·장소·마감·자격 요건만 뽑아 정규화한 뒤 SHA-256 지문을 만듭니다. 메일 ID 와 수신 시각처럼 재전송마다 달라지는 값은 제외합니다.

| 두 이벤트 | 지문 | 판단 |
|---|---|---|
| evt-1209-001 / evt-1209-002 «수정 견적 송부» vs «[재] 수정 견적 송부» | 동일 | duplicate — 아무것도 만들지 않음 |
| 같은 견적, 금액만 1,400,000원으로 변경 | 다름 | changed — amounts 변화 감지 후 재판단 |
| 회의 장소만 대전에서 세종으로 변경 | 다름 | changed — location 변화만 추출 |

**2. 세 가지 관문**

| 관문 | 규칙 |
|---|---|
| 중복 | 스레드의 마지막 지문과 같거나, 다른 경로로 같은 지문이 이미 처리됐으면 duplicate |
| 해결 완료 | `resolved_at` 이 있고 지문이 있으면 내용 변화가 없을 때만 resolved. 지문이 없으면 new 로 봅니다(이슈 #1 수정) |
| 중요 변화 | 금액·날짜·장소·마감·자격 중 하나라도 달라졌을 때만 changed 로 다시 판단 |

**3. 공모 자격·마감·관심사 필터 (evt-1209-004)**

| 공모 | 마감 | 자격 | 결과 |
|---|---|---|---|
| 2027 전국 대학생 공공기록 활용 아이디어 공모전 | 12-15 (6일) | 대학생·대학원생 | 추천 안 함 — 자격 미달 |
| 2026 기록관리 교육 콘텐츠 공모전 | 12-18 (9일) | 공공기관 재직자·전문요원 | 착수 — 자격 충족, 리드타임(7일) 안 |
| AI 기반 기록물 정리 아이디어 공모 | 12-14 (5일) | 기업·법인 | 추천 안 함 — 개인 참가 불가 |
| 2027 공공데이터 활용 경진대회 | 12-30 (21일) | 제한 없음 | 보류 — 리드타임 밖 |

**4. 금액·마감·자격 계산과 확인 필요**

- `check_budget`: 금액과 기준 금액의 차이·비율을 계산하고, 프로필의 `approval_limit_krw` 를 넘거나 증액이 10%를 넘으면 `needs_approval` 로 표시합니다.
- `check_deadline`: 마감까지 남은 일수와 프로필의 `deadline_lead_days` 를 비교합니다.
- `check_eligibility`: 공모의 자격 요건과 프로필의 `eligibility` 를 맞춰 봅니다.
- 확인하지 못한 값은 지어내지 않고 `[확인 필요: 무엇을 누구에게]` 로 남깁니다. 예: 일정 변경점 문서의 15시 변경설.

회귀 테스트 14건(`tests/test_policy.py`): 제목 정규화, 재전송 지문, 금액 변경 지문, 지문 없는 해결 완료 처리, 해결 완료 판정, 중복 판정, 신규·변경 판정, 한도 초과·이내, 증액 비율, 마감·리드타임, 자격 관문, 기록물 검색, 처리 완료 스레드 후속 메일, 실행 산출물 존재.

## 개인화

개인화는 화면 문구가 아니라 행동의 분기로 보여 줍니다. 프로필 값 하나를 바꾸면 같은 수정 견적 이벤트에 대해 다른 산출물이 나옵니다. `python -m archive_keeper.cli compare` 를 실행하면 같은 이벤트, 같은 도구, 같은 규칙으로 두 프로필을 비교하며, 분기는 시나리오가 아니라 `check_budget` 의 실제 계산 결과를 읽어 일어납니다.

| 프로필 | 결재 한도 | `check_budget` 결과 | 실제 행동 | 산출물 |
|---|---|---|---|---|
| A — 기본 설정 (`data/profile.yaml`) | 1,000,000원 | 240,000원 초과 · needs_approval | 결재 요청서 작성 | `artifacts/결재요청_…md` |
| B — 위임전결 300만원 (`data/profile_limit300.yaml`) | 3,000,000원 | 한도 내 | 발주 요청 초안 작성 | `drafts/발주요청초안_한빛인쇄.md` |

![개인화 비교 실행 결과](build/shots/compare-ko.png)

| 프로필 항목 | 값(예시) | 바뀌면 달라지는 것 |
|---|---|---|
| `approval_limit_krw` | 1,000,000 | 결재 요청서와 발주 요청 초안 분기 (실행 기록 2건으로 확인) |
| `deadline_lead_days` | 7 | 공모를 지금 착수할지 다음 주에 다시 볼지 (테스트로 확인) |
| `eligibility` | 공공기관 재직자, 개인, 성인, 기록물관리 전문요원 | 자격 미달 공모를 추천할지 |
| `interests` | 기록관리 교육, 공공데이터, 고문서, 디지털 아카이브 | 알림 4건을 어떤 순서로 볼지 |
| `tone` | 간결한 공문체, 존댓말, 근거 각주 | 회신 초안의 문체 |
| `never_without_approval` | 대외 메일 발송, 일정 확정·변경 통보, 지출·계약 변경 집행 | 승인 관문이 걸리는 행동 |
| 개인 메모 `data/notes/2026-12.md` | «대외 발송은 초안 → 결재 → 발송 순서» | 과거 결정과 같은 순서를 따름 |

이 가운데 실행 기록(`compare.json`)으로 분기를 확인한 축은 결재 한도입니다. 나머지 항목은 프로필과 프롬프트, 테스트에 반영되어 있으나 각 축의 실행 기록을 따로 남기지는 않았습니다.

## 통제와 추적

외부로 나가는 두 행동(메일 발송, 일정 확정)은 HumanInTheLoop 승인 관문에서 멈춥니다. 승인 요청에는 받는 사람·제목·본문·도구 이름이 그대로 담기고, 승인자는 approve 또는 reject 로 답합니다. 승인 전에는 도구가 실행되지 않으며, 거절하면 에이전트가 거절 사유를 읽고 대안 산출물을 만듭니다. 모든 run 은 LangSmith run tree 형식으로 저장됩니다.

**승인 관문 (실행 기록으로 확인)**

| 기록 | 요청 | 결정 | 결과 |
|---|---|---|---|
| 03-act | 장소 변경 일정표 → `confirm_calendar` | approve | 일정 확정 반영, 변경점 문서와 ICS 생성 |
| 05-act | 공공누리 회신 → `send_email` | approve | 발송 실행, `outbox/*.eml` 1통 생성 |
| 06-rejected | 자료 제공 회신 → `send_email` | reject | 실행하지 않음. 결재 요청서와 후속 할 일로 전환, outbox 폴더 비어 있음 |

**대표 사례 — evt-1209-001 수정 견적**: 인쇄 업체가 890,000원이던 견적을 1,240,000원으로 올렸을 때, 기록지기는 계약 R-1001, 예산 R-1003, 규정 R-1004 를 조회하고 `check_budget` 으로 결재 한도 1,000,000원을 240,000원 넘는다고 계산했습니다(증액 39.3%). 결재 요청서와 회신 초안을 만들고 발송은 하지 않았습니다. 예산 잔액 110,000원으로 증액분을 채우지 못하는 부분은 `[확인 필요: 재배정 가능 세부항목]` 으로 남겼습니다.

**한 건의 추적 예 — evt-1209-006 (승인 거절)**

| 단계 | 내용 |
|---|---|
| 입력 | 한빛시기록관의 교육 운영 자료 협조 요청 (수신 10:05, 희망 수신 12-11) |
| 읽은 근거 | R-1014 업무분장 — 결재선 담당→과장→부서장, 대외 발송은 부서장 결재 후 |
| 도구 호출 (6회) | `write_todos → read_event → get_record(R-1014) → save_artifact(회신 초안) → save_artifact(결재 요청서) → record_decision` |
| 승인 결과 | reject — «대외 발송은 부서장 결재 후. 만족도 조사 원자료의 개인정보 포함 여부를 먼저 확인해야 합니다.» |
| 최종 행동 | 발송하지 않음. 결재 요청서(`artifacts/결재요청_한빛시기록관_자료제공.md`)와 보류 초안, 비식별 처리 후속 할 일 |
| 검증 | `outbox/` 폴더가 비어 있음 — 발송이 실제로 일어나지 않았음을 파일로 확인 |

**기록 형식**

- `trace.json`: run 마다 `id`, `parent_id`, `run_type`(chain/llm/tool), `name`, `inputs`, `outputs`, `start_time`, `end_time`, `status`
- `marks`: input, approval_request, approval_decision, final — 실행 중 사건을 시각과 함께 남김
- `ledger.json`: 스레드 상태, 내용 지문, 결정, 승인, 발송 이력 — 다음 이벤트의 중복·중요도 판정 근거

## 실행 기록과 신뢰 라벨

요구된 핵심 실행 기록 5건 이상에 대해 `records/` 8건(하루 7건과 개인화 비교 1건)을 남겼습니다. 각 파일에는 입력 원문, 판단과 근거, 도구 호출 요약, 산출물 내용, 최종 메시지가 들어 있습니다. `records/` 8건은 재현 모드(`--mode replay`)로 실행했고, 별도로 2026-12-20에 실제 모델(`google_genai:gemini-3.1-pro-preview`, 유료 Tier 1, thinking_level=low)로 같은 하루 7건을 `--mode live` 실행해 `records_live/`에 남겼습니다. 도구 호출 90회, 모델 호출 58회, 오류 0건 — handled 1 · needs_confirmation 2 · hold 2 · silent 2.

### 실제 모델(live) 실행 — 2026-12-20

같은 하루 7건을 `--mode live`로 실제 모델에 물었습니다. 재현 기록과 같은 `run_event`·같은 `ledger.json`을 쓰고 모델만 실제 API로 바꿨습니다.

- 모델: `google_genai:gemini-3.1-pro-preview` (Gemini API 유료 Tier 1, thinking_level=low)
- 기록: [records_live/](records_live) · 숫자: [build/facts_live.json](build/facts_live.json)
- 결과: handled 1 · needs_confirmation 2 · hold 2 · silent 2 · 도구 호출 90회 · 모델 호출 58회 · 오류 0건
- 재현 기록의 `expected`와 비교: 01·02·07은 같고, 03·04·05·06은 모델이 더 보수적으로 판단해 승인 요청·보류에서 멈췄습니다(외부 발송·일정 확정은 승인 관문 앞에서 멈춘다는 설계와 같은 방향).

| 파일 | 사건 | 판단 | 도구 호출 | 산출물 |
|---|---|---|---:|---|
| `01-act.json` | 한도 초과 수정 견적 | handled | 12 | 결재 요청서, 회신 초안 |
| `02-silent.json` | 같은 견적 재전송 | silent | 2 | — |
| `03-act.json` | 회의 장소·시간 변경 전달 | handled | 9 | 일정 변경점, ICS |
| `04-act.json` | 공모·교육 알림 4건 | handled | 13 | 제출 체크리스트 |
| `05-act.json` | 교육자료 사용 협조 요청 | handled | 8 | 회신 초안, 발송본(.eml) |
| `06-rejected.json` | 외부기관 자료 제공 요청 | rejected | 6 | 결재 요청서, 보류 초안 |
| `07-silent.json` | 월간 뉴스레터 | silent | 2 | — |
| `b1-act.json` | 한도 300만 프로필 비교 | handled | 7 | 발주 요청 초안 |

### 신뢰 라벨 (AI-TFL)

영양성분표처럼 이 출품작의 주장을 등급으로 찍어 둡니다. `docs/claims.json` 을 `tools/claims_measure.py` 로 저장소에서 다시 세어 만들었고, 종합 등급은 **B**(최저 E), claim 6건, 측정불가 3건입니다.

| ID | 주장 | 값 | 등급 | 근거 |
|---|---|---|---|---|
| C01 | Deep Agents 도구 16개로 원문 조회·계산·산출물·기록을 한 실행에 처리 | 16 개 | L2/code · **B** | [tools.py](../../src/archive_keeper/tools.py) |
| C02 | 하루치 이벤트 7건을 중복·중요도·자격 규칙으로 갈라 처리(침묵 포함) | 7 건 | L2/measured · **B** | [2026-12-09.jsonl](../../data/events/2026-12-09.jsonl) |
| C03 | 예제 기록물 15건을 근거로 원문 조회·금액 계산 | 15 건 | L2/measured · **B** | [data/records](../../data/records) |
| C04 | 회귀 테스트 14건 통과 · 실패 0건 (중복·중요도·승인·거절 포함) | 14 건 | L2/measured · **B** | [test_policy.py](../../tests/test_policy.py) |
| C05 | 외부 발송·일정 확정은 승인 전 실행되지 않고, 거절하면 대안 산출물로 바뀐다 | — | L2/code · **C** | [agent.py](../../src/archive_keeper/agent.py) |
| C06 | 확인하지 못한 값은 지어내지 않고 `[확인 필요: …]` 로 남긴다 | — | L1/ai · **E** | — |

**측정불가 (감점 없음)**

- 실제 기관 데이터에서의 시간 절감(25~40분 → 30초) — 합성 시나리오 기준 추정, 실측하지 않음
- 실제 메일·캘린더 시스템 연동 성공률 — 샌드박스 어댑터만 있음, 연동 전
- 자유 추론 모드(`--mode live`)의 판단 정확도 — 2026-12-20 7건 1회 실행(Gemini 3.1 Pro) 표본만 있어 정확도를 주장하지 않음

### 철회·보류 기록 (재검토 3건: 수정 2, 보류 1, 철회 0)

| 항목 | 이전 | 현재 | 사유 | 확인일 |
|---|---|---|---|---|
| 처리 완료 스레드의 후속 메일이 침묵으로 판정 | 확실(resolved) | 수정 | 지문이 없으면 new 로 보게 고침. 이슈 #1, 회귀 테스트 3건 추가 | 2026-12-09 |
| README «11 passed» | 확실(문서 11건) | 수정 | 실제 실행은 14 passed — 문서를 실행 결과로 바꿈 | 2026-12-15 |
| «25~40분 → 30초» 시간 절감 | 확실 | 보류 | 합성 시나리오 추정 — 측정불가로 분리 | 2026-12-15 |

외부에서 지적받아 고친 기록을 남깁니다 — [이슈 #1](https://github.com/changgi/archive-keeper/issues/1) (Matt Abate, LangChain). 원문: `docs/retracted.json`, `docs/retracted.md`.

## 재현 방법과 한계

API 키 없이 같은 결과를 재현할 수 있습니다. 재현 모드에서는 모델 응답만 `scenarios/` 에 적힌 순서를 재생하고, 도구 실행·계산·승인 관문·산출물 생성은 실제 코드가 수행합니다. 검증하지 못한 부분은 아래 한계에 적었습니다.

```bash
git clone https://github.com/changgi/archive-keeper && cd archive-keeper
pip install -r requirements.txt
export PYTHONPATH=src
python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00      # 하루치 7건 재생
python -m archive_keeper.cli compare --now 2026-12-09T12:00:00+09:00  # 프로필 비교
python -m pytest -q tests                                             # 14 passed
python submissions/langchain-personal-agent-2026/replay.py            # 제출 재현 검사 (14개 검사)

# 실제 모델과 LangSmith 추적 (키 필요)
cp .env.example .env    # ANTHROPIC_API_KEY 등 입력
python -m archive_keeper.cli day --mode live --model anthropic:claude-sonnet-4-5
```

### 저장소 구성

| 경로 | 내용 |
|---|---|
| `src/archive_keeper/agent.py` · `policy.py` | Deep Agents 조립, 시스템 프롬프트, `interrupt_on` 승인 관문 · 지문·중복·중요 변화·한도·마감·자격 규칙 |
| `src/archive_keeper/tools.py` · `trace.py` | 도구 16개 (읽기 8, 계산 3, 산출·기록 3, 외부 2) · LangChain 콜백을 LangSmith run tree 형식으로 기록 |
| `data/profile.yaml` · `records/`(15) · `events`(7) | 개인화 단일 출처 · 예제 기록물 · 하루치 이벤트 |
| `outputs/day-2026-12-09/` | 실행 산출물, trace 와 result 7건, ledger, outbox |
| `docs/claims.json` · `retracted.json` | 신뢰 라벨 · 철회·보류 기록 |
| `submissions/langchain-personal-agent-2026/` | 설명서, 시연 영상, 실행 기록, 재현 스크립트 |

### 알려진 한계

| 한계 | 내용 |
|---|---|
| 예제 데이터는 합성 | 기관명·인물·문서번호는 모두 가상(한빛기록원)이며 실제 기록물이 아님 |
| 샌드박스 어댑터 | 발송은 `outbox/*.eml`, 일정 확정은 `artifacts/*.ics` 파일로 남음. 실제 메일·그룹웨어 연결은 어댑터 교체로 가능하지만 이 저장소에는 포함하지 않음 |
| 재현 모드의 판단 순서 | 모델 응답 순서는 시나리오 파일을 따름. 자유로운 추론은 `--mode live` 에서만 일어남 — 2026-12-20 live 실행 7건은 `records_live/` |
| 첨부파일 본문 | PDF·HWP 첨부는 파일명만 참조. 견적서 본문 파싱은 범위 밖 |
| 승인 UI | 승인자는 시나리오 파일로 지정. 실제 앱·메신저 승인 버튼은 다음 단계 |
| 로컬 sLLM | OpenAI 호환 로컬 엔드포인트(`ARCHIVE_KEEPER_BASE_URL`) 코드 경로는 있고 `docs/OFFLINE_LOCAL_SLLM.md` 에 적었으나 실제로 돌려 보지 못함 |

### 다음 단계

1. 실제 연동: 문서관리시스템·메일·캘린더 어댑터를 기관 시스템으로 교체. 승인 관문과 ledger 형식은 유지.
2. 승인 UI: 모바일 승인 카드에서 승인·거절·수정 후 실행. 거절 사유가 다음 판단의 근거가 됨.
3. 첨부 파싱: 견적서 PDF·HWP 에서 금액과 품목 추출.

### 검증하지 못한 것

- **음성 해설**: 합성된 오디오를 사람이 직접 들어 발음·억양을 검수하지는 않았습니다. 영상 길이(3분 미만), 파일 크기(2MB 이하), 1초 초과 무음 없음, 자막과 나레이션 문장 일치는 `ffprobe`·`silencedetect`·빌드 스크립트로 확인했습니다.
- **실제 모델 실행**: 2026-12-20에 `google_genai:gemini-3.1-pro-preview`로 하루 7건을 1회 실행(`records_live/`)했지만 단일 표본이라 정확도는 주장하지 않습니다.
- **실제 기관 연동**: 메일·캘린더·문서관리시스템 연동은 샌드박스 어댑터로만 확인했습니다.
