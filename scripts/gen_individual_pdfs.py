#!/usr/bin/env python3
"""37개 와이어프레임 PNG → 개별 한글 PDF 파일 생성"""
from pathlib import Path
from PIL import Image

DIAG = Path("C:/dev/workspace/healthpiard-lfm.v4/docs/design/diagrams")
OUT = Path("C:/dev/workspace/healthpiard-lfm.v4/docs/design/pdf")
OUT.mkdir(parents=True, exist_ok=True)

SCREENS = [
    ("wf_01_auth_login.png",       "01_로그인.pdf"),
    ("wf_02_dashboard.png",         "02_대시보드.pdf"),
    ("wf_03_class_list.png",        "03_클래스_목록.pdf"),
    ("wf_04_class_detail.png",      "04_클래스_상세.pdf"),
    ("wf_05_class_create.png",      "05_클래스_등록.pdf"),
    ("wf_06_img_import.png",        "06_이미지_수집.pdf"),
    ("wf_07_img_list.png",          "07_이미지_목록.pdf"),
    ("wf_08_img_detail.png",        "08_이미지_상세.pdf"),
    ("wf_09_qual_list.png",         "09_품질_판정.pdf"),
    ("wf_10_isol_list.png",         "10_격리_목록.pdf"),
    ("wf_11_isol_detail.png",       "11_격리_이미지_상세.pdf"),
    ("wf_12_isol_bulk.png",         "12_격리_일괄_처리.pdf"),
    ("wf_13_golden_list.png",       "13_골든셋_목록.pdf"),
    ("wf_14_golden_create.png",     "14_골든셋_생성.pdf"),
    ("wf_15_snap_list.png",         "15_스냅샷_목록.pdf"),
    ("wf_16_snap_create.png",       "16_스냅샷_생성.pdf"),
    ("wf_17_snap_detail.png",       "17_스냅샷_상세.pdf"),
    ("wf_18_train_list.png",        "18_학습_목록.pdf"),
    ("wf_19_train_exec.png",        "19_학습_실행.pdf"),
    ("wf_20_train_detail.png",      "20_학습_상세.pdf"),
    ("wf_21_eval_result.png",       "21_평가_결과.pdf"),
    ("wf_22_eval_matrix.png",       "22_혼동_행렬.pdf"),
    ("wf_23_eval_bleed.png",        "23_블리_클래스_분석.pdf"),
    ("wf_24_feed_list.png",         "24_피드백_목록.pdf"),
    ("wf_25_feed_verify.png",       "25_피드백_검증.pdf"),
    ("wf_26_feed_impact.png",       "26_피드백_영향_분석.pdf"),
    ("wf_27_rel_list.png",          "27_릴리스_목록.pdf"),
    ("wf_28_rel_build.png",         "28_릴리스_빌드.pdf"),
    ("wf_29_rel_detail.png",        "29_릴리스_상세.pdf"),
    ("wf_30_ops_list.png",          "30_운영_작업_목록.pdf"),
    ("wf_31_ops_create.png",        "31_운영_작업_생성.pdf"),
    ("wf_32_ops_detail.png",        "32_운영_작업_상세.pdf"),
    ("wf_33_cycle_list.png",        "33_학습_사이클_목록.pdf"),
    ("wf_34_cycle_detail.png",      "34_학습_사이클_상세.pdf"),
    ("wf_35_cfg_ops.png",           "35_운영_설정.pdf"),
    ("wf_36_cfg_history.png",       "36_설정_변경_이력.pdf"),
    ("wf_37_role_list.png",         "37_역할_권한_관리.pdf"),
]

ok=0; fail=0
for png_name, pdf_name in SCREENS:
    src = DIAG / png_name
    dst = OUT / pdf_name
    if not src.exists():
        print(f"  [없음] {png_name}"); fail+=1; continue
    img = Image.open(src).convert("RGB")
    # A4 가로 비율로 맞춤 (297mm × 210mm @150dpi = 1754×1240)
    img.save(dst, "PDF", resolution=150)
    kb = dst.stat().st_size // 1024
    print(f"  저장: {pdf_name}  ({kb} KB)"); ok+=1

print(f"\n완료: {ok}개 성공  /  {fail}개 실패")
