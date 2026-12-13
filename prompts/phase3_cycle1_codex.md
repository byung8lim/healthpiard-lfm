# Phase 3 Cycle 1 프롬프트 — 통합 테스트 + 결함 개선

> AGENTS.md v8.1 준거 | Phase 3: 통합 테스트 + 결함 개선 | 담당: Codex

---

## Phase 3 목표

Phase 2에서 단위 테스트로 검증한 개별 기능들을 실제 DB + 실제 파일 저장소 환경에서 End-to-End로 검증하고 발견된 결함을 개선한다.

---

## Cycle 1 작업 범위

### 1. Docker Compose 환경 기동 확인

```bash
cd server/lfm-server
docker compose up -d
# MySQL 8.4 + lfm-server 기동 확인
```

### 2. DB 마이그레이션 적용

```bash
python -m db.scripts.apply_migration
# V001~V006 순서대로 적용
```

### 3. E2E 통합 테스트 실행 (상세설계서 §10.3)

`tests/test_e2e_pipeline.py`가 없으면 작성 후 실행:

```
① POST /api/v1/images (이미지 10장) → class_assignment 확인
② POST /api/v1/snapshots → manifest_hash 고정 확인
③ POST /api/v1/training → run_id 반환, Worker 큐 등록 확인
④ 평가 실행 → confusion_matrix_entry 생성 확인
⑤ POST /api/v1/releases/build → gate_flags 반환 확인
⑥ POST /api/v1/releases/{id}/approve → approved 상태
⑦ POST /api/v1/releases/{id}/activate → active 상태, ETag 반환
```

### 4. C1·C2 검증 (TFLite 정확도)

```bash
# 실제 모델이 없으면 더미 Keras 모델 생성 후 TFLite 변환
python -m evaluation.tflite_validation --run-id <id>
# C1: 클래스별 F1 ≥ 0.80 확인
# C2: Float32↔TFLite F1 차이 ≤ 0.03 확인
```

### 5. Dynamic Config E2E 검증 (C3)

```
PUT /api/v1/config/release/min_class_accuracy → 0.75
POST /api/v1/releases/build → 새 기준 적용 확인
```

### 6. 발견 결함 수정

통합 테스트 중 발견된 결함을 즉시 수정하고 커밋한다.

---

## 완료 기준 (C1~C8 전체)

| C-ID | 기준 | 검증 방법 |
|---|---|---|
| C1 | TFLite 클래스별 정확도 ≥ 80% | E2E 테스트 |
| C2 | TFLite 하락 ≤ 3%p | E2E 테스트 |
| C3 | Dynamic Config 즉시 반영 | E2E 테스트 |
| C4 | Bleed-Class 탐지·제외 | E2E 테스트 |
| C5 | 격리 복원·회귀 테스트 재활용 | E2E 테스트 |
| C6 | 간섭 행렬·이미지 조회 API | E2E 테스트 |
| C7 | 파이프라인 아키텍처 명세 100% 일치 | 코드 검토 |
| C8 | 전체 테스트 통과, [필수] 미해결 0건 | pytest |

---

## 완료 보고 형식

`docs/agents/phase3/cycle-01/01_통합테스트_결과.md`에 작성:

```markdown
# Phase 3 Cycle 1 통합 테스트 결과
담당: Codex | 날짜: YYYY-MM-DD

## E2E 테스트 결과
- 전체 단계: N개 / 통과: N개 / 실패: N개

## C1~C8 충족 현황
| C-ID | 충족 | 비고 |
|---|---|---|

## 발견 결함 및 수정 내역

## Gate 3 준비 상태
```

---

## 주의사항
- `reference/` 수정 금지
- Docker가 없으면 SQLite in-memory로 대체하여 E2E 흐름 검증
- 커밋: `test(phase3): E2E 통합 테스트 Cycle 1`
