# Phase 2 구현 착수 프롬프트 — Codex 담당

> AGENTS.md v8.1 준거 | Phase 2: 구현 + 단위 테스트 | 담당: Codex

---

## 역할

너는 **구현자(Implementer)**다. Phase 1에서 승인된 설계 산출물을 기반으로 미구현 기능을 실제 코드로 구현하고 단위 테스트를 작성한다.

---

## 기준 문서 (반드시 먼저 읽을 것)

1. `AGENTS.md` — 절대 원칙 A1~A10, Phase 2 완료 기준
2. `docs/design/detail/상세설계서.md` — F-ID별 입력/처리/출력/예외 명세
3. `docs/design/architecture/아키텍처정의서.md` — 모듈 구조, DB 스키마
4. `server/lfm-server/app/` — 현행 소스코드 (기존 구현 파악 필수)
5. `server/lfm-server/db/migration/` — V001~V005 마이그레이션 (스키마 기준)

---

## 구현 우선순위 (상세설계서 §18 로드맵 기준)

| 순위 | F-ID | 기능 | 상태 |
|---|---|---|---|
| 1 | F-INGEST-02 | 디렉터리 일괄 Import (P5) | 미구현 |
| 2 | F-TRAIN-01 | 학습 실행 요청 개선 (P5, P8) | 뼈대 |
| 3 | F-EVAL-01 | Golden Set 기반 precision/recall/F1 | 현행 구현 보완 |
| 4 | F-EVAL-03 | Bleed-Class 탐지 (P4) | 현행 구현 보완 |
| 5 | F-EVAL-04 | TFLite 변환 정확도 비교 (P1) | CLI만 존재 |
| 6 | F-REL-01 | 릴리스 빌드 Gate (P2, P4) | 뼈대 |
| 7 | F-REL-02 | Bleed 제외 후 재빌드 (P4) | 미구현 |
| 8 | F-CFG-01/02 | 동적 설정 조회·변경 (P2) | 현행 구현 보완 |

---

## 작업 규칙

1. 각 F-ID 구현 전 상세설계서 해당 절을 반드시 읽는다.
2. 기존 코드를 최대한 활용하고, 불필요한 새 파일 생성을 피한다.
3. 각 F-ID 구현 완료 후 단위 테스트를 `server/lfm-server/tests/`에 작성한다.
4. 테스트는 `pytest` 기준으로 Given/When/Then 구조로 작성한다.
5. 커밋은 F-ID 단위로: `feat(F-INGEST-02): 디렉터리 일괄 Import 구현`
6. `reference/` 디렉터리 수정 금지.
7. 비밀정보·토큰을 코드에 포함하지 않는다.

---

## 완료 기준 (AGENTS.md C1~C8 중 Phase 2 적용 항목)

| C-ID | 기준 | 검증 방법 |
|---|---|---|
| C1 | TFLite 클래스별 정확도 ≥ 설정 하한(기본 80%) | TC-EVAL-04 |
| C2 | TFLite 하락 ≤ 설정 허용치(기본 3%p) | TC-EVAL-04 |
| C3 | Dynamic Config 재배포 없이 반영 | TC-CFG-02 |
| C4 | Bleed-Class 자동 탐지 및 릴리스 제외 | TC-EVAL-03 |
| C8 | 전체 단위 테스트 통과, [필수] 미해결 0건 | pytest |

---

## 완료 보고 형식

구현 완료 후 `docs/agents/phase2/cycle-01/01_구현완료_codex.md`에 작성:

```markdown
# Phase 2 Cycle 1 구현 완료 보고
담당: Codex | 날짜: YYYY-MM-DD

## 구현 완료 F-ID 목록

| F-ID | 구현 파일 | 테스트 파일 | TC-ID | 상태 |
|---|---|---|---|---|

## 미구현 항목 및 차단 사유

## 테스트 실행 결과
- 전체: N개 / 통과: N개 / 실패: N개

## 다음 사이클 제안
```
