# 망분리·로컬 sLLM에서 기록지기 돌리기

공공기관 기록관리 업무는 대개 인터넷이 막힌 망에서 이뤄집니다. 기록지기는 **모델만** 갈아 끼우면 같은 코드가 그대로 돕니다.
도구 실행·금액 계산·승인 관문·산출물 생성·기록은 모두 이 저장소의 코드이므로, 모델이 로컬로 바뀌어도 판단의 근거는 남습니다.

## 1. 원문은 나가지 않는다

- 예제 데이터(기록물 15건·이벤트 7건)와 산출물은 이 PC 안에만 있습니다.
- `--mode replay` 는 **모델 호출이 0회**입니다. 시나리오에 적힌 판단 궤적을 재생하므로, 키도 망도 필요 없습니다.
- `--mode live` 에서도 프롬프트에 들어가는 것은 이 저장소의 합성 예제와 원문 조회 결과뿐입니다.
  기관 메일·캘린더 어댑터는 샌드박스(`outbox/*.eml`, `artifacts/*.ics`)이고, 외부 발송은 승인 뒤에만 일어납니다.

## 2. 모델은 이 PC 안에

OpenAI 호환이면 무엇이든 붙습니다 — 코드가 `ARCHIVE_KEEPER_BASE_URL` 을 모델에 그대로 넘깁니다(`src/archive_keeper/models.py`).

```bash
# Ollama (127.0.0.1:11434). 원격 주소는 쓰지 않습니다.
ollama pull qwen2.5:14b

export PYTHONPATH=src
export ARCHIVE_KEEPER_BASE_URL=http://127.0.0.1:11434/v1
export ARCHIVE_KEEPER_MODEL=openai:qwen2.5:14b
export OPENAI_API_KEY=ollama                  # 로컬 서버는 키를 검사하지 않습니다(형식만 필요)

python -m archive_keeper.cli day --mode live --now 2026-12-09T12:00:00+09:00
```

vLLM·llama.cpp 도 OpenAI 호환 서버를 열면 같은 두 환경변수로 붙습니다.

```bash
# vLLM
python -m vllm.entrypoints.openai.api_server --model EXAONE-3.5-7.8B-Instruct --port 8000
export ARCHIVE_KEEPER_BASE_URL=http://127.0.0.1:8000/v1
export ARCHIVE_KEEPER_MODEL=openai:EXAONE-3.5-7.8B-Instruct
```

## 3. 모델 선택표

| 모델 | 크기 | 강점 | 주의 |
|---|---|---|---|
| EXAONE 3.5 | 7.8B / 32B | 한국어 행정 문장·문서 요약 | 라이선스 확인(연구·비상업 조건), 반입 심사 |
| Gemma 3 | 12B / 27B | 지시 따르기·도구 호출 안정 | 한국어 문서 어휘는 EXAONE 보다 약함 |
| HyperCLOVA X SEED | 8B | 한국어·행정 도메인 | 배포 형태·계약 확인 필요 |
| Qwen2.5 | 7B / 14B | 도구 호출·JSON 안정, 라이선스 단순 | 한국어 결재 문체는 프롬프트 보정 필요 |

도구 호출(tool calling)을 지원하는 모델을 골라야 합니다 — 기록지기는 16개 도구를 모델이 부릅니다.

## 4. 사람이 판단한다

- 금액 한도·자격·마감 계산은 **코드**가 합니다. 모델은 무엇을 할지 고르고 문장을 씁니다.
- 외부로 나가는 두 행동(메일 발송·일정 확정)은 `HumanInTheLoop` 승인 전 실행되지 않습니다.
- 확인하지 못한 값은 `[확인 필요: …]` 로 남습니다 — 지어내지 않습니다.

## 5. 이 문서의 검증 상태

- 이 저장소의 `outputs/` 에 있는 실행 기록(7건과 프로필 비교 2건)은 모두 `--mode replay`(재현 모드, 모델 호출 0회)입니다. `--mode live` 실행 기록은 포함되어 있지 않으며, `docs/claims.json` 에도 «자유 추론 모드(--mode live)의 판단 정확도 — 표본 실행이 아직 없음»으로 측정불가 처리했습니다.
- **로컬 경로는 구성 예시입니다.** 이 저장소를 만든 환경에는 GPU·모델 파일이 없어 실제로 돌려 보지 못했습니다.
  기관 망에서 처음 돌릴 때는 `--mode replay` 로 산출물 형식을 먼저 확인하고, `--mode live` 로 도구 호출이 되는지 1건만 시험하는 순서를 권합니다.
