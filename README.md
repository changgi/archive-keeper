# 기록지기 (Archive Keeper)

> **묻지 않아도 알아차리고, 근거를 붙여 다음 단계까지 준비하는 기록관의 개인 에이전트**
>
> 2026 LangChain Personal Agent Hackathon 출품작 · LangChain **Deep Agents**(Python) + **LangSmith** 추적

> **제출 자료** (공공기관 기록물 담당 주무관을 위한 개인 에이전트) — [`submissions/langchain-personal-agent-2026/`](submissions/langchain-personal-agent-2026/): 설명서 [`description.pdf`](submissions/langchain-personal-agent-2026/description.pdf) · [`description.en.pdf`](submissions/langchain-personal-agent-2026/description.en.pdf) (각 10쪽), 시연 영상 [`demo.mp4`](submissions/langchain-personal-agent-2026/demo.mp4) · [`demo.en.mp4`](submissions/langchain-personal-agent-2026/demo.en.mp4) (음성 해설·자막, 재현 모드 실제 출력), 실행 기록 [`records/`](submissions/langchain-personal-agent-2026/records) 8건, 재현 스크립트 [`replay.py`](submissions/langchain-personal-agent-2026/replay.py), 영어 README [`README.en.md`](submissions/langchain-personal-agent-2026/README.en.md). [`docs/기록지기_설명서.pdf`](docs/기록지기_설명서.pdf) · [`docs/기록지기_시연영상.mp4`](docs/기록지기_시연영상.mp4) 는 같은 내용으로 갱신했습니다.

---

---

## 0. 신뢰 라벨 (AI-TFL)

영양성분표처럼 이 출품작의 주장을 찍어 둡니다. 근거가 없으면 등급이 내려가고, 확인하지 못한 항목은 0점이 아니라
**측정불가**로 따로 남습니다. 라벨은 `docs/claims.json` 에서 계산합니다(`tools/claims_measure.py`).

> 종합 등급 **B** (최저 E) · claim 6 × TCM 6
> L1 1 · L2 5 · L3 0 · 실측 4 · 측정불가 3
> 전송 **remote** · 승인 게이트 send_email·confirm_calendar 는 HumanInTheLoop 승인 필수(approve/reject) · 거절은 대안 산출물로 전환 · 강등 모델 미설정 → 재현 모드(시나리오) → 키 없이 산출물 생성 · 원문 미확인 값은 [확인 필요]로 남김

| claim | 값 | 등급 | 근거 |
|---|---|---|---|
| Deep Agents 도구 16개로 원문 조회·계산·산출물·기록을 한 실행에 처리 (L2/code) | 16 개 | B | https://github.com/changgi/archive-keeper/blob/main/src/archive_keeper/tools.py |
| 하루치 이벤트 7건을 중복·중요도·자격 규칙으로 갈라 처리(침묵 포함) (L2/measured) | 7 건 | B | https://github.com/changgi/archive-keeper/blob/main/data/events/2026-12-09.jsonl |
| 예제 기록물 15건을 근거로 원문 조회·금액 계산 (L2/measured) | 15 건 | B | https://github.com/changgi/archive-keeper/blob/main/data/records |
| 회귀 테스트 14건 통과 · 실패 0건 (중복·중요도·승인·거절 포함) (L2/measured) | 14 건 | B | https://github.com/changgi/archive-keeper/blob/main/tests/test_policy.py |
| 외부 발송·일정 확정은 승인 전 실행되지 않고, 거절하면 대안 산출물로 바뀐다 (L2/code) | — | C | https://github.com/changgi/archive-keeper/blob/main/src/archive_keeper/agent.py |
| 확인하지 못한 값은 지어내지 않고 [확인 필요: …] 로 남긴다 (L1/ai) | — | E | — |


### 측정불가 (감점 없음)
> 실제 기관 데이터에서의 시간 절감(25~40분 → 30초) — 합성 시나리오 기준 추정 — 실측하지 않았다
> 실제 메일·캘린더 시스템 연동 성공률 — 샌드박스 어댑터만 있다 — 연동 전
> 자유 추론 모드(--mode live)의 판단 정확도 — 표본 실행이 아직 없다

### 철회·보류 기록 — 재검토 3건 (보류 1 · 수정 2 · 철회 0)

