# Phase 4 설계 확정 (Claude 오케스트레이터)

> **작성일**: 2026-12-10  
> **근거**: 쟁점-P4-01 Claude 분석(01) + Codex 검토(02) + Cycle 6 구현 현황  
> **해결 P-ID**: P1·P2·P3·P4·P7·P8 | **완료 기준**: C1~C9

---

## 1. 설계 확정 배경

쟁점-P4-01 Codex 검토(02)의 핵심 반박 2건이 **Cycle 6에서 모두 해결**됐다:

| Codex 반박 | Cycle 6 해결 여부 |
|---|---|
| "TFLite 변환 코드·실행 환경 없음" | ✅ `tflite_export.py` + `inference_adapter.py` 구현 |
| "Golden 바이트 접근 경로 없음" | ✅ `golden_manifest_reader.py` 구현 |

Codex가 "B 우선 → P1 측정은 다음 사이클" 조건부 권고를 한 전제가 소멸됐으므로 **C 확장(①②③④⑤)** 으로 확정한다.

---

## 2. Phase 4 범위 확정 — C 확장

| 영역 | 내용 | 완료 기준 |
|---|---|---|
| ① DB 통합 | MySQL Docker에서 V001~V005 migration + bootstrap_all 1회 실행 | 모든 테이블·역할·운영자 삽입 성공 |
| ② 권한 전면 적용 | 중요 API 라우트 전부 `require_capability` 미들웨어 적용 + 테스트 130+ | 미인증 요청 → 401/403 확인 |
| ③ UI 빌드·테스트 | `npm run build` 성공 + `vitest run` 통과 + 5개 페이지 수동 확인 | 빌드 에러 0, Vitest 통과 |
| ④ Docker 통합 | `docker compose up` → MySQL + 서버 + UI 3컨테이너 통신 | health check 3개 통과 |
| ⑤ FP32 vs TFLite 측정 | Golden 세트 이미지로 Keras FP32 vs TFLite float32 정확도 차이 측정 | accuracy_drop ≤ 3% (C2), per-class 보고 |

**명시적 제외**:
- 스마트폰 실기 테스트 (Phase 5)
- feeder Flutter 완성 (Phase 5)
- 보안 침투·부하 테스트 (Phase 5)

---

## 3. 사이클 구성 (3 사이클)

### Cycle 1 — 서버 품질 (짝수: Claude 설계 + Codex 실행)

**범위**: 영역 ①② + pyproject.toml tensorflow 추가

| 태스크 | 내용 |
|---|---|
| T1-1 | `pyproject.toml` optional-dep `tflite = ["tensorflow>=2.16"]` 추가 |
| T1-2 | MySQL Docker 환경에서 V001~V005 migration 순서 검증 스크립트 작성 |
| T1-3 | `bootstrap_all.py` 실행 → 테이블·역할·운영자 삽입 확인 테스트 |
| T1-4 | 모든 API 라우트 `require_capability` 적용 (현재 미적용 엔드포인트 목록화 후 처리) |
| T1-5 | 권한 테스트 추가 → 전체 테스트 130+ 목표 |

완료 기준: C3·C8 충족 / MySQL 실환경 migration 성공

### Cycle 2 — Docker + UI (홀수: Codex 설계 + Claude 검토)

**범위**: 영역 ③④

| 태스크 | 내용 |
|---|---|
| T2-1 | `docker/docker-compose.yml` MySQL·서버·UI 헬스체크 보완 |
| T2-2 | `docker compose up` 종단간 연기 테스트 스크립트 (curl health check) |
| T2-3 | Admin UI `package.json` 의존성 고정 + `npm run build` CI 단계 추가 |
| T2-4 | Vitest 설정 + 컴포넌트 5개 단위 테스트 |
| T2-5 | 5개 페이지(대시보드·클래스·이미지·릴리스·운영자) 수동 확인 체크리스트 |

완료 기준: C6·C7 부분 충족 / Docker 3컨테이너 health check 통과

### Cycle 3 — Golden FP32 vs TFLite 측정 (짝수: Claude 설계 + Codex 실행)

**범위**: 영역 ⑤ + C1·C2 최종 수치 확인

| 태스크 | 내용 |
|---|---|
| T3-1 | `ops/measure_tflite_accuracy.py` 작성 — Golden 버전 ID + Keras 경로 + TFLite 경로 인수 받아 비교 |
| T3-2 | `validate_tflite_accuracy_with_keras` 통합 — pyproject.toml `tflite` dep 설치 환경에서 실행 |
| T3-3 | 결과를 `evaluation_run` 테이블에 기록 (run_type='tflite_vs_keras') |
| T3-4 | C1 (클래스별 정확도 ≥ 80%) + C2 (accuracy_drop ≤ 3%) 수치 확인 |
| T3-5 | 보고서: per-class 정확도·disagreements·max_abs_error JSON → `docs/agents/phase4-품질검증/측정결과/` |

완료 기준: C1·C2 수치 확인 / P1 서버측 격차 초기 측정값 확보

---

## 4. 완료 기준 갱신 (C1~C9)

| ID | 목표 | Phase 4 사이클 |
|---|---|---|
| C1 | TFLite 클래스별 정확도 ≥ 80% | Cycle 3 |
| C2 | 정확도 하락 ≤ 3% | Cycle 3 |
| C3 | Dynamic Config 즉시 반영 | Cycle 1 (MySQL 연동) |
| C4 | Bleed-Class 탐지 | Phase 3 Cycle 2 완료 |
| C5 | Isolation Storage | Phase 3 Cycle 1 완료 |
| C6 | 간섭 시각화·이미지 조회 API | Cycle 2 (UI 연동) |
| C7 | 파이프라인 아키텍처 일치성 | Phase 3 Cycle 6 완료 |
| C8 | 테스트 130+, 필수 미해결 0건 | Cycle 1 |
| C9 | 사용자 최종 승인 | Cycle 3 종료 후 |

---

## 5. Codex 반박 사항 처리 결과

| Codex 지적 | 처리 |
|---|---|
| `accuracy_drop` 이름·의미 혼동 | ✅ Cycle 6에서 `validate_tflite_accuracy_with_keras`에 `accuracy_drop = 1 - agreement_rate` 명확히 분리 |
| 평가 이미지 바이트 경로 미확인 | ✅ `golden_manifest_reader.iter_golden_samples` 구현 |
| TF 의존성 미등록 | Cycle 1 T1-1에서 처리 |
| feeder·보안·운영 항목 명시 | 명시적 Phase 5 제외로 처리 |

---

*출처: 쟁점-P4-01 Claude 분석(01)·Codex 검토(02) — 확인일: 2026-12-10*  
*출처: Cycle 6 커밋 `053abfc` — 확인일: 2026-12-10*  
*해결: P1·P2·P3·P4·P7·P8*
