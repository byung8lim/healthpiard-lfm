#!/usr/bin/env python3
"""화면 목록 Excel 생성"""
from pathlib import Path
import openpyxl
from openpyxl.styles import (Font, PatternFill, Alignment, Border, Side,
                              GradientFill)
from openpyxl.utils import get_column_letter

OUT = Path(__file__).parent.parent / "docs/design/pdf/화면목록_및_기능정의.xlsx"

SCREENS = [
    # (순번, 화면ID, 한글파일명, 카테고리, 주요기능요약, 비고)
    ( 1,"LFM.AUTH.LOGIN",   "01_로그인",                   "인증",     "ID/PW 로그인, 세션 관리, 역할별 초기 화면 이동",                "P2 역할 기반 접근 제어"),
    ( 2,"LFM.DASH.01",      "02_대시보드",                 "대시보드", "파이프라인 현황, Action Queue, KPI 타일, 최근 작업 이력",        "P7 메인 화면"),
    ( 3,"LFM.CLASS.LIST",   "03_클래스_목록",              "클래스",   "등록 클래스 목록, 클래스별 이미지 수·정확도·상태 조회",           ""),
    ( 4,"LFM.CLASS.DETAIL", "04_클래스_상세",              "클래스",   "클래스 상세 정보, 대표 이미지, 혼동 현황, 격리 이미지",          "P3 혼동 현황"),
    ( 5,"LFM.CLASS.CREATE", "05_클래스_등록",              "클래스",   "신규 클래스 등록, 초기 이미지 업로드, 라벨 설정",               ""),
    ( 6,"LFM.IMG.IMPORT",   "06_이미지_수집",              "이미지",   "디렉터리/ZIP 배치 가져오기, 클래스 자동 매핑, 중복 제거",        "P5 배치 로딩"),
    ( 7,"LFM.IMG.LIST",     "07_이미지_목록",              "이미지",   "전체 이미지 목록, 클래스·상태·배치 필터, 썸네일 보기",           ""),
    ( 8,"LFM.IMG.DETAIL",   "08_이미지_상세",              "이미지",   "이미지 원본, 라벨 정보, 모델 예측 결과, 격리/승인 처리",         "P6"),
    ( 9,"LFM.QUAL.LIST",    "09_품질_판정",                "품질",     "Confident Learning 의심 이미지 검토, 격리/승인 처리",            "P5 Confident Learning"),
    (10,"LFM.ISOL.LIST",    "10_격리_목록",                "격리",     "격리 이미지 목록, 클래스·이유별 필터, 재검토 요청",             "P6"),
    (11,"LFM.ISOL.DETAIL",  "11_격리_이미지_상세",         "격리",     "격리 이미지 상세, 격리 사유, 원복/삭제 처리",                   "P6"),
    (12,"LFM.ISOL.BULK",    "12_격리_일괄_처리",           "격리",     "다중 이미지 선택 후 일괄 격리/원복, 클래스 단위 처리",          "P4 블리-클래스 연동"),
    (13,"LFM.GOLDEN.LIST",  "13_골든셋_목록",              "골든셋",   "Golden Set 목록, 버전별 조회, 평가 이력 연동",                  "P1 PTQ 검증용"),
    (14,"LFM.GOLDEN.CREATE","14_골든셋_생성",              "골든셋",   "골든셋 이미지 선택·등록, 버전 태그, 클래스 커버리지 확인",       "P1"),
    (15,"LFM.SNAP.LIST",    "15_스냅샷_목록",              "스냅샷",   "스냅샷 목록, 클래스 수·이미지 수·기반 배치 표시",               "P8 파이프라인"),
    (16,"LFM.SNAP.CREATE",  "16_스냅샷_생성",              "스냅샷",   "품질 통과 이미지 기준 스냅샷 생성, 클래스 선택, 메모 입력",     "P8"),
    (17,"LFM.SNAP.DETAIL",  "17_스냅샷_상세",              "스냅샷",   "스냅샷 클래스별 이미지 수, 품질 통과율, 격리 제외 현황",        ""),
    (18,"LFM.TRAIN.LIST",   "18_학습_목록",                "학습",     "학습 이력, 진행 중 에포크, 정확도, 상태 모니터링",              "P8"),
    (19,"LFM.TRAIN.EXEC",   "19_학습_실행",                "학습",     "스냅샷 선택, 하이퍼파라미터 설정, 학습 시작",                   "P5 반자동 사전학습"),
    (20,"LFM.TRAIN.DETAIL", "20_학습_상세",                "학습",     "학습 설정, epoch별 loss·accuracy 그래프, 로그 조회",            "P1"),
    (21,"LFM.EVAL.RESULT",  "21_평가_결과",                "평가",     "클래스별 Precision/Recall/F1, 전체 정확도, TFLite 하락폭",      "P1 P2 P3"),
    (22,"LFM.EVAL.MATRIX",  "22_혼동_행렬",                "평가",     "클래스 간 Confusion Matrix 히트맵, 오탐 셀 이미지 조회 연동",   "P7"),
    (23,"LFM.EVAL.BLEED",   "23_블리_클래스_분석",         "평가",     "블리-클래스 자동 탐지, 영향 받는 클래스·이미지 목록, 격리 처리","P4 핵심 화면"),
    (24,"LFM.FEED.LIST",    "24_피드백_목록",              "피드백",   "현장 오예측 피드백 목록, 클래스·날짜 필터",                    "P6 재검증"),
    (25,"LFM.FEED.VERIFY",  "25_피드백_검증",              "피드백",   "피드백 이미지 직접 검토, 라벨 수정 또는 격리 처리",             "P6"),
    (26,"LFM.FEED.IMPACT",  "26_피드백_영향_분석",         "피드백",   "피드백 반영 전/후 정확도 변화, 클래스별 영향도 분석",           "P3 P4"),
    (27,"LFM.REL.LIST",     "27_릴리스_목록",              "릴리스",   "릴리스 이력, 버전·정확도·TFLite 하락폭·상태 표시",             "P8"),
    (28,"LFM.REL.BUILD",    "28_릴리스_빌드",              "릴리스",   "Gate 체크리스트(C1~C5) 확인, 최종 승인/반려",                   "P2 Gate"),
    (29,"LFM.REL.DETAIL",   "29_릴리스_상세",              "릴리스",   "릴리스 버전 상세, 포함 클래스, 평가 결과 링크, 배포 이력",     ""),
    (30,"LFM.OPS.LIST",     "30_운영_작업_목록",           "운영",     "파이프라인 운영 작업(배치·학습·변환) 목록, 상태 모니터링",     "P8"),
    (31,"LFM.OPS.CREATE",   "31_운영_작업_생성",           "운영",     "운영 작업 수동 등록, 작업 유형·파라미터 설정",                 ""),
    (32,"LFM.OPS.DETAIL",   "32_운영_작업_상세",           "운영",     "작업 로그, 실행 결과, 오류 원인 분석",                         ""),
    (33,"LFM.CYCLE.LIST",   "33_학습_사이클_목록",         "사이클",   "End-to-End 파이프라인 사이클 목록, 단계별 진행 현황",           "P8"),
    (34,"LFM.CYCLE.DETAIL", "34_학습_사이클_상세",         "사이클",   "사이클 각 단계(수집→릴리스) 상세 현황, 소요 시간, 결과",       "P8"),
    (35,"LFM.CFG.OPS",      "35_운영_설정",                "설정",     "런타임 Dynamic Config — 정확도 임계값·최소 클래스 수·최소 이미지 수 설정","P2 핵심"),
    (36,"LFM.CFG.HISTORY",  "36_설정_변경_이력",           "설정",     "설정값 변경 이력, 변경자·변경일·이전값·현재값 조회",           "P2"),
    (37,"LFM.ROLE.LIST",    "37_역할_권한_관리",           "관리",     "사용자 역할(어드민/QA/뷰어) 목록, 권한 설정, 사용자 추가",    "P2"),
]

