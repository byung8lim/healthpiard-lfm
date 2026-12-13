#!/usr/bin/env python3
"""37개 화면 통합 설계서 PDF"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor, white, black
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, PageBreak, NextPageTemplate,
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

C_DARK  = HexColor("#0F172A")
C_BLUE  = HexColor("#1D4ED8")
C_GRAY  = HexColor("#6B7280")
C_LGRAY = HexColor("#F1F3F6")
C_LINE  = HexColor("#E2E8F0")
C_RED   = HexColor("#B91C1C")
C_GREEN = HexColor("#15803D")

def S(name, **kw):
    base = dict(fontName="Malgun", fontSize=9, leading=14, textColor=black)
    base.update(kw)
    return ParagraphStyle(name, **base)

sTitle  = S("T",  fontName="MalgunBd", fontSize=18, textColor=C_DARK,  leading=24)
sSub    = S("Su", fontName="MalgunBd", fontSize=10, textColor=C_BLUE,  leading=15)
sBody   = S("B",  fontSize=9,  leading=14, textColor=HexColor("#374151"))
sSmall  = S("Sm", fontSize=8,  leading=12, textColor=C_GRAY)
sBold   = S("Bd", fontName="MalgunBd", fontSize=9, leading=14)
sH3     = S("H3", fontName="MalgunBd", fontSize=10, leading=15, textColor=C_DARK)

def add_page_num(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 8)
    canvas.setFillColor(C_GRAY)
    canvas.drawRightString(PW - MR, 8*mm, f"{doc.page}")
    canvas.drawString(ML, 8*mm, "Healthpiard LFM v4 — 어드민 화면설계서")
    canvas.setStrokeColor(C_LINE)
    canvas.line(ML, 10*mm, PW - MR, 10*mm)
    canvas.restoreState()

def cover_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(C_DARK)
    canvas.rect(0, 0, PW, PH, fill=1, stroke=0)
    canvas.setFillColor(C_BLUE)
    canvas.rect(0, PH*0.42, PW, 4, fill=1, stroke=0)
    canvas.setFont("MalgunBd", 30)
    canvas.setFillColor(white)
    canvas.drawCentredString(PW/2, PH*0.60, "어드민 화면설계서")
    canvas.setFont("Malgun", 15)
    canvas.setFillColor(HexColor("#94A3B8"))
    canvas.drawCentredString(PW/2, PH*0.52, "Healthpiard LFM v4  |  Admin UI Wireframe & Specification")
    canvas.drawCentredString(PW/2, PH*0.44, "v1.0  ·  2026-12-13  ·  총 37개 화면")
    canvas.setFont("Malgun", 10)
    canvas.setFillColor(HexColor("#64748B"))
    canvas.drawCentredString(PW/2, PH*0.30, "본 문서는 LFM v4 어드민 시스템의 37개 화면에 대한")
    canvas.drawCentredString(PW/2, PH*0.25, "와이어프레임 시안 및 기능 명세를 포함합니다.")
    canvas.restoreState()

doc = BaseDocTemplate(str(OUT), pagesize=A4,
                      leftMargin=ML, rightMargin=MR,
                      topMargin=MT, bottomMargin=MB)
frame = Frame(ML, MB+6*mm, PW-ML-MR, PH-MT-MB-6*mm, id="main")
doc.addPageTemplates([
    PageTemplate(id="cover", frames=[Frame(0,0,PW,PH)], onPage=cover_page),
    PageTemplate(id="main",  frames=[frame], onPage=add_page_num),
])

story = []
story.append(NextPageTemplate("cover"))
story.append(PageBreak())

# 목차
story.append(NextPageTemplate("main"))
story.append(PageBreak())
story.append(Paragraph("화면 목차 (37개 화면)", sTitle))
story.append(Spacer(1, 4*mm))

TOC_DATA = [
    ["#","화면 ID","한글명","카테고리","P-ID"],
    ["1","LFM.AUTH.LOGIN","로그인","인증","P2"],
    ["2","LFM.DASH.01","대시보드","대시보드","P7"],
    ["3","LFM.CLASS.LIST","클래스 목록","클래스",""],
    ["4","LFM.CLASS.DETAIL","클래스 상세","클래스","P3"],
    ["5","LFM.CLASS.CREATE","클래스 등록","클래스",""],
    ["6","LFM.IMG.IMPORT","이미지 수집","이미지","P5"],
    ["7","LFM.IMG.LIST","이미지 목록","이미지",""],
    ["8","LFM.IMG.DETAIL","이미지 상세","이미지","P6"],
    ["9","LFM.QUAL.LIST","품질 판정","품질","P5"],
    ["10","LFM.ISOL.LIST","격리 목록","격리","P6"],
    ["11","LFM.ISOL.DETAIL","격리 이미지 상세","격리","P6"],
    ["12","LFM.ISOL.BULK","격리 일괄 처리","격리","P4"],
    ["13","LFM.GOLDEN.LIST","골든셋 목록","골든셋","P1"],
    ["14","LFM.GOLDEN.CREATE","골든셋 생성","골든셋","P1"],
    ["15","LFM.SNAP.LIST","스냅샷 목록","스냅샷","P8"],
    ["16","LFM.SNAP.CREATE","스냅샷 생성","스냅샷","P8"],
    ["17","LFM.SNAP.DETAIL","스냅샷 상세","스냅샷",""],
    ["18","LFM.TRAIN.LIST","학습 목록","학습","P8"],
    ["19","LFM.TRAIN.EXEC","학습 실행","학습","P5"],
    ["20","LFM.TRAIN.DETAIL","학습 상세","학습","P1"],
    ["21","LFM.EVAL.RESULT","평가 결과","평가","P1,P2,P3"],
    ["22","LFM.EVAL.MATRIX","혼동 행렬","평가","P7"],
    ["23","LFM.EVAL.BLEED","블리-클래스 분석","평가","P4"],
    ["24","LFM.FEED.LIST","피드백 목록","피드백","P6"],
    ["25","LFM.FEED.VERIFY","피드백 검증","피드백","P6"],
    ["26","LFM.FEED.IMPACT","피드백 영향 분석","피드백","P3,P4"],
    ["27","LFM.REL.LIST","릴리스 목록","릴리스","P8"],
    ["28","LFM.REL.BUILD","릴리스 빌드","릴리스","P2"],
    ["29","LFM.REL.DETAIL","릴리스 상세","릴리스",""],
    ["30","LFM.OPS.LIST","운영 작업 목록","운영","P8"],
    ["31","LFM.OPS.CREATE","운영 작업 생성","운영",""],
    ["32","LFM.OPS.DETAIL","운영 작업 상세","운영",""],
    ["33","LFM.CYCLE.LIST","학습 사이클 목록","사이클","P8"],
    ["34","LFM.CYCLE.DETAIL","학습 사이클 상세","사이클","P8"],
    ["35","LFM.CFG.OPS","운영 설정","설정","P2"],
    ["36","LFM.CFG.HISTORY","설정 변경 이력","설정","P2"],
    ["37","LFM.ROLE.LIST","역할 권한 관리","관리","P2"],
]
toc_style = TableStyle([
    ("BACKGROUND",    (0,0), (-1,0), C_DARK),
    ("TEXTCOLOR",     (0,0), (-1,0), white),
    ("FONTNAME",      (0,0), (-1,0), "MalgunBd"),
    ("FONTSIZE",      (0,0), (-1,0), 9),
    ("FONTNAME",      (0,1), (-1,-1), "Malgun"),
    ("FONTSIZE",      (0,1), (-1,-1), 8),
    ("ROWBACKGROUNDS",(0,1),(-1,-1),[white, HexColor("#F8FAFC")]),
    ("GRID",          (0,0), (-1,-1), 0.4, C_LINE),
    ("ALIGN",         (0,0), (0,-1), "CENTER"),
    ("ALIGN",         (4,0), (4,-1), "CENTER"),
    ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING",    (0,0), (-1,-1), 4),
    ("BOTTOMPADDING", (0,0), (-1,-1), 4),
])
toc = Table(TOC_DATA, colWidths=[10*mm, 42*mm, 42*mm, 28*mm, 20*mm], repeatRows=1)
toc.setStyle(toc_style)
story.append(toc)

# 화면 명세 (png 파일명, 화면ID, 한글명, 주요기능, 업무규칙, API)
SCREENS = [
  ("wf_01_auth_login.png","LFM.AUTH.LOGIN","01 로그인",
   "ID/PW 입력 후 로그인. 역할(어드민/QA/뷰어)에 따라 초기 이동 화면이 달라짐.",
   ["올바르지 않은 계정은 로그인 거부","5회 실패 시 계정 잠금","세션 만료 시 자동 로그아웃"],
   "POST /api/auth/login"),
  ("wf_dashboard.png","LFM.DASH.01","02 대시보드",
   "파이프라인 전 단계 현황, Action Queue, KPI 타일, 최근 작업 이력을 한 화면에 표시.",
   ["처리 필요 항목(블리-클래스/품질판정/릴리스승인)을 Action Card로 최상단 노출","파이프라인 각 단계 클릭 시 해당 화면으로 이동"],
   "GET /api/dashboard/summary"),
  ("wf_03_class_list.png","LFM.CLASS.LIST","03 클래스 목록",
   "등록된 모든 클래스의 이미지 수, 정확도, TFLite 정확도, 블리-클래스 여부를 테이블로 표시.",
   ["정확도 임계값(기본 80%) 미만 클래스는 주의 뱃지 표시","블리-클래스 의심 클래스는 경고 색상으로 강조"],
   "GET /api/classes"),
  ("wf_04_class_detail.png","LFM.CLASS.DETAIL","04 클래스 상세",
   "선택 클래스의 상세 정보: 대표 이미지, 혼동 현황, 블리-클래스 경고, 학습 이력.",
   ["블리-클래스 판정 시 영향 받는 클래스 목록 및 하락폭 표시","격리 처리 버튼으로 직접 처리 가능"],
   "GET /api/classes/{id}"),
  ("wf_05_class_create.png","LFM.CLASS.CREATE","05 클래스 등록",
   "신규 클래스명, 영문 ID, 설명, 최소 이미지 수를 입력하고 초기 이미지를 선택적으로 업로드.",
   ["클래스명 중복 불가","최소 이미지 수는 Dynamic Config 기본값(30) 이하로 낮출 수 없음"],
   "POST /api/classes"),
  ("wf_ingestion.png","LFM.IMG.IMPORT","06 이미지 수집",
   "디렉터리 또는 ZIP 파일을 배치로 가져오기. 클래스 자동 매핑 및 중복 이미지 제거.",
   ["디렉터리 구조 기반 클래스 자동 매핑","동일 해시 이미지 중복 제거","배치 완료 후 품질 판정 단계로 자동 이동 알림"],
   "POST /api/images/import"),
  ("wf_07_img_list.png","LFM.IMG.LIST","07 이미지 목록",
   "전체 이미지 목록을 썸네일 그리드로 표시. 클래스/상태/배치 필터 지원.",
   ["격리 이미지는 빨간 뱃지로 표시","정상 이미지는 초록 뱃지","배치 단위 일괄 선택 지원"],
   "GET /api/images"),
  ("wf_08_img_detail.png","LFM.IMG.DETAIL","08 이미지 상세",
   "이미지 원본 표시. 라벨 정보, 모델 예측 Top-3 결과, 격리/승인/클래스수정 액션.",
   ["모델 예측 결과는 가장 최근 평가 기준","격리 처리 시 격리 사유 입력 필수"],
   "GET /api/images/{id}  PATCH /api/images/{id}"),
  ("wf_quality.png","LFM.QUAL.LIST","09 품질 판정",
   "Confident Learning이 탐지한 의심 이미지를 목록으로 표시. 각 이미지를 격리/승인 처리.",
   ["의심도(Confidence Score) 높은 순으로 정렬","처리 완료 항목은 목록에서 제거","1건씩 또는 선택 후 일괄 처리 지원"],
   "GET /api/quality/suspicious  PATCH /api/images/{id}/action"),
  ("wf_10_isol_list.png","LFM.ISOL.LIST","10 격리 목록",
   "격리된 이미지 전체 목록. 클래스/격리사유/날짜 필터. 미검토·승인대기 건수 KPI 표시.",
   ["격리 사유별 필터 지원 (블리-클래스/라벨오류/저품질)","미검토 항목 우선 정렬 옵션"],
   "GET /api/isolation"),
  ("wf_11_isol_detail.png","LFM.ISOL.DETAIL","11 격리 이미지 상세",
   "격리 이미지 상세, 격리 사유 카드, 처리 이력 타임라인, 원복/삭제/클래스수정 액션.",
   ["원복 처리 시 원래 클래스로 복원","삭제 시 복구 불가 — 확인 다이얼로그 표시"],
   "GET /api/isolation/{id}  PATCH /api/isolation/{id}/action"),
  ("wf_12_isol_bulk.png","LFM.ISOL.BULK","12 격리 일괄 처리",
   "다중 이미지 선택 후 일괄 원복 또는 삭제. 처리 후 예상 정확도 변화 미리보기.",
   ["최대 100건 동시 선택","처리 전 영향 받는 클래스 정확도 변화 미리보기 제공"],
   "POST /api/isolation/bulk"),
  ("wf_13_golden_list.png","LFM.GOLDEN.LIST","13 골든셋 목록",
   "Golden Set 버전 목록. 버전별 이미지 수, 클래스 수, 마지막 평가 정확도 표시.",
   ["현행 버전은 항상 최상단 고정","버전별 정확도 추이 텍스트 차트 제공"],
   "GET /api/golden-sets"),
  ("wf_14_golden_create.png","LFM.GOLDEN.CREATE","14 골든셋 생성",
   "새 버전 태그, 설명, 클래스별 이미지 수를 설정하여 골든셋 생성.",
   ["학습·양자화에 노출된 이미지는 골든셋에서 자동 제외","클래스별 최소 7장 미만 시 경고"],
   "POST /api/golden-sets"),
  ("wf_snapshot.png","LFM.SNAP.LIST","15 스냅샷 목록",
   "생성된 스냅샷 목록. 클래스 수, 이미지 수, 기반 배치, 학습 사용 여부 표시.",
   ["학습에 사용된 스냅샷은 삭제 불가","최신 스냅샷 상태(대기/학습중/완료) 뱃지 표시"],
   "GET /api/snapshots"),
  ("wf_16_snap_create.png","LFM.SNAP.CREATE","16 스냅샷 생성",
   "품질 통과 이미지를 기준으로 스냅샷 생성. 포함 클래스 선택, 블리-클래스 자동 제외 옵션.",
   ["블리-클래스 판정 클래스는 기본 제외 (수동 포함 가능)","격리 이미지는 자동 제외"],
   "POST /api/snapshots"),
  ("wf_17_snap_detail.png","LFM.SNAP.DETAIL","17 스냅샷 상세",
   "스냅샷 클래스별 포함 이미지 수, 격리 제외 수, 품질 통과율 조회.",
   ["포함/제외 클래스 목록 명시","격리 제외 클래스는 경고 색상으로 표시"],
   "GET /api/snapshots/{id}"),
  ("wf_training.png","LFM.TRAIN.LIST","18 학습 목록",
   "학습 이력 목록. 진행 중 epoch 모니터링, 정확도, 상태(진행중/완료/실패) 표시.",
   ["진행중 학습은 실시간 epoch 업데이트","완료 학습은 평가 결과 화면으로 바로 이동 링크"],
   "GET /api/training"),
  ("wf_19_train_exec.png","LFM.TRAIN.EXEC","19 학습 실행",
   "스냅샷 선택, 하이퍼파라미터(에포크/배치/학습률/조기종료) 설정 후 학습 시작.",
   ["학습 중인 작업이 있으면 중복 실행 경고","완료 후 자동 평가 → TFLite 변환 → Gate 체크 실행"],
   "POST /api/training"),
  ("wf_20_train_detail.png","LFM.TRAIN.DETAIL","20 학습 상세",
   "학습 설정, epoch별 Accuracy/Loss 그래프, 실시간 로그 조회.",
   ["그래프는 실시간 갱신 (30초 주기)","조기 종료 발동 시 로그에 사유 표시"],
   "GET /api/training/{id}"),
  ("wf_evaluation.png","LFM.EVAL.RESULT","21 평가 결과",
   "클래스별 Precision/Recall/F1-Score, 전체 정확도, TFLite 변환 후 하락폭 표시.",
   ["임계값(기본 80%) 미만 클래스는 경고 강조","TFLite 하락폭(기본 3%p) 초과 시 경고","Confusion Matrix 화면으로 이동 링크"],
   "GET /api/evaluation/{id}"),
  ("wf_22_eval_matrix.png","LFM.EVAL.MATRIX","22 혼동 행렬",
   "클래스 간 Confusion Matrix 히트맵. 오탐 비율 높은 셀 강조, 셀 클릭 시 이미지 목록 조회.",
   ["대각선(정답)은 파란색, 오탐 높은 셀은 빨간색","셀 클릭 → 해당 오탐 이미지 목록 모달"],
   "GET /api/evaluation/{id}/matrix"),
  ("wf_23_eval_bleed.png","LFM.EVAL.BLEED","23 블리-클래스 분석",
   "Bleed-Score 임계값 초과 클래스 자동 탐지, 영향 클래스 목록, 직접 격리 처리 가능.",
   ["Bleed-Score = 타 클래스 정확도 하락폭 가중 평균","임계값(기본 0.6) 초과 시 자동 경고","릴리스 Gate 연동: 처리 전 Gate 미통과"],
   "GET /api/evaluation/{id}/bleed-classes  POST /api/isolation"),
  ("wf_24_feed_list.png","LFM.FEED.LIST","24 피드백 목록",
   "현장 오예측 피드백 목록. 미검토 우선 정렬, 클래스/날짜 필터.",
   ["미배정 피드백은 자동 큐에 쌓임","처리 완료 피드백은 반영 완료 상태로 변경"],
   "GET /api/feedback"),
  ("wf_25_feed_verify.png","LFM.FEED.VERIFY","25 피드백 검증",
   "피드백 이미지 직접 검토. 모델 예측/현장 보고 비교 후 라벨 수정·격리·정상 처리.",
   ["하나씩 순서대로 처리하는 UX","처리 후 자동으로 다음 미검토 피드백으로 이동"],
   "PATCH /api/feedback/{id}/action"),
  ("wf_26_feed_impact.png","LFM.FEED.IMPACT","26 피드백 영향 분석",
   "피드백 반영 전/후 클래스별 정확도 변화 시뮬레이션. 반영 실행 버튼.",
   ["반영 전 예상 정확도 변화 미리보기 제공","전체 평균 정확도 변화도 표시"],
   "GET /api/feedback/impact  POST /api/feedback/apply"),
  ("wf_release.png","LFM.REL.LIST","27 릴리스 목록",
   "릴리스 이력. 버전, 정확도, TFLite 하락폭, 상태(현행/아카이브/롤백가능) 표시.",
   ["현행 릴리스는 항상 최상단","롤백 가능한 버전은 롤백 버튼 노출"],
   "GET /api/releases"),
  ("wf_28_rel_build.png","LFM.REL.BUILD","28 릴리스 빌드",
   "Gate 체크리스트(C1~C5) 확인 화면. 모두 통과 시 최종 승인 버튼 활성화.",
   ["C4(블리-클래스 처리) 미통과 시 처리 화면 바로가기 버튼 노출","승인 후 현행 릴리스로 등록"],
   "GET /api/releases/gate-check  POST /api/releases/approve"),
  ("wf_29_rel_detail.png","LFM.REL.DETAIL","29 릴리스 상세",
   "릴리스 버전 상세: 포함 클래스, 클래스별 정확도, 평가 결과 링크, 배포 이력.",
   ["제외 클래스(블리-클래스 등)는 별도 표시","배포 이력 타임스탬프 기록"],
   "GET /api/releases/{id}"),
  ("wf_30_ops_list.png","LFM.OPS.LIST","30 운영 작업 목록",
   "파이프라인 운영 작업 전체 이력. 유형/상태 필터, 실패 작업 오류 원인 조회 링크.",
   ["실패 작업은 빨간 뱃지로 강조","진행중 작업 클릭 시 실시간 로그 조회"],
   "GET /api/ops"),
  ("wf_31_ops_create.png","LFM.OPS.CREATE","31 운영 작업 생성",
   "작업 유형(배치로딩/학습/TFLite변환 등) 선택 후 파라미터 설정하여 수동 등록.",
   ["같은 유형 진행중 작업이 있으면 경고","파라미터 기본값은 최근 완료 작업 기준"],
   "POST /api/ops"),
  ("wf_32_ops_detail.png","LFM.OPS.DETAIL","32 운영 작업 상세",
   "작업 설정, 실행 로그, 오류 원인 분석, 재실행/경로수정 액션.",
   ["오류 로그는 붉은 색상으로 강조","재실행 시 동일 파라미터로 새 작업 생성"],
   "GET /api/ops/{id}  POST /api/ops/{id}/retry"),
  ("wf_33_cycle_list.png","LFM.CYCLE.LIST","33 학습 사이클 목록",
   "End-to-End 파이프라인 사이클 전체 이력. 단계별 진행 현황, 최종 정확도 표시.",
   ["진행중 사이클은 최상단","성공/실패/진행중 필터 지원"],
   "GET /api/cycles"),
  ("wf_34_cycle_detail.png","LFM.CYCLE.DETAIL","34 학습 사이클 상세",
   "사이클 각 단계(수집→품질→스냅샷→학습→평가→릴리스) 상세 현황, 소요 시간, 결과.",
   ["단계별 완료/진행중/대기 상태 시각화","각 단계 클릭 시 해당 작업 상세 화면으로 이동"],
   "GET /api/cycles/{id}"),
  ("wf_35_cfg_ops.png","LFM.CFG.OPS","35 운영 설정",
   "런타임 Dynamic Config 설정. 정확도 임계값, 최소 클래스 수, 최소 이미지 수 등 즉시 변경.",
   ["서버 재배포 없이 차기 파이프라인 실행 시 반영 (P2)","변경 이력 자동 기록","범위 외 값 입력 시 경고"],
   "GET /api/config  PATCH /api/config"),
  ("wf_36_cfg_history.png","LFM.CFG.HISTORY","36 설정 변경 이력",
   "설정값 변경 전/후 이력. 변경자, 변경일시, 이전 값, 현재 값 조회.",
   ["이전 값으로 되돌리기(롤백) 버튼 제공","어드민 역할만 접근 가능"],
   "GET /api/config/history  POST /api/config/rollback/{id}"),
  ("wf_37_role_list.png","LFM.ROLE.LIST","37 역할 권한 관리",
   "사용자 목록, 역할(어드민/QA/뷰어) 관리, 권한 범위 표시, 사용자 추가/비활성화.",
   ["어드민만 역할 변경 가능","비활성화 사용자는 로그인 불가","역할별 권한 범위 요약 표 하단 표시"],
   "GET /api/roles  POST /api/roles  PATCH /api/roles/{id}"),
]

IMG_W = PW - ML - MR
IMG_H = IMG_W * (1600/2400)  # 원본 비율 유지

for png, sid, name, purpose, rules, api in SCREENS:
    story.append(PageBreak())
    # 화면 헤더
    story.append(Paragraph(name, sTitle))
    story.append(Spacer(1, 1*mm))
    story.append(Paragraph(f"화면 ID: {sid}", sSmall))
    story.append(Spacer(1, 3*mm))
    # 와이어프레임 PNG
    img_path = DIAG / png
    if img_path.exists():
        story.append(RLImage(str(img_path), width=IMG_W, height=IMG_H))
    else:
        story.append(Paragraph(f"[이미지 없음: {png}]", sSmall))
    story.append(Spacer(1, 4*mm))
    # 목적
    story.append(Paragraph("목적", sSub))
    story.append(Paragraph(purpose, sBody))
    story.append(Spacer(1, 3*mm))
    # 업무 규칙
    story.append(Paragraph("업무 규칙", sSub))
    for rule in rules:
        story.append(Paragraph(f"• {rule}", sBody))
    story.append(Spacer(1, 3*mm))
    # API
    story.append(Paragraph("연관 API", sSub))
    story.append(Paragraph(api, sBody))

doc.build(story)
kb = OUT.stat().st_size // 1024
print(f"저장: {OUT}  ({kb} KB)  — {len(SCREENS)}개 화면")
