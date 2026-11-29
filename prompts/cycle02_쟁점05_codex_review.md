# Codex 지시서 — 쟁점-05 예외 스마트폰 적용 검토 (간소)

쟁점별 사이클 **검토 담당**. 핵심 3개 질문. `--sandbox workspace-write`.

## 입력

1. 검토 대상: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-05-예외처리폰적용/01_다각도분석_claude.md`
2. 참조:
   - Phase 2 §2.6 Release, §3.4 release_approval·release_meta·device_certification_matrix
   - V-1 §C.D.1 신규 11 (exception_scope 집행)
   - 쟁점-02 맹검 검증 결정 (exception_scope 서버 전용)
   - v3 `feeder/lib/main.dart` 통신 패턴

## 질문 3개

### 질문 1 — Y 폴링의 서버 부하와 1시간 주기

Claude 제안: 폴링 1시간 기본. 사용자 수가 커지면 부하 우려.
- 1시간 주기가 적절한가? 10분/1시간/6시간 중 어느 균형?
- 오프라인 grace period 7일이 과한가/부족한가?
- 실제 운영에서 대안 (ETag·Last-Modified 기반 캐시, 조건부 GET) 가치

### 질문 2 — exception_scope의 feeder 노출 범위

쟁점-02 결정: exception_scope 세부는 서버 측 전용.
- `/applicability` 응답의 요약된 `exception.message`로 충분한가?
- `mitigation_ref` URL 노출이 쟁점-02 맹검 검증 보안과 충돌하지 않는가?
- `class_version_ids`를 응답에 **절대** 넣지 않는 원칙 명확히

### 질문 3 — "block" severity의 사용자 영향

Claude 추천: severity='block' 시 추론 완전 차단.
- 사용자가 "이 기기 사용 불가" 알림을 받으면 앱 신뢰 손상 우려?
- 대안: 사용자에게 "제한 모드로 전환 (수동 라벨 입력)" 옵션 제공?
- Phase 2 §6.6 예외 승인 범위와 feeder 집행 강도의 일치

## 추가 확인

Claude 최종 추천: **Y 기본 + X 보조, Z 배제**.
- 동의/반대/부분 동의
- 누락된 필수 필드·플로우

## 출력

파일: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-05-예외처리폰적용/02_검토_codex.md`

구조:
```markdown
# 쟁점-05 — 검토 (Codex)

## A. 전체 평가
## B. 질문 1 — 폴링 주기·서버 부하
## C. 질문 2 — exception_scope 노출 범위
## D. 질문 3 — block severity 사용자 영향
## E. Claude 추천 최종 판정
## F. 전달 사항
```

## 규칙

- **쉬운 한국어** (전문 용어 괄호 풀이)
- 1200~1800 단어
- §단위 또는 파일:줄번호 인용

## 종료

- 질문 3개 답변
- 최종 판정 명시
- 파일 저장 성공
