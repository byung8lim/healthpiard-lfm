# 쟁점-01 — 검토 (Codex)

> 검토일: 2026-11-29  
> 범위: Claude 다각도 분석, Phase 1 목표, Phase 2 Cycle 1 아키텍처, V-1 보완, 참조 v3 구현

## A. 전체 평가

Claude가 문제를 “제외 승인”과 “그 결과 배포되는 모델의 출력 의미” 사이의 공백으로 좁힌 점은 정확하다. A/B/C/D의 비용·운영성 비교도 이해하기 쉽고, 특히 B를 단순한 라벨 삭제로 표현했을 때 사용자 점수가 어떻게 달라지는지 문제를 제기한 것은 유효하다. Phase 2 §4.3은 후보와 승인만 정하고 제외 후 모델 처리 흐름을 정하지 않았으며, V-1도 안전 기본값으로 재학습·재변환과 원본 차원 보존을 요구한다. (Phase 2 Cycle 1 §4.3, §2.6; V-1 §1.3 B.2, §4.2)

다만 C를 “A의 깨끗함과 B의 빠름을 함께 얻는 중간안”이라고 추천한 근거는 다소 낙관적이다. v3에는 새 분류기 생성, 백본 동결, 두 단계 학습, 클래스 ID 기반 헤드 이식 기능이 이미 있어 C의 구현 가능성은 높다. 그렇다고 매번 수십 분 안에 끝나거나 기존 성능이 보존된다는 보장은 없다. 새 클래스 집합용 학습 데이터, 체크포인트 무결성, 충분한 검증 표본, 기기 재인증이 모두 필요하다. 본 검토는 **C에 조건부 동의**한다. 자동 기본 경로는 C를 평가 후보로 만들되, 품질·증거가 부족하거나 성능이 악화되면 자동 승격하지 않고 A 또는 운영자 검토로 넘겨야 한다.

## B. 접근 A (전체 재학습) 재검토

- **장점 재확인:** 제외 클래스를 뺀 불변 snapshot으로 새 모델을 학습하면 출력 클래스 수와 라벨맵이 일치한다. 별도 점수 재해석 규칙이 없어 가장 이해하기 쉽다. 기존 trainer는 snapshot 고정, TEST 분리, 누락 클래스·split 검사를 이미 수행한다 (`core.py:185-217`).
- **단점 재확인:** v3 `auto_orchestrator.py:304-322`는 최대 prune round를 검사하고, 통과 전이면 약한 클래스를 정리한 뒤 `onlyActiveClasses=True` 새 snapshot과 부모 연결 job을 만든다. 매 회 재학습이 단순히 자동 루프를 “멈춘다”고 할 수는 없지만, GPU/시간 비용이 반복 한도 안에 소비되고, 낮은 품질이 반복되는 경우 round 소진을 앞당긴다. 따라서 주기 지연과 비용 부담은 타당한 우려다.
- **Claude가 놓친 함정:** 제외 승인만으로 학습 입력에서 원본 이미지가 삭제되거나 기존 라벨 이력이 변경되어서는 안 된다. 제외 사유가 클래스 전체 retire인지 특정 릴리스 범위인지도 구별해야 한다. 승인된 제외 목록을 새 snapshot manifest에 고정하고, 원본 snapshot·평가 결과는 불변 유지해야 재현 가능하다. 또한 A도 기존 이미지 분포·잔여 클래스의 모호함을 자동으로 고치지 않는다. “깨끗한 출력 구조”는 “높은 정확도”와 다르다.
- **Phase 2 §단위 반영 가능성:** §4.8 오케스트레이션에 승인 이벤트→새 snapshot→새 `training_run`→평가→릴리스 후보 전이를 추가하면 가능하다. §3 `training_run.parent_run_id`가 이미 있어 계보 필드 자체는 신규가 아니다(§3.3). `trigger_reason`, 제외 대상/범위, 승인 이벤트 참조, 생성 snapshot 해시, 자동 반복 소비 여부를 함께 기록해야 한다. §2.6 Release는 새 run에 대한 Gate와 활성화 승인을 그대로 적용해야 한다.
- **집계 불변:** 기존 평가·혼동행렬을 덮어쓰지 않고 새 모델의 새 `evaluation_id`로 계산한다면 §4.9와 충돌하지 않는다. 비교는 공통 Golden 버전과 클래스 집합으로 제한하고, 제외 전후 모집단이 달라진 비교는 별도 지표로 표시해야 한다.