| 항목 | 이전 | 현재 | 사유(요약) | 확인일 |
|---|---|---|---|---|
| 처리 완료 스레드 후속 메일이 버려짐 (이슈 #1) | 확실(resolved) | 수정 | 지문이 없으면 `new` 로 보게 고침 · 테스트 3건 추가 | 2026-12-09 |
| README «11 passed» | 확실(문서 11건) | 수정 | 실제 실행 14 passed — 문서 숫자를 실행 결과로 | 2026-12-15 |
| 「25~40분 → 30초」 시간 절감 | 확실 | 보류 | 합성 시나리오 추정 — 측정불가로 분리 | 2026-12-15 |

원문: [`docs/retracted.json`](docs/retracted.json) · [`docs/retracted.md`](docs/retracted.md)

> 외부에서 지적받아 고친 기록을 남깁니다 — [이슈 #1](https://github.com/changgi/archive-keeper/issues/1) (Matt Abate, LangChain).

---

## 1. 누구의 어떤 수고를 줄이는가

기록관리 주무관(공공기관 기록물 담당)의 하루는 **같은 일을 두 번 하지 않기 위해 매번 원문을 다시 찾는 일**입니다.

- 인쇄 업체가 수정 견적을 보내면 → 원 계약서, 예산 잔액, 계약 규정을 다시 찾아 금액 한도를 계산하고 결재 요청서를 씁니다.
- 회의 장소가 바뀌었다는 전달을 받으면 → 공식 공지를 찾아 대조하고 일정표를 고칩니다.
- 공모 알림이 4건 오면 → 자격 요건을 하나씩 읽고, 해당하는 것만 추립니다.
- 외부기관 자료 요청이 오면 → 저작권 지침과 지난 회신을 찾아 초안을 만듭니다. 발송은 결재 후입니다.
- 같은 메일이 두 번 오면 → **아무 것도 하지 않아야** 합니다.

기록지기는 이 다섯 가지를 대신 합니다. 결과물은 **바로 쓸 수 있는 문서**로 나옵니다: 결재 요청서, 변경점이 표시된 일정표(ICS), 제출 체크리스트, 근거 각주가 붙은 회신 초안.

### 사용 전 → 사용 후

| 상황 | 사용 전 (사람이 하던 일) | 사용 후 (기록지기) |
|---|---|---|
| 수정 견적 1,240,000원 도착 | 원 계약서·예산·규정을 찾아 금액 계산, 결재 요청서 작성 (사람이 하던 일) | 근거 3건 조회 → 한도 초과 계산 → 결재 요청서·회신 초안 생성, 발송은 보류 (소요 시간은 실측하지 않음) |
| 같은 견적 메일 재전송 | "또 왔네" 하고 다시 열어봄 | 아무 것도 만들지 않고 침묵 이유만 기록 |
| 회의 장소 변경 전달 | 공지 찾아 대조, 캘린더 수정, 참석자 통보 | 확정 공지 근거로 일정표 정정(변경점 표시) + 승인 후 ICS 반영, 공지에 없는 시각은 `[확인 필요]`로 남김 |
| 공모 알림 4건 | 4건 공고를 각각 읽고 자격 확인 | 자격·마감·관심사 3단 필터 → 1건만 체크리스트 작성, 3건은 이유와 함께 넘김 |
| 외부 자료 요청 회신 | 지침·선례 찾아 초안, 결재 상신 | 초안+근거 → 승인 관문 → 승인 시 발송 / 거절 시 결재 요청서로 전환 |

---

## 2. 바로 실행 (API 키 없이)

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export PYTHONPATH=src
python -m archive_keeper.cli day --now 2026-12-09T12:00:00+09:00
```

출력:

```
하루 재생 완료 — 7건
  · evt-1209-001     handled    수정 견적 1,240,000원은 결재 한도(1,000,000원)를 240,000원 초과...
  · evt-1209-002     silent     동일 스레드의 같은 내용이 evt-1209-001로 이미 처리됨...
  · evt-1209-003     handled    확정 공지 R-1006에 따라 장소를 세종청사 3동 302호로 변경...
  · evt-1209-004     handled    4건 중 R-1008만 자격 충족 + 리드타임 안...
  · evt-1209-005     handled    공공누리 제1유형 조건 회신. 승인 후 발송 완료.
  · evt-1209-006     rejected   발송 승인 거절 → 결재 요청서로 전환, 발송 안 함.
  · evt-1209-007     silent     뉴스레터, 업무 새 정보 없음.
```

산출물은 `outputs/day-2026-12-09/<번호>-<이벤트>/` 에 남습니다.

```
01-evt-1209-001/
├── artifacts/결재요청_....md      ← 결재 요청서 (바로 상신 가능한 형태)
├── drafts/회신초안_한빛인쇄_수정견적.md
├── result.json                   ← 입력·판단·산출물·최종 메시지
├── trace.json                    ← LangSmith run tree 형식 실행 기록 (입력·도구호출·근거·승인)
└── trace.md                      ← 사람이 읽는 타임라인
```

## 3. 실제 모델로 실행 + LangSmith 추적

```bash
cp .env.example .env       # 키 입력
set -a && source .env && set +a

python -m archive_keeper.cli day --mode live --model anthropic:claude-sonnet-4-5
```

- `LANGSMITH_API_KEY`가 있으면 LangChain 추적기가 **같은 실행을 LangSmith에 그대로 올립니다**(`LANGSMITH_PROJECT=archive-keeper`). 코드 변경 없음.
- 지원 모델: `anthropic:claude-sonnet-4-5`, `openai:gpt-5.1`, `google_genai:gemini-3-pro` 등 `init_chat_model`이 받는 모든 `provider:model`.
- 같은 실행이 로컬 `trace.json`에도 남으므로, LangSmith 없이도 근거·도구호출·최종행동을 따라갈 수 있습니다.

### 재현 모드에 대해 (숨기지 않고 적습니다)

`--mode replay`는 시나리오 파일(`scenarios/`)에 적힌 모델 응답 순서를 재생합니다.
**모델의 토큰 생성만 고정**되고, 도구 실행·중복 판정·금액 계산·승인 중단·산출물 생성은 모두 실제 코드가 수행합니다.
API 키 없이 심사자가 같은 궤적을 재현할 수 있게 하려는 장치입니다.
`--mode live`에서는 같은 도구·같은 정책으로 실제 모델이 판단하며, `scenarios/`는 쓰이지 않습니다.

---

## 4. 구조

```
사용자 프로필(profile.yaml)          기록물 색인(records/)
        │                                  │
   ┌────▼──────────────────────────────────▼────┐
   │        Deep Agents (create_deep_agent)      │
   │  - write_todos (계획)                       │
   │  - 읽기 도구: read_event / check_materiality │
   │              search_archive / get_record     │
   │              read_calendar / get_profile     │
   │  - 계산 도구: check_budget / check_deadline  │
   │              check_eligibility               │
   │  - 산출 도구: save_artifact /                │
   │              prepare_approval_doc            │
   │  - 기록 도구: record_decision                 │
   │  - 외부 행동: send_email / confirm_calendar  │
   │        └─ HumanInTheLoop 승인 관문           │
   └────┬────────────────────────────────────────┘
        │ callbacks
   TraceRecorder ── trace.json / trace.md (LangSmith run tree 형식)
        │
   ledger.json (스레드 상태·결정·승인·발송 이력)  ← 중복 판정의 근거
```

### 핵심 파일

| 경로 | 역할 |
|---|---|
| `src/archive_keeper/agent.py` | Deep Agents 조립, 시스템 프롬프트, `interrupt_on` 승인 관문 |
| `src/archive_keeper/policy.py` | 중복 지문·중요 변화·한도·마감·자격 (LLM 없는 결정 규칙, 테스트로 고정) |
| `src/archive_keeper/tools.py` | 도구 16개 — 읽기 8개 + 계산 3개 + 산출·기록 3개 + 외부 행동 2개 |
| `src/archive_keeper/store.py` | ledger(스레드 상태) 원자적 저장 |
| `src/archive_keeper/trace.py` | LangChain 콜백 → LangSmith run tree 형식 기록 |
| `data/profile.yaml` | 개인화의 단일 출처(한도·리드타임·자격·관심·문체) |
| `data/records/*.json` | 예제 기록물 15건(계약·예산·규정·공지·공모·선례) |
| `data/events/2026-12-09.jsonl` | 하루치 이벤트 7건 |
| `scenarios/day/*.json` | 재현 모드용 판단 궤적(7건) |
| `submissions/langchain-personal-agent-2026/` | 제출 자료 — 한·영 설명서·시연 영상, 실행 기록 8건, 검증(eval/), 재현 스크립트 |

---

## 5. 판단 규칙 (심사 항목과 대응)

| 심사 항목 | 배점 | 이 저장소에서의 구현 | 확인 방법 |
|---|---|---|---|
| 실제 유용성 | 30 | 결재 요청서·일정표(ICS)·체크리스트·회신 초안이 그대로 산출됨 | `outputs/day-2026-12-09/*/artifacts` |
| 판단 정확성 | 25 | 내용 지문 중복 판정, 처리 완료 스레드 무시, 확정 공지 대조, 자격·마감 필터 | `02`,`07`(침묵), `03`(정정), `04`(보류) |
| 작업 완수 | 20 | 이벤트 → 원문 조회 → 규칙 계산 → 산출물 → 기록까지 한 실행 | `trace.md`의 도구 순서 |
| 개인화 | 15 | `profile.yaml` 값 하나로 행동 분기 | `python -m archive_keeper.cli compare` |
| 통제·추적 | 10 | `send_email`·`confirm_calendar`는 HumanInTheLoop 승인 필수, 거절 반영, 전 단계 trace | `05`(승인), `06`(거절), `trace.json` |

### 개인화 실험 (같은 이벤트, 다른 사람)

```bash
python -m archive_keeper.cli compare --now 2026-12-09T12:00:00+09:00
```

| 프로필 | 결재 한도 | 결과 |
|---|---|---|
| A (기본) | 1,000,000원 | 한도 초과 → **결재 요청서** `artifacts/결재요청_...md` |
| B (`profile_limit300.yaml`) | 3,000,000원 | 한도 내 → **발주 요청 초안** `drafts/발주요청초안_한빛인쇄.md` |

두 실행은 같은 이벤트·같은 시나리오를 쓰고, `check_budget`의 실제 계산 결과(`needs_approval`)로 분기합니다.
프로필의 `deadline_lead_days`를 14로 바꾸면 21일 남은 공모도 준비 대상이 됩니다.

---

## 6. 통제 모델

- **외부로 나가는 두 행동**(대외 메일 발송, 일정 확정)은 `HumanInTheLoopMiddleware`의 `interrupt`로 멈춥니다.
  승인자가 `approve`하면 실행, `reject`하면 실행되지 않고 에이전트가 대안(결재 요청서·초안 보관·후속 할 일)을 만듭니다.
- **아무 것도 하지 않는 것도 기록**합니다. `record_decision(decision="silent", reason=...)`가 남지 않으면
  그 실행은 "조용한 누락"으로 취급됩니다 — 침묵에도 이유가 있어야 합니다.
- **근거 없는 문장 금지**: 확인하지 못한 값은 `[확인 필요: ...]`로 남깁니다(예: 일정 변경점 문서의 15시 변경설).
- 실제 운영에서는 `send_email` 어댑터를 기관 메일 시스템으로, `search_archive`를 `korea-archive-mcp`(43채널)로
  바꿔 끼웁니다. 승인 관문·기록 형식은 그대로입니다.

### 망분리·로컬 sLLM

인터넷이 막힌 망에서는 모델만 갈아 끼웁니다 — OpenAI 호환이면 됩니다(`ARCHIVE_KEEPER_BASE_URL`).
`--mode replay` 는 모델 호출 0회로 같은 판단 궤적을 재생합니다. 설치 3경로(Ollama·vLLM·llama.cpp)·모델 선택표·
검증 상태는 [`docs/OFFLINE_LOCAL_SLLM.md`](docs/OFFLINE_LOCAL_SLLM.md) 에 있습니다.

---

## 7. 기존 자산과 새로 구현한 범위

| 구분 | 내용 |
|---|---|
| 기존 자산(재사용) | 기록관리 도메인 규칙과 문서 서식, `korea-archive-mcp`·`archive-tools`의 "근거 없는 값은 빈칸(□)으로 남긴다"는 검증 철학, 공공기관 결재·계약 흐름 |
| 새로 구현 | Deep Agents 그래프, 16개 도구, 중복·중요도 정책 엔진(`policy.py`), 승인 관문(HITL), ledger, trace 레코더, 재현 모드, 예제 데이터 15건·이벤트 7건, 테스트 14개 |

## 8. 알려진 한계

1. **예제 데이터는 합성**입니다. 기관명·인물·문서번호는 모두 가상(`한빛기록원`)이며 실제 기록물이 아닙니다.
2. **메일·캘린더는 샌드박스 어댑터**입니다. 발송은 `outbox/*.eml` 파일로, 일정 확정은 `artifacts/*.ics`로 남습니다.
   실제 시스템 연결은 어댑터 교체로 가능하지만 이 저장소에는 포함되지 않았습니다.
3. **재현 모드의 판단은 시나리오에 적힌 순서**를 따릅니다. 실제 모델의 자유로운 추론은 `--mode live`에서만 일어납니다.
4. 다국어·첨부파일(PDF/HWP) 본문 파싱은 범위 밖입니다. 첨부는 파일명만 참조합니다.
5. 승인자는 CLI 시나리오로 흉내 냅니다. 실제 승인 UI(앱·메신저 승인 버튼)는 다음 단계입니다.

## 9. 테스트

```bash
PYTHONPATH=src python -m pytest -q tests     # 14 passed (2026-12-15)
```

---

## 10. 라이선스·데이터

- 코드: 저장소 소유자에게 문의(출품 심사 목적).
- 예제 데이터: 합성. 실제 기관 문서를 포함하지 않습니다.