# ── 색상
DARK    = "0F172A"
BLUE    = "1D4ED8"
LGRAY   = "F1F3F6"
WHITE   = "FFFFFF"
CAT_COLORS = {
    "인증":    "7C3AED", "대시보드": "0F172A", "클래스":  "0369A1",
    "이미지":  "0891B2", "품질":    "D97706",  "격리":    "B45309",
    "골든셋":  "15803D", "스냅샷":  "065F46",  "학습":    "1D4ED8",
    "평가":    "B91C1C", "피드백":  "9333EA",  "릴리스":  "92400E",
    "운영":    "374151", "사이클":  "1E3A8A",  "설정":    "475569",
    "관리":    "4B5563",
}

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "화면목록"

# ── 열 너비
ws.column_dimensions["A"].width = 6
ws.column_dimensions["B"].width = 22
ws.column_dimensions["C"].width = 28
ws.column_dimensions["D"].width = 10
ws.column_dimensions["E"].width = 55
ws.column_dimensions["F"].width = 22

# ── 헤더
headers = ["순번", "화면 ID", "한글 파일명 (신규)", "카테고리", "주요 기능 요약", "비고 (P-ID 연관)"]
for ci, h in enumerate(headers, 1):
    c = ws.cell(row=1, column=ci, value=h)
    c.font = Font(name="맑은 고딕", bold=True, color=WHITE, size=10)
    c.fill = PatternFill("solid", fgColor=DARK)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = Border(
        bottom=Side(style="medium", color="334155"),
        right=Side(style="thin", color="334155"),
    )