## C. 접근 B (라벨맵만 축소) 재검토

- **장점 재확인:** 모델을 다시 실행하지 않고 릴리스 패키지 메타만 바꾸는 것은 가장 빠르다. 운영자가 이 방법을 승인하는 특수 상황에서는 기존 모델 해시와 새 릴리스 메타를 명확히 구분할 수 있다.
- **단점 재확인:** Claude가 지적한 출력 인덱스와 라벨맵 불일치는 실재한다. v3 변환기는 모델 출력 shape를 고정하고, 샘플별 TFLite 출력 shape와 native 출력 shape가 다르면 실패 처리한다 (`export.py:21-38, 49-50`). 모델이 3개 출력을 내는데 `labels.json`만 2개로 자르면 feeder 구현에 따라 인덱스 오류 또는 의미가 다른 점수를 낼 수 있다.
- **Claude가 놓친 함정:** B-2 “남은 점수 재정규화”는 제외 클래스의 확률 질량을 버리고 조건부 점수로 바꾸는 행위다. 순위(argmax)는 제외 클래스가 최고일 때 B-3와 같을 수 있지만, confidence threshold와 불확실성 해석은 달라진다. B-1은 `no_prediction`을 별도 결과로 보존해야 한다. TFLite는 고정 입력·출력 텐서를 제공하는 런타임이며, 제외 클래스 처리 정책을 정해주는 표준 추론 관례가 있는 것은 아니다. 따라서 “TFLite 표준”으로 B-1/2/3 중 하나를 정당화할 수 없다.
- **Phase 2 §단위 반영 가능성:** `release_meta`에 원 모델 클래스맵 해시·활성 클래스맵 해시·출력 인덱스→클래스 ID 전체 매핑·정책·버전을 추가하고, `/api/v1` 릴리스 메타 계약과 feeder 응답 검증을 바꿔야 한다. `original_label_map_size`만으로는 클래스 ID와 출력 인덱스 정합을 보장하지 않는다. 다만 이 방식은 권장 기본 경로에서 제외한다.
- **집계 불변:** 과거 `confusion_matrix_entry`를 수정하지 않으면 저장 불변성 자체는 유지된다. 그러나 새 추론 점수를 기존 클래스맵 평가와 섞거나, 행렬에서 제외 클래스를 지운 뒤 다시 집계하면 §4.9 위반이다. 평가별 `label_map_hash`, 원 출력 벡터, 예측 누락/제외 사유를 고정하고 별도 scope/evaluation으로 보관해야 한다. “유지되나?”의 답은 **정책을 지키면 유지 가능하지만, B 자체가 불변을 보장하지 않는다**이다.

## D. 접근 C (분류 레이어 재학습) 재검토

