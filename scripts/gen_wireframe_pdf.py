#!/usr/bin/env python3
"""어드민 화면설계서 PDF — 37개 화면 전체"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor, white, black
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, PageBreak, KeepInFrame,
    NextPageTemplate,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("Malgun",   "C:/Windows/Fonts/malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBd", "C:/Windows/Fonts/malgunbd.ttf"))

BASE = Path(__file__).parent.parent
DIAG = BASE / "docs/design/diagrams"
OUT  = BASE / "docs/design/pdf/어드민_화면설계_v1.0.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

PW, PH = A4
ML, MR, MT, MB = 15*mm, 15*mm, 18*mm, 15*mm

C_DARK  = HexColor("#0F172A"); C_BLUE  = HexColor("#1D4ED8")
C_GRAY  = HexColor("#6B7280"); C_LGRAY = HexColor("#F1F3F6")
C_LINE  = HexColor("#E2E8F0"); C_RED   = HexColor("#B91C1C")
C_GREEN = HexColor("#15803D")

def S(name, **kw):
    base = dict(fontName="Malgun", fontSize=9, leading=14, textColor=black)
    base.update(kw); return ParagraphStyle(name, **base)

sTitle = S("T",  fontName="MalgunBd", fontSize=20, textColor=C_DARK,  leading=26)
sSub   = S("Su", fontName="MalgunBd", fontSize=11, textColor=C_BLUE,  leading=16)
sBody  = S("B",  fontSize=9, leading=13, textColor=HexColor("#374151"))
sSmall = S("Sm", fontSize=8, leading=12, textColor=C_GRAY)
sBold  = S("Bd", fontName="MalgunBd", fontSize=9, leading=14)
sH3    = S("H3", fontName="MalgunBd", fontSize=10, leading=15, textColor=C_DARK)
sCode  = S("C",  fontName="Courier",  fontSize=8, leading=12, textColor=C_GRAY)

def add_page_num(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 8); canvas.setFillColor(C_GRAY)
    canvas.drawRightString(PW - MR, 8*mm, f"{doc.page}")
    canvas.drawString(ML, 8*mm, "Healthpiard LFM v4 — 어드민 화면설계서")
    canvas.setStrokeColor(C_LINE); canvas.line(ML, 10*mm, PW - MR, 10*mm)
    canvas.restoreState()

doc = BaseDocTemplate(str(OUT), pagesize=A4,
                      leftMargin=ML, rightMargin=MR,
                      topMargin=MT, bottomMargin=MB)
frame = Frame(ML, MB+6*mm, PW-ML-MR, PH-MT-MB-6*mm, id="main")

def cover_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(C_DARK); canvas.rect(0,0,PW,PH,fill=1,stroke=0)
    canvas.setFillColor(C_BLUE); canvas.rect(0,PH*0.42,PW,4,fill=1,stroke=0)
    canvas.setFont("MalgunBd", 32); canvas.setFillColor(white)
    canvas.drawCentredString(PW/2, PH*0.60, "어드민 화면설계서")
    canvas.setFont("Malgun", 16); canvas.setFillColor(HexColor("#94A3B8"))
    canvas.drawCentredString(PW/2, PH*0.52, "Healthpiard LFM v4  |  Admin UI Wireframe & Specification")
    canvas.drawCentredString(PW/2, PH*0.44, "v1.0  ·  2026-12-13")
    canvas.setFont("Malgun", 11); canvas.setFillColor(HexColor("#64748B"))
    canvas.drawCentredString(PW/2, PH*0.30, "본 문서는 LFM v4 어드민 시스템의 37개 화면에 대한")
    canvas.drawCentredString(PW/2, PH*0.25, "와이어프레임 시안 및 기능 명세를 포함합니다.")
    canvas.restoreState()

doc.addPageTemplates([
    PageTemplate(id="cover", frames=[Frame(0,0,PW,PH)], onPage=cover_page),
    PageTemplate(id="main",  frames=[frame], onPage=add_page_num),
])

story = []
story.append(NextPageTemplate("cover")); story.append(PageBreak())

# ── 목차
story.append(NextPageTemplate("main")); story.append(PageBreak())
story.append(Paragraph("화면 목차", sTitle)); story.append(Spacer(1, 4*mm))

SCREENS = [
  {"no":1,  "id":"LFM.AUTH.LOGIN",   "name":"로그인",           "png":"wf_01_auth_login.png",
   "purpose":"ID/PW 기반 로그인, 역할별 초기 화면 이동, 세션 관리.",
   "functions":[("로그인 폼","ID/PW 입력 후 로그인. 역할(어드민/QA/뷰어)에 따라 초기 화면 분기."),
                ("실패 처리","5회 연속 실패 시 계정 잠금 및 관리자 알림.")],
   "rules":["세션 유효시간 기본 8시간, 무활동 2시간 시 자동 로그아웃.","역할별 접근 가능 메뉴 서버 사이드 제어 (P2)."],
   "apis":["POST /api/auth/login","POST /api/auth/logout","GET /api/auth/me"]},
  {"no":2,  "id":"LFM.DASH.01",      "name":"대시보드",         "png":"wf_02_dashboard.png",
   "purpose":"파이프라인 전 단계 실시간 현황, Action Queue, KPI 타일, 최근 작업 이력 표시.",
   "functions":[("Action Queue","처리 필요 항목(블리-클래스/품질 판정/릴리스 승인)을 카드로 표시."),
                ("KPI 타일","총 클래스, 이미지, 격리, TFLite 하락폭 등 핵심 지표."),
                ("작업 이력","최근 파이프라인 작업 목록 (5건).")],
   "rules":["Action Queue 미처리 항목 없으면 빈 상태 메시지.","블리-클래스 1개 이상 시 빨간색 강조."],
   "apis":["GET /api/dashboard/summary","GET /api/pipeline/status","GET /api/activity/recent"]},
  {"no":3,  "id":"LFM.CLASS.LIST",   "name":"클래스 목록",      "png":"wf_03_class_list.png",
   "purpose":"등록 클래스 목록, 이미지 수·정확도·상태 조회, 신규 클래스 등록 진입.",
   "functions":[("클래스 목록 표","클래스명, 이미지 수, 정확도, 블리 여부, 상태 표시."),
                ("검색/필터","이름 검색, 카테고리/상태 필터.")],
   "rules":["정확도 임계값(기본 80%) 미달 클래스는 주의 뱃지.","블리-클래스는 빨간색 강조 행."],
   "apis":["GET /api/classes","POST /api/classes"]},
  {"no":4,  "id":"LFM.CLASS.DETAIL", "name":"클래스 상세",      "png":"wf_04_class_detail.png",
   "purpose":"클래스 상세 정보, 대표 이미지, 혼동 현황, 격리 이미지 수 조회.",
   "functions":[("기본 정보","이미지 수, 최신 정확도, 격리 수, 혼동 클래스 목록."),
                ("대표 이미지","최근 수집 이미지 썸네일 그리드.")],
   "rules":["혼동 클래스 클릭 시 Confusion Matrix 화면으로 이동 (P7)."],
   "apis":["GET /api/classes/{id}","GET /api/classes/{id}/images"]},
  {"no":5,  "id":"LFM.CLASS.CREATE", "name":"클래스 등록",      "png":"wf_05_class_create.png",
   "purpose":"신규 클래스 등록, 초기 이미지 업로드, 라벨 설정.",
   "functions":[("클래스 정보 입력","클래스명, 설명, 카테고리 입력."),
                ("초기 이미지 업로드","JPG/PNG/WEBP 최대 500장 직접 업로드.")],
   "rules":["클래스명 중복 불가. 최소 이미지 수(기본 30장) 미달 시 경고."],
   "apis":["POST /api/classes","POST /api/images/upload"]},
  {"no":6,  "id":"LFM.IMG.IMPORT",   "name":"이미지 수집",      "png":"wf_06_img_import.png",
   "purpose":"디렉터리/ZIP 배치 가져오기, 클래스 자동 매핑, 중복 제거.",
   "functions":[("경로 선택","디렉터리 경로 입력 또는 ZIP 업로드."),
                ("자동 매핑 미리보기","탐지된 디렉터리→클래스 매핑 목록 확인."),
                ("수집 옵션","중복 제거(SHA-256), 최소 이미지 수 경고 설정.")],
   "rules":["30장 미달 디렉터리는 경고 뱃지 표시. 수집 완료 후 품질 판정으로 자동 이동 안내."],
   "apis":["POST /api/ingestion/batch","GET /api/ingestion/preview"]},
  {"no":7,  "id":"LFM.IMG.LIST",     "name":"이미지 목록",      "png":"wf_07_img_list.png",
   "purpose":"전체 이미지 목록, 클래스·상태·배치 필터, 썸네일 보기.",
   "functions":[("이미지 테이블/그리드","클래스, 배치, 상태(정상/격리/대기) 필터링."),
                ("썸네일 보기 전환","리스트↔그리드 전환.")],
   "rules":["격리 이미지는 회색 오버레이 표시."],
   "apis":["GET /api/images","GET /api/images/{id}"]},
  {"no":8,  "id":"LFM.IMG.DETAIL",   "name":"이미지 상세",      "png":"wf_08_img_detail.png",
   "purpose":"이미지 원본, 라벨 정보, 모델 예측 결과, 격리/승인 처리.",
   "functions":[("이미지 뷰어","원본 이미지 + 라벨/예측 Top-5 표시."),
                ("처리 버튼","격리, 승인, 라벨 수정 직접 처리.")],
   "rules":["격리 처리 시 현재 스냅샷에서 즉시 제외 (P6)."],
   "apis":["GET /api/images/{id}","POST /api/images/{id}/isolate","POST /api/images/{id}/approve"]},
  {"no":9,  "id":"LFM.QUAL.LIST",    "name":"품질 판정",        "png":"wf_09_qual_list.png",
   "purpose":"Confident Learning 의심 이미지 검토, 격리/승인 처리 (P5).",
   "functions":[("의심 이미지 카드","Confident Learning 감지 이미지, 현재 라벨 vs 예측 라벨 표시."),
                ("격리/승인 버튼","단건 또는 다중 선택 일괄 처리.")],
   "rules":["P4 블리-클래스 연동: 블리 클래스 이미지 최우선 표시.","격리 처리 불가역, 재검토 시 관리자 권한 필요."],
   "apis":["GET /api/quality/pending","POST /api/quality/isolate","POST /api/quality/approve"]},
  {"no":10, "id":"LFM.ISOL.LIST",    "name":"격리 목록",        "png":"wf_10_isol_list.png",
   "purpose":"격리 이미지 목록, 클래스·이유별 필터, 재검토 요청 (P6).",
   "functions":[("격리 이미지 목록","클래스, 격리 이유, 격리일, 처리자 표시."),
                ("원복/삭제","격리 취소(원복) 또는 영구 삭제.")],
   "rules":["원복은 관리자 권한 필요. 영구 삭제는 별도 확인 모달 필요."],
   "apis":["GET /api/isolation","POST /api/isolation/{id}/restore","DELETE /api/isolation/{id}"]},
  {"no":11, "id":"LFM.ISOL.DETAIL",  "name":"격리 이미지 상세", "png":"wf_11_isol_detail.png",
   "purpose":"격리 이미지 상세, 격리 사유, 원복/삭제 처리.",
   "functions":[("격리 사유 이력","격리 사유, 처리자, 처리일 이력 표시."),
                ("처리 버튼","원복, 영구 삭제, 회귀 테스트 세트 등록.")],
   "rules":["회귀 테스트 등록 시 Golden Set과 별도 관리."],
   "apis":["GET /api/isolation/{id}","POST /api/isolation/{id}/restore"]},
  {"no":12, "id":"LFM.ISOL.BULK",    "name":"격리 일괄 처리",   "png":"wf_12_isol_bulk.png",
   "purpose":"다중 이미지 선택 후 일괄 격리/원복, 클래스 단위 처리 (P4 블리-클래스 연동).",
   "functions":[("다중 선택","체크박스 선택 후 일괄 격리/원복."),
                ("클래스 단위 처리","블리-클래스 전체 이미지 일괄 격리 버튼.")],
   "rules":["일괄 격리 처리 전 확인 모달 필수."],
   "apis":["POST /api/isolation/bulk","POST /api/isolation/bulk-restore"]},
  {"no":13, "id":"LFM.GOLDEN.LIST",  "name":"골든셋 목록",      "png":"wf_13_golden_list.png",
   "purpose":"Golden Set 목록, 버전별 조회, 평가 이력 연동 (P1 PTQ 검증용).",
   "functions":[("골든셋 목록","버전, 생성일, 클래스 수, 이미지 수, 최근 평가 결과 표시."),
                ("평가 이력 연동","골든셋별 TFLite 정확도 추이 조회.")],
   "rules":["골든셋은 학습/양자화에 노출되지 않은 고정 검증 데이터셋."],
   "apis":["GET /api/golden-sets","GET /api/golden-sets/{id}/evaluations"]},
  {"no":14, "id":"LFM.GOLDEN.CREATE","name":"골든셋 생성",      "png":"wf_14_golden_create.png",
   "purpose":"골든셋 이미지 선택·등록, 버전 태그, 클래스 커버리지 확인 (P1).",
   "functions":[("이미지 선택","클래스별 이미지를 직접 선택하여 골든셋 구성."),
                ("커버리지 확인","클래스별 이미지 수 균형 확인 후 등록.")],
   "rules":["클래스당 최소 10장 이상 권장. 등록 후 불변."],
   "apis":["POST /api/golden-sets","GET /api/images?status=approved"]},
  {"no":15, "id":"LFM.SNAP.LIST",    "name":"스냅샷 목록",      "png":"wf_15_snap_list.png",
   "purpose":"스냅샷 목록, 클래스 수·이미지 수·기반 배치 표시, 학습 진입 (P8).",
   "functions":[("스냅샷 목록","ID, 생성일, 클래스 수, 이미지 수, 품질 통과율 표시."),
                ("학습 실행 버튼","최신 스냅샷에서 학습 실행 직접 진입.")],
   "rules":["스냅샷은 불변. 격리 이미지 자동 제외.","최소 클래스 수(기본 2개) 미달 시 생성 불가."],
   "apis":["GET /api/snapshots","POST /api/snapshots"]},
  {"no":16, "id":"LFM.SNAP.CREATE",  "name":"스냅샷 생성",      "png":"wf_16_snap_create.png",
   "purpose":"품질 통과 이미지 기준 스냅샷 생성, 클래스 선택, 메모 입력.",
   "functions":[("클래스 선택","전체 또는 선택 클래스 포함 설정."),
                ("이미지 수 미리보기","격리 제외 후 최종 이미지 수 확인.")],
   "rules":["30장 미달 클래스 경고 후 사용자 확인 시 포함 가능."],
   "apis":["POST /api/snapshots","GET /api/snapshots/preview"]},
  {"no":17, "id":"LFM.SNAP.DETAIL",  "name":"스냅샷 상세",      "png":"wf_17_snap_detail.png",
   "purpose":"스냅샷 클래스별 이미지 수, 품질 통과율, 격리 제외 현황.",
   "functions":[("클래스별 집계","클래스명, 이미지 수, 격리 제외 수, 품질 통과율 표."),
                ("학습 이력","해당 스냅샷 기반 학습 목록.")],
   "rules":["스냅샷 내용 수정 불가. 재구성 시 새 스냅샷 생성."],
   "apis":["GET /api/snapshots/{id}","GET /api/snapshots/{id}/classes"]},
  {"no":18, "id":"LFM.TRAIN.LIST",   "name":"학습 목록",        "png":"wf_18_train_list.png",
   "purpose":"학습 이력, 진행 중 에포크, 정확도, 상태 모니터링 (P8).",
   "functions":[("진행 중 배너","현재 에포크/완료 예상 시간 실시간 표시."),
                ("학습 이력 표","ID, 스냅샷, 에포크, 정확도, 상태 목록.")],
   "rules":["동시 1개 학습만 허용. 완료 후 자동 TFLite 변환·평가."],
   "apis":["GET /api/training/jobs","POST /api/training/start"]},
  {"no":19, "id":"LFM.TRAIN.EXEC",   "name":"학습 실행",        "png":"wf_19_train_exec.png",
   "purpose":"스냅샷 선택, 하이퍼파라미터 설정, 학습 시작 (P5 반자동 사전학습).",
   "functions":[("스냅샷 선택","사용 가능한 스냅샷 목록에서 선택."),
                ("파라미터 설정","에포크, 배치 크기, 학습률, 데이터 증강 옵션.")],
   "rules":["진행 중 학습 시 버튼 비활성화.","P1 대응: 학습 완료 후 반드시 Golden Set 기반 평가 수행."],
   "apis":["POST /api/training/start","GET /api/snapshots?status=ready"]},
  {"no":20, "id":"LFM.TRAIN.DETAIL", "name":"학습 상세",        "png":"wf_20_train_detail.png",
   "purpose":"학습 설정, epoch별 loss·accuracy 그래프, 로그 조회 (P1).",
   "functions":[("실시간 그래프","epoch별 loss/accuracy 추이 차트."),
                ("실행 로그","타임스탬프 포함 로그 스트리밍.")],
   "rules":["학습 중 로그는 10초 주기 폴링 또는 SSE."],
   "apis":["GET /api/training/{id}/status","GET /api/training/{id}/logs"]},
  {"no":21, "id":"LFM.EVAL.RESULT",  "name":"평가 결과",        "png":"wf_21_eval_result.png",
   "purpose":"클래스별 P/R/F1, 전체 정확도, TFLite 하락폭 표시 (P1 P2 P3).",
   "functions":[("블리-클래스 경고","자동 감지된 블리-클래스를 최상단 배너로 표시."),
                ("클래스별 표","Precision/Recall/F1/TFLite 정확도 및 판정.")],
   "rules":["TFLite 하락폭(기본 3%p) 초과 시 릴리스 불가.","블리 판정: 2개 이상 클래스 임계값 이상 하락."],
   "apis":["GET /api/evaluation/{id}/summary","GET /api/evaluation/{id}/classwise","GET /api/evaluation/{id}/bleed-classes"]},
  {"no":22, "id":"LFM.EVAL.MATRIX",  "name":"혼동 행렬",        "png":"wf_22_eval_matrix.png",
   "purpose":"클래스 간 Confusion Matrix 히트맵, 오탐 셀 이미지 조회 연동 (P7).",
   "functions":[("히트맵","클래스×클래스 행렬, 대각선=정답, 오탐 셀 색상 강조."),
                ("셀 클릭","오탐 이미지 목록 사이드 패널 표시.")],
   "rules":["히트맵 셀 클릭 시 해당 (실제 클래스, 예측 클래스) 이미지 필터링."],
   "apis":["GET /api/evaluation/{id}/confusion-matrix","GET /api/images?actual={a}&predicted={b}"]},
  {"no":23, "id":"LFM.EVAL.BLEED",   "name":"블리-클래스 분석", "png":"wf_23_eval_bleed.png",
   "purpose":"블리-클래스 자동 탐지, 영향 받는 클래스·이미지 목록, 격리 처리 (P4 핵심).",
   "functions":[("블리 스코어","클래스별 블리 스코어(타 클래스 정확도 하락 합계) 표시."),
                ("영향 관계 그래프","블리 클래스 → 영향 받는 클래스 화살표 시각화."),
                ("일괄 격리 처리","블리 클래스 이미지 전체 격리 버튼.")],
   "rules":["블리 판정 임계값은 Dynamic Config에서 조정 가능 (P2)."],
   "apis":["GET /api/evaluation/{id}/bleed-classes","POST /api/isolation/bulk"]},
  {"no":24, "id":"LFM.FEED.LIST",    "name":"피드백 목록",      "png":"wf_24_feed_list.png",
   "purpose":"현장 오예측 피드백 목록, 클래스·날짜 필터.",
   "functions":[("피드백 목록","피드백 ID, 클래스, 예측 결과, 접수일, 상태 표시."),
                ("검토 진입","피드백 클릭 시 검증 화면으로 이동.")],
   "rules":["미검토 피드백 우선 정렬."],
   "apis":["GET /api/feedback","GET /api/feedback/{id}"]},
  {"no":25, "id":"LFM.FEED.VERIFY",  "name":"피드백 검증",      "png":"wf_25_feed_verify.png",
   "purpose":"피드백 이미지 직접 검토, 라벨 수정 또는 격리 처리 (P6).",
   "functions":[("이미지 검토","원본 이미지 + 현장 피드백 라벨 + 모델 예측 비교."),
                ("처리 버튼","라벨 수정, 격리, 정상 확인.")],
   "rules":["라벨 수정 시 품질 판정 큐 재진입."],
   "apis":["GET /api/feedback/{id}","POST /api/feedback/{id}/resolve"]},
  {"no":26, "id":"LFM.FEED.IMPACT",  "name":"피드백 영향 분석", "png":"wf_26_feed_impact.png",
   "purpose":"피드백 반영 전/후 정확도 변화, 클래스별 영향도 분석 (P3 P4).",
   "functions":[("전/후 비교 표","피드백 반영 전후 클래스별 정확도 변화량 표시."),
                ("영향 차트","개선 클래스/악화 클래스 시각화.")],
   "rules":["영향 분석은 평가 결과 비교 기반. 실 학습 재수행 없이 추정치 표시."],
   "apis":["GET /api/feedback/impact-analysis","GET /api/evaluation/compare"]},
  {"no":27, "id":"LFM.REL.LIST",     "name":"릴리스 목록",      "png":"wf_27_rel_list.png",
   "purpose":"릴리스 이력, 버전·정확도·TFLite 하락폭·상태 표시.",
   "functions":[("릴리스 이력 표","버전, 기반 학습, 클래스 수, 평균 정확도, 상태 표시."),
                ("Gate 검토 진입","대기 중인 릴리스 Gate 검토 버튼.")],
   "rules":["배포중인 릴리스는 1개. 신규 승인 시 이전 버전 '교체됨'으로 변경."],
   "apis":["GET /api/release/history","GET /api/release/candidates"]},
  {"no":28, "id":"LFM.REL.BUILD",    "name":"릴리스 빌드",      "png":"wf_28_rel_build.png",
   "purpose":"Gate 체크리스트(C1~C5) 확인, 최종 승인/반려 (P2 Gate).",
   "functions":[("Gate 체크리스트","C1~C5 조건별 통과/미달 아이콘+수치 표시."),
                ("최종 승인/반려","전 조건 통과 시 승인 버튼 활성화. 반려 시 사유 입력 필수."),
                ("패키지 구성","TFLite 파일명, 포함 클래스 수, 평균 정확도 표시.")],
   "rules":["C3(블리 격리) 미완료 시 승인 버튼 비활성화.","승인 시 TFLite 릴리스 저장소 배포."],
   "apis":["GET /api/release/{id}/gate-check","POST /api/release/approve","POST /api/release/reject"]},
  {"no":29, "id":"LFM.REL.DETAIL",   "name":"릴리스 상세",      "png":"wf_29_rel_detail.png",
   "purpose":"릴리스 버전 상세, 포함 클래스, 평가 결과 링크, 배포 이력.",
   "functions":[("KPI 타일","클래스 수, 평균 정확도, TFLite 하락, 배포 기간."),
                ("클래스별 정확도 표","클래스 Precision/Recall/F1/TFLite/판정."),
                ("연관 평가 결과","평가 ID 링크로 상세 조회 진입.")],
   "rules":["릴리스 후 클래스 목록 수정 불가."],
   "apis":["GET /api/release/{id}","GET /api/release/{id}/classes"]},
  {"no":30, "id":"LFM.OPS.LIST",     "name":"운영 작업 목록",   "png":"wf_30_ops_list.png",
   "purpose":"파이프라인 운영 작업(배치·학습·변환) 목록, 상태 모니터링 (P8).",
   "functions":[("작업 목록","작업 ID, 유형, 대상, 시작일시, 소요, 상태 표시."),
                ("진행 중 배너","현재 실행 중 작업 실시간 표시.")],
   "rules":["자동 작업은 완료/오류 시 알림 발송."],
   "apis":["GET /api/ops/jobs","GET /api/ops/jobs/{id}"]},
  {"no":31, "id":"LFM.OPS.CREATE",   "name":"운영 작업 생성",   "png":"wf_31_ops_create.png",
   "purpose":"운영 작업 수동 등록, 작업 유형·파라미터 설정.",
   "functions":[("작업 유형 선택","수집/스냅샷/학습/TFLite변환/평가/릴리스빌드 중 선택."),
                ("파라미터 설정","유형별 필수 파라미터 입력 (기반 스냅샷, 에포크 등).")],
   "rules":["학습 작업은 동시 1개만 허용."],
   "apis":["POST /api/ops/jobs"]},
  {"no":32, "id":"LFM.OPS.DETAIL",   "name":"운영 작업 상세",   "png":"wf_32_ops_detail.png",
   "purpose":"작업 로그, 실행 결과, 오류 원인 분석.",
   "functions":[("단계별 진행 표시","수집→전처리→실행→검증→완료 단계 아이콘."),
                ("실행 로그","타임스탬프 포함 실시간 로그."),
                ("성능 차트","epoch별 accuracy 추이 (학습 작업).")],
   "rules":["진행 중 작업만 취소 가능."],
   "apis":["GET /api/ops/jobs/{id}","DELETE /api/ops/jobs/{id}"]},
  {"no":33, "id":"LFM.CYCLE.LIST",   "name":"학습 사이클 목록", "png":"wf_33_cycle_list.png",
   "purpose":"End-to-End 파이프라인 사이클 목록, 단계별 진행 현황 (P8).",
   "functions":[("사이클 목록","사이클 ID, 시작일, 릴리스 버전, 소요 시간, 상태 표시."),
                ("단계별 현황","수집→릴리스 7단계 진행 아이콘.")],
   "rules":["사이클은 수집 작업 완료 시 자동 생성."],
   "apis":["GET /api/cycles","GET /api/cycles/{id}"]},
  {"no":34, "id":"LFM.CYCLE.DETAIL", "name":"학습 사이클 상세", "png":"wf_34_cycle_detail.png",
   "purpose":"사이클 각 단계(수집→릴리스) 상세 현황, 소요 시간, 결과 (P8).",
   "functions":[("단계별 카드","각 단계의 작업 ID, 소요 시간, 결과 연결 링크."),
                ("전체 타임라인","수집~릴리스 전체 소요 시간 Gantt 형태 표시.")],
   "rules":["각 단계 클릭 시 해당 작업 상세 화면으로 이동."],
   "apis":["GET /api/cycles/{id}","GET /api/cycles/{id}/steps"]},
  {"no":35, "id":"LFM.CFG.OPS",      "name":"운영 설정",        "png":"wf_35_cfg_ops.png",
   "purpose":"런타임 Dynamic Config — 정확도 임계값·최소 클래스 수·최소 이미지 수 설정 (P2 핵심).",
   "functions":[("설정 항목 편집","클래스별 정확도 임계값(기본 80%), 최소 클래스 수(기본 2), 최소 이미지 수(기본 30) 편집."),
                ("즉시 반영","저장 시 서버 재배포 없이 차기 파이프라인 실행에 반영.")],
   "rules":["설정 변경은 모두 이력 기록 (변경자, 변경일, 이전값, 신규값).","범위 초과 값 입력 시 유효성 검사 오류."],
   "apis":["GET /api/config","PUT /api/config","GET /api/config/schema"]},
  {"no":36, "id":"LFM.CFG.HISTORY",  "name":"설정 변경 이력",   "png":"wf_36_cfg_history.png",
   "purpose":"설정값 변경 이력, 변경자·변경일·이전값·현재값 조회 (P2).",
   "functions":[("변경 이력 표","설정 키, 이전값, 신규값, 변경자, 변경일시 표시."),
                ("원복 버튼","특정 시점의 설정으로 원복.")],
   "rules":["원복은 관리자 권한 필요. 원복도 이력으로 기록."],
   "apis":["GET /api/config/history","POST /api/config/restore/{version}"]},
  {"no":37, "id":"LFM.ROLE.LIST",    "name":"역할 권한 관리",   "png":"wf_37_role_list.png",
   "purpose":"사용자 역할(어드민/QA/뷰어) 목록, 권한 설정, 사용자 추가 (P2).",
   "functions":[("사용자 목록","ID, 이름, 역할, 최근 로그인, 상태 표시."),
                ("역할 변경","드롭다운으로 역할 변경, 즉시 반영."),
                ("사용자 추가/비활성화","신규 사용자 등록, 계정 비활성화.")],
   "rules":["어드민 계정은 최소 1개 유지. 자기 자신의 역할 변경 불가."],
   "apis":["GET /api/users","POST /api/users","PUT /api/users/{id}/role"]},
]

# 목차 테이블
toc_data = [["#","화면 ID","화면명","주요 기능 요약"]]
for sc in SCREENS:
    toc_data.append([str(sc["no"]), sc["id"], sc["name"], sc["purpose"][:50]+"…" if len(sc["purpose"])>50 else sc["purpose"]])
toc_style = TableStyle([
    ("BACKGROUND",(0,0),(-1,0),C_DARK),("TEXTCOLOR",(0,0),(-1,0),white),
    ("FONTNAME",(0,0),(-1,0),"MalgunBd"),("FONTSIZE",(0,0),(-1,0),8),
    ("FONTNAME",(0,1),(-1,-1),"Malgun"),("FONTSIZE",(0,1),(-1,-1),8),
    ("ROWBACKGROUNDS",(0,1),(-1,-1),[white,HexColor("#F8FAFC")]),
    ("GRID",(0,0),(-1,-1),0.4,C_LINE),("ALIGN",(0,0),(0,-1),"CENTER"),
    ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),4),
    ("BOTTOMPADDING",(0,0),(-1,-1),4),("LEFTPADDING",(0,0),(-1,-1),4),
])
toc = Table(toc_data, colWidths=[10*mm,42*mm,36*mm,None], repeatRows=1)
toc.setStyle(toc_style); story.append(toc)

# ── 화면별 페이지
for sc in SCREENS:
    story.append(PageBreak())
    # 헤더
    hd = Table([[Paragraph(f"{sc['no']}. {sc['name']}", S("H", fontName="MalgunBd", fontSize=13, textColor=white, leading=18)),
                 Paragraph(sc["id"], S("ID", fontName="Courier", fontSize=9, textColor=HexColor("#93C5FD"), leading=13))]],
               colWidths=[None, 52*mm])
    hd.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),C_DARK),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                             ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
                             ("LEFTPADDING",(0,0),(0,-1),8),("RIGHTPADDING",(-1,0),(-1,-1),8),
                             ("ALIGN",(1,0),(1,-1),"RIGHT")]))
    story.append(hd); story.append(Spacer(1,2*mm))
    # 목적
    story.append(Paragraph("■ 화면 목적", sBold)); story.append(Paragraph(sc["purpose"], sBody))
    story.append(Spacer(1,2*mm))
    # 와이어프레임
    img_path = DIAG / sc["png"]
    img_w = PW - ML - MR; img_h = img_w * (1600/2400)
    story.append(RLImage(str(img_path), width=img_w, height=img_h))
    story.append(Spacer(1,3*mm))
    # 주요 기능 표
    story.append(Paragraph("■ 주요 기능", sBold)); story.append(Spacer(1,1*mm))
    fr = [["기능명","설명"]] + [[Paragraph(fn,sBold), Paragraph(fd,sBody)] for fn,fd in sc["functions"]]
    ft = Table(fr, colWidths=[36*mm, None])
    ft.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),HexColor("#1E293B")),("TEXTCOLOR",(0,0),(-1,0),white),
                             ("FONTNAME",(0,0),(-1,0),"MalgunBd"),("FONTSIZE",(0,0),(-1,0),8),
                             ("FONTNAME",(0,1),(-1,-1),"Malgun"),("FONTSIZE",(0,1),(-1,-1),8),
                             ("ROWBACKGROUNDS",(0,1),(-1,-1),[white,HexColor("#F8FAFC")]),
                             ("GRID",(0,0),(-1,-1),0.4,C_LINE),("VALIGN",(0,0),(-1,-1),"TOP"),
                             ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
                             ("LEFTPADDING",(0,0),(-1,-1),4)]))
    story.append(ft); story.append(Spacer(1,3*mm))
    # 업무규칙 + API
    rules_c = [Paragraph("■ 업무 규칙", sBold), Spacer(1,1*mm)] + [Paragraph(f"• {r}", sBody) for r in sc["rules"]]
    api_c   = [Paragraph("■ 연관 API", sBold), Spacer(1,1*mm)]  + [Paragraph(a, sCode) for a in sc["apis"]]
    half = (PW-ML-MR-6*mm)/2
    bot = Table([[KeepInFrame(maxWidth=half,maxHeight=55*mm,content=rules_c,mode="shrink"),
                  KeepInFrame(maxWidth=half,maxHeight=55*mm,content=api_c,  mode="shrink")]],
                colWidths=[half,half])
    bot.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(1,0),(1,-1),6*mm),
                              ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0)]))
    story.append(bot)

doc.multiBuild(story)
print(f"저장: {OUT}  ({OUT.stat().st_size//1024} KB)  — {len(SCREENS)+2}페이지 (표지+목차+화면×{len(SCREENS)})")