ws.row_dimensions[1].height = 28

# ── 데이터
thin = Side(style="thin", color="E2E8F0")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

for row_data in SCREENS:
    no, sid, kor, cat, func, note = row_data
    ri = no + 1
    rfill = PatternFill("solid", fgColor="FFFFFF" if no % 2 == 1 else "F8FAFC")
    cat_color = CAT_COLORS.get(cat, "374151")

    vals = [no, sid, kor, cat, func, note]
    for ci, val in enumerate(vals, 1):
        c = ws.cell(row=ri, column=ci, value=val)
        c.font = Font(name="맑은 고딕", size=9,
                      bold=(ci == 3),
                      color=cat_color if ci == 4 else "111827")
        c.fill = rfill
        c.border = border
        c.alignment = Alignment(
            horizontal="center" if ci in (1, 4) else "left",
            vertical="center", wrap_text=True,
        )
    ws.row_dimensions[ri].height = 36

# ── 합계 행
last = len(SCREENS) + 2
c = ws.cell(row=last, column=1, value=f"총 {len(SCREENS)}개 화면")
c.font = Font(name="맑은 고딕", bold=True, size=10, color=WHITE)
c.fill = PatternFill("solid", fgColor=BLUE)
ws.merge_cells(f"A{last}:F{last}")
c.alignment = Alignment(horizontal="center", vertical="center")
ws.row_dimensions[last].height = 24

# ── 카테고리 범례 시트
ws2 = wb.create_sheet("카테고리")
ws2.column_dimensions["A"].width = 14
ws2.column_dimensions["B"].width = 10
ws2.column_dimensions["C"].width = 8
ws2["A1"] = "카테고리"
ws2["B1"] = "색상 코드"
ws2["C1"] = "화면 수"
for c in [ws2["A1"], ws2["B1"], ws2["C1"]]:
    c.font = Font(name="맑은 고딕", bold=True, color=WHITE)
    c.fill = PatternFill("solid", fgColor=DARK)
    c.alignment = Alignment(horizontal="center")

from collections import Counter
cat_cnt = Counter(s[3] for s in SCREENS)
for ri2, (cat, color) in enumerate(CAT_COLORS.items(), 2):
    ws2.cell(row=ri2, column=1, value=cat).font = Font(name="맑은 고딕", size=9)
    cc = ws2.cell(row=ri2, column=2, value=f"#{color}")
    cc.font = Font(name="맑은 고딕", size=9, color=color)
    ws2.cell(row=ri2, column=3, value=cat_cnt.get(cat, 0)).font = Font(name="맑은 고딕", size=9)

wb.save(OUT)
print(f"저장: {OUT}  ({OUT.stat().st_size//1024} KB)  — {len(SCREENS)}개 화면")