- **장점 재확인:** v3 `core.py:86-101`에서 두 모델군 모두 `include_top=False` 또는 전용 backbone 위에 `Dense(count, activation='softmax', name='food_logits')`를 붙인다. `configure_phase`는 `food_logits`를 학습 가능하게 두고 `phase != finetune`이면 그 외 후보 레이어를 동결한다 (`core.py:104-110`). 이는 backbone을 고정하고 새 분류기만 학습하는 C의 핵심 구성이 실무상 가능함을 보여준다. Keras 공식 가이드도 사전학습 backbone을 동결하고 새 분류기를 얹어 학습하는 전이학습 절차를 설명한다 ([Keras Transfer Learning & Fine-tuning](https://keras.io/guides/transfer_learning/)).
- **단점 재확인:** C도 학습·검증·변환 비용이 0은 아니다. 수십 분~1시간, A 대비 1/10~1/20이라는 Claude 수치는 프로젝트 벤치마크 근거가 없으므로 사실로 확정하면 안 된다. 또한 백본 특징이 잔여 클래스 구분에 충분한지는 데이터로 확인해야 한다. 기존 분류기 출력 뉴런을 잘라내는 게 아니라 새 클래스 수로 헤드를 생성해야 한다.
- **Claude가 놓친 함정:** v3 `transplant_head`는 클래스 ID가 같은 이전 헤드 가중치를 복사하고 새 클래스 가중치는 초기화한다 (`core.py:125-147`). 다만 대상 클래스 순서가 바뀌거나 제외 집합이 달라질 때 인덱스 매핑을 검증해야 한다. `configure_phase`에서 BatchNormalization을 학습 불가로 두는 처리는 유용하지만, 재컴파일·optimizer 초기화, seed와 split 고정, 학습률·epoch/early stop 기준, checkpoint의 모델군·입력 크기·backbone hash 검증이 설계에 필요하다. 새 snapshot은 TRAIN/VALIDATION/TEST 모두에서 제외 클래스 대상 데이터가 빠져야 한다. 단순히 TRAIN에서만 제거하면 TEST 지표 모집단과 출력 라벨이 불일치한다.
- **Phase 2 §단위 반영 가능성:** §3.3은 `phase_statuses`, `parent_run_id`, snapshot, config, artifact hash를 이미 가진다. 신규 `phase_plan`과 **초기화 출처**(`source_run_id`, `source_artifact_hash`, `backbone_hash`), 클래스맵 해시, fine-tune 대상/동결 정책, seed/optimizer 참조를 `training_run` 또는 별도 `training_phase`에 넣어야 한다. 모델 artifact 메타에는 출력 수·클래스 인덱스 순서·backbone/head 출처를 고정한다. `/admin-api/training-runs` 또는 §2의 학습 생성 endpoint 입력에도 `phase_plan`, source run, 승인 제외 클래스, 목적 snapshot을 추가한다. C는 새 산출물이므로 TFLite 비교, Golden 클래스별 Gate, 기기 인증을 전부 다시 통과해야 한다(Phase 2 §4.7, §2.6; v3 `export.py:39-88`).
- **집계 불변:** 새 snapshot·run·evaluation ID를 쓰고 이전 행렬을 수정하지 않으면 원칙 유지. 하지만 비교는 같은 Golden 라벨 모집단·버전만 허용한다. 제거 클래스가 포함된 예전 평가를 새 2-class 평가와 같은 지표 행으로 합산하면 안 된다.

## E. 접근 D (운영자 선택) 재검토

- **장점 재확인:** 긴급성이나 회귀 상황처럼 비용과 위험의 균형이 다를 수 있다는 점은 합리적이다. 기존 §2.6에 승인 이벤트 및 예외 범위가 있으므로 사람의 판단 자체를 기록하는 기반도 있다.
- **단점 재확인:** A/B/C 모두 운영 지원하면 실질적으로 세 가지 학습·릴리스 경로와 각기 다른 장애·검증·되돌리기 정책을 유지해야 한다. 선택 입력만 추가하는 작은 UI 기능으로 끝나지 않는다.
- **Claude가 놓친 함정:** 승인자는 목적과 위험을 근거로 전략을 선택해야 하고, 전략이 현재 config·모델군·데이터 조건에 허용되는지 서버가 검사해야 한다. “긴급하니 B” 같은 선택도 활성화 Gate를 자동 우회해서는 안 된다. 또한 사용자가 원한 제외가 모델 전체의 재학습을 뜻하는지 단일 릴리스에만 적용되는지 명확해야 한다.
- **Phase 2 §단위 반영 가능성:** `release_approval.exclusion_strategy`는 승인 시점에 붙이기보다 제외 작업/파생 run의 명령에 두고, `approval_event`와 연결하는 편이 추적에 맞다. §2.3 승인 API, §2.4 학습 요청, §2.6 Release 모두 수정 필요. 세 전략 지원 전제와 가이드라인을 Phase 2에서 확정하기보다 C를 기본으로 두고 제한된 override를 별도 결정으로 남기는 것이 범위에 맞다.
- **집계 불변:** 전략 선택을 기록하는 것은 불변성에 도움이 될 수 있지만, 같은 run/evaluation 레코드의 결과 덮어쓰기를 막는 보장은 별도로 필요하다. 접근별 버전·scope가 분리되면 원칙과 양립한다.

## F. 5번째 접근 제안 (있다면)

**없음 — 현재는 별도 접근으로 추가할 가치가 낮다.** 지식 증류는 teacher가 배운 분포를 student에 전달할 수 있지만, 이번 문제는 한 클래스를 제외했을 때 출력 계약과 학습 경로를 정하는 것이다. C는 이미 같은 백본에서 새 헤드를 학습해 새 출력 계약을 만드는 직접적인 방법이다. 증류를 추가하면 teacher 출력·온도·손실·student 검증 등 새 설정과 평가 부담이 생긴다. 모델 크기·지연 개선 목표도 Phase 1 범위에 없다. 점진적 재학습 역시 optimizer/checkpoint 상태와 과거 데이터 분포 변화를 다뤄야 하므로 단순 헤드 재학습보다 안전하다고 볼 근거가 없다. 성능 문제를 계측한 뒤 별도 쟁점으로 검토하는 편이 낫다.

## G. Claude 질문 5개 답변

### G.1 접근 C의 MobileNetV3/EfficientNet-Lite0 궁합

**예, 기술적으로 실무 가능하다.** 두 backbone 모두 v3에서 별도 Dense softmax head를 가진다 (`core.py:86-101`). v3가 backbone 동결 단계와 클래스 ID 기준 weight transplant도 구현했다 (`core.py:104-147`). Keras도 backbone 동결 후 새 분류기를 학습하는 방식을 공식 안내한다 ([Keras guide](https://keras.io/guides/transfer_learning/)). 다만 “잘 작동”은 정확도 목표를 보장한다는 뜻이 아니다. 잔여 클래스 Golden 기준과 TEST를 통과해야 하며, 시간 절감률은 각 모델군·데이터 양에 대한 실제 측정 전에는 미정이다.

### G.2 접근 B의 점수 해석 정책 B-1/2/3 평가

**TFLite 표준 관례에 맞는 단일 선택지는 없다.** TFLite 모델 출력은 모델이 내보낸 텐서이며, 라벨과 의미는 앱이 동봉된 메타/계약으로 해석한다. 안전한 선택은 정책을 모델 계약으로 명시하는 것이다. B를 불가피하게 쓴다면 제외 클래스가 최고인 경우 B-1 `no_prediction`이 가장 보수적이다. B-2는 조건부 정규화 점수라고 이름 붙여 원 확률로 표시하지 말아야 하고, B-3는 순위만 바꾸므로 confidence를 그대로 보여주면 안 된다. 이 때문에 B는 기본 경로로 권하지 않는다.

### G.3 5번째 접근 가치

**현 단계에서 없음.** 증류는 이 문제의 직접 해법보다 복잡하고, 목표가 명시되지 않았다. C의 품질 한계가 실제로 관측되거나 모바일 크기/지연 목표가 생길 때 별도 실험으로 평가할 수 있다.

### G.4 v3 `max_auto_prune_rounds` 상충

**구조적 상충은 없지만 반복 예산과 충돌할 수 있다.** v3는 round 상한을 검사한 뒤 초과면 중단하고, 아니면 정리·새 snapshot·부모 job 생성으로 다음 반복을 만든다 (`auto_orchestrator.py:304-330`). 제외 후 C 또는 A를 새로운 반복으로 계산하면 승인 제외가 prune round를 소비하는지, 별도의 exclusion attempt 한도인지 명시해야 한다. 자동 트리거가 승인 이벤트를 반복 생성하지 않도록 멱등키와 `trigger_reason`도 필요하다. 운영자 승인 없는 Bleed 후보는 학습 클래스를 제거하지 않는다(Phase 2 §4.3).

### G.5 집계 불변 원칙과 접근 B

**레코드 불변으로는 유지 가능하지만, 모집단 의미는 바뀐다.** 과거 행렬을 고치지 않고 새 출력 계약·평가 scope를 만들면 불변 원칙에 합치한다. 제외 클래스를 행렬에서 지우거나 기존 평가에 사후 적용해 점수를 다시 쓰면 위반이다. 같은 클래스 집합·Golden 버전·라벨맵 해시일 때만 직접 비교하고, 그 외 비교는 새 모집단이라고 표시해야 한다(Phase 2 §4.2, §4.9).

## H. 추천 변경 여부

- **최종 판정**: **부분 동의**
- **근거**: C가 직접적인 기본 경로이고 v3 구현과도 잘 맞는다. 다만 C의 속도와 기존 품질 보존은 문서의 사실이 아니라 실측할 가설이다. 자동 실행은 새 평가 후보를 만드는 데까지 허용하고, Golden·TFLite·기기 Gate 통과와 기존 운영자 release 승인을 모두 거쳐야 활성화한다.
- **보강 조합**: C 실패·표본 부족·품질 하락 시 자동 반복을 멈추고 운영자 검토(D의 제한적 승인 경계)로 전환한다. A는 승인된 fallback으로 둘 수 있으나, 어떤 지표에서 호출할지 검증 전에는 자동 안전망으로 선언하지 않는다. B는 긴급 예외 포함 기본 설계 범위에서 제외한다.

## I. 추천 접근의 Phase 2 반영 상세 재검증

Claude §4의 C 반영안은 큰 방향은 맞지만 실제 명세에는 다음이 더 필요하다.

1. **스키마 (§3):** `training_run.phase_plan` enum (`full_retrain`, `classifier_only_finetune`)과 `source_run_id`만 두면 부족하다. `source_artifact_hash`·`backbone_hash`, `class_map_hash`, `exclusion_decision_id/approval_event_id`, 대상 클래스 버전 집합, 초기화 방법(기존 잔여 클래스 head 이식/신규 초기화), 동결 레이어 정책 버전, seed/config version을 실행 시점에 고정한다. 체크포인트 파일 경로는 가변 저장 위치라 hash와 객체 참조를 함께 저장한다. `parent_run_id`는 계보 연결로 재사용 가능하나, 자동 반복 번호와 제외 사유를 혼동하지 않도록 `trigger_reason`이 필요하다.
2. **Snapshot:** 기존 §3.2의 불변 manifest 원칙을 따른 별도 `snapshot_id`가 필수다. TRAIN/VALIDATION/TEST 각 split에서 승인 제외 클래스가 없는지 검증하고, 남은 클래스별 최소 지원량 미달이면 학습 시작 대신 `blocked`와 누락 사유를 낸다. 평가용 Golden은 제외 승인 시 임의로 편집하지 않는다. 새 활성 클래스맵에 대한 Golden 표본이 없으면 §2.6 Gate를 차단한다.
3. **API (§2):** 학습 생성 API 입력에 `phase_plan`, `source_run_id`, `exclusion_approval_event_id`, `target_class_version_ids`, `snapshot_id` 또는 snapshot 생성 요청, `idempotency_key`를 명시한다. 응답에는 파생 `training_run_id`, resolved class map/hash, source artifact hash, 단계 상태를 돌려준다. 별도 `POST /admin-api/training-runs/{id}/retry`로 경로를 바꾸지 말고 새 run으로 표현한다.
4. **평가·변환:** 새 TFLite의 출력 차원과 `labels.json` 길이·순서를 검증한다. Keras↔TFLite 비교, TEST/Golden 클래스별 정확도, 클래스별 표본수, 전처리 계약, 실제 인증 기기 조합을 새 run에 대해 재실행한다. v3 `export.py:49-50, 77-88`도 출력 shape와 클래스 Gate를 확인한다. 양자화는 Phase 1 Out of Scope이므로 이번 해결책의 필수 조건으로 끌어오지 않는다.
5. **릴리스·승인:** 기존 3-class active release는 새 2-class 모델이 승인·활성화될 때까지 유지한다. 새 릴리스는 `source_run_id`, `training_run_id`, `label_map_hash`, `golden_version`, 평가 ID, 제외 승인 이벤트를 연결한다. 자동 학습 성공만으로 활성 전환하지 않는다. §2.6의 명시 승인과 원자 활성화 경로를 보존한다.
6. **집계와 감사:** 모든 지표에 `evaluation_id`, scope, `label_map_hash`, Golden 버전, config 버전, 분모를 기록한다. 기존 평가의 수정·합산 금지, 비교 가능 조건, 제외 클래스 표기, 모델 복원 절차를 §4.9와 release lifecycle에 추가한다. 이미 설치된 단말이 이전 릴리스를 계속 추론하는 기간과 지원 종료 방식은 운영·법무 정책 입력이 필요한 별도 결정이다. 법적 보존·삭제 판단을 기술 문서가 임의로 정하지 말고, 승인·범위·기간·근거 참조를 저장할 수 있게 해야 한다.

## J. Claude 최선안 작성자에게 전달할 요약

- **수용 가능한 추천:** 접근 C를 기본 후보로 삼는 방향에 부분 동의. v3의 MobileNetV3Large/EfficientNet-Lite0 구조에서 헤드 교체·동결 학습은 구현 가능하다.
- **보완 필수 사항:** C는 “헤드 차원 축소”가 아니라 새 클래스맵으로 헤드를 생성하고, snapshot·TEST·Golden·TFLite·기기 평가를 다시 수행하는 새 run이다. 시간비율과 품질 보존은 근거 있는 실측 전까지 추정치로 표시한다. 기존 행렬을 불변 보존하고, 서로 다른 클래스 모집단의 점수를 직접 비교하지 않는다. 실패 시 자동 활성화 없이 중단·운영자 검토로 보내며, 필요하면 A를 승인된 후속 경로로 둔다.
- **불확실한 지점·추가 조사 필요:** 모델군·클래스 수·잔여 데이터량별 C의 학습시간과 Golden 정확도, 클래스별 최소 표본, 백본 체크포인트 보존 경로/해시 및 호환성, exclusion 반복이 `max_auto_prune_rounds`에 포함되는지, 구 릴리스 지원·폐기 정책. 이 항목은 v3 코드 구조만으로 수치 결론을 낼 수 없다.

## 근거 및 출처

- Phase 1 목표: `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md` §1 P1·P4, §5.
- Phase 2 아키텍처: `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` §2.6·§3.3·§4.2·§4.3·§4.7·§4.8·§4.9.
- V-1 보완: `docs/agents/phase2.5-논리검증/cycle-V-1/03_모드B_보완_claude.md` §1.3 B.2, §4.2.
- v3 모델/학습: `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/core.py:86-110,125-147,185-217`.
- v3 자동 반복: `reference/healthpiard-lfm.v3/server/lfm-server/app/auto_orchestrator.py:304-330`.
- v3 TFLite 검증: `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:21-38,43-50,59-88`.
- [Keras Transfer Learning & Fine-tuning](https://keras.io/guides/transfer_learning/) - 확인일: 2026-11-29.
- [Keras Model Training APIs](https://keras.io/api/models/model_training_apis/) - 확인일: 2026-11-29 (학습 가능 여부 변경 후 재compile 필요).
