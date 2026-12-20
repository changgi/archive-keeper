# AI 신뢰성 사실 라벨 — archive-keeper (기록지기) v1.0.0

- 종합 등급 **B** (최저 E) · claim 6 × TCM 6
- L1 1 · L2 5 · L3 0 · 실측 4 · 측정불가 3
- 전송 **remote** · 승인 게이트 send_email·confirm_calendar 는 HumanInTheLoop 승인 필수(approve/reject) · 거절은 대안 산출물로 전환 · 강등 모델 미설정 → 재현 모드(시나리오) → 키 없이 산출물 생성 · 원문 미확인 값은 [확인 필요]로 남김

| claim | 값 | 등급 | 근거 |
|---|---|---|---|
| Deep Agents 도구 16개로 원문 조회·계산·산출물·기록을 한 실행에 처리 (L2/code) | 16 개 | B | https://github.com/changgi/archive-keeper/blob/main/src/archive_keeper/tools.py |
| 하루치 이벤트 7건을 중복·중요도·자격 규칙으로 갈라 처리(침묵 포함) (L2/measured) | 7 건 | B | https://github.com/changgi/archive-keeper/blob/main/data/events/2026-12-09.jsonl |
| 예제 기록물 15건을 근거로 원문 조회·금액 계산 (L2/measured) | 15 건 | B | https://github.com/changgi/archive-keeper/blob/main/data/records |
| 회귀 테스트 14건 통과 · 실패 0건 (중복·중요도·승인·거절 포함) (L2/measured) | 14 건 | B | https://github.com/changgi/archive-keeper/blob/main/tests/test_policy.py |
| 외부 발송·일정 확정은 승인 전 실행되지 않고, 거절하면 대안 산출물로 바뀐다 (L2/code) | — | C | https://github.com/changgi/archive-keeper/blob/main/src/archive_keeper/agent.py |
| 확인하지 못한 값은 지어내지 않고 [확인 필요: …] 로 남긴다 (L1/ai) | — | E | — |

## 측정불가 (감점 없음)
- 실제 기관 데이터에서의 시간 절감(25~40분 → 30초) — 합성 시나리오 기준 추정 — 실측하지 않았다
- 실제 메일·캘린더 시스템 연동 성공률 — 샌드박스 어댑터만 있다 — 연동 전
- 자유 추론 모드(--mode live)의 판단 정확도 — 표본 실행이 아직 없다
