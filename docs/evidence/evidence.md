# 서명된 검증 증적 — README.md

- 판정 엔진 public-sector-gate 1.0.0 · 증적 엔진 1.0.0
- 검사 **100.0 (A+)** → 재검사 **100.0 (A+)** · 결과 **resolved**
- 서명 HMAC-SHA256 · 키 지문 `8bdd53c4ed220bfe`

| 단계 | 시각 | 내용 | 해시(앞 12) |
|---|---|---|---|
| 1 check | 2026-12-15T04:41:38 | frame 통과, bench 통과, offline 통과 | `b635fedbb794` |
| 2 fix | 2026-12-15T04:41:38 | 틀 0개 · 제안만 | `fc570ab3235e` |
| 3 recheck | 2026-12-15T04:41:38 | frame 통과, bench 통과, offline 통과 | `4fc4d5ffdaca` |

## 검증

```bash
python3 skills/public-sector-gate/scripts/evidence_chain.py --verify docs/evidence/evidence.json
```

변조가 있으면 `--verify` 가 종료 코드 1 로 알린다. 증적은 «통과 주장»이 아니라 «검사 이력»이다.
