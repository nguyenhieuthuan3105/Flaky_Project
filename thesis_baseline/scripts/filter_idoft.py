"""
Loc danh sach ung vien Flaky Test (nhom OD/OD-Vic va NOD) tu repo IDoFT moi nhat
va tu dong xuat thong ke Pheu loc tinh (Static Filtering Funnel) cho Giai doan 1.
"""

from datetime import datetime
from pathlib import Path
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "data" / "raw" / "idoft" / "pr-data.csv"
OUT_DIR = BASE_DIR / "data" / "candidates"
REPORT_PATH = BASE_DIR / "reports" / "funnel_stage1_static.md"

# Danh sach repo qua lon / build qua lau (>15-60 phut) nen loai som theo quy tac Fast-Fail
HEAVY_REPOS = [
    "wildfly/wildfly",
    "apache/hadoop",
    "apache/hbase",
    "apache/flink",
    "apache/spark",
    "apache/hive",
    "apache/kafka",
    "apache/cassandra",
    "apache/pulsar",
    "apache/beam",
    "apache/druid",
    "apache/ignite",
    "apache/camel",
    "apache/geode",
    "apache/ambari",
    "apache/nifi",
    "apache/pinot",
    "apache/seatunnel",
    "apache/doris",
    "elastic/elasticsearch",
    "prestodb/presto",
    "trinodb/trino",
    "alluxio/alluxio",
]


def main() -> None:
    if not RAW_CSV.exists():
        print(f"[ERROR] Khong tim thay file: {RAW_CSV}")
        print("Hay chay buoc clone IDoFT truoc (tu thu muc thesis_baseline/):")
        print("  cd data/raw")
        print("  git clone --depth 1 https://github.com/TestingResearchIllinois/idoft.git")
        sys.exit(1)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_CSV, low_memory=False)
    total_rows = len(df)
    print(f"[FUNNEL-0] Tong so dong trong idoft/pr-data.csv: {total_rows}")
    print(f"           Cac cot: {list(df.columns)}")

    # Chuan hoa cot quan trong
    df["Category_str"] = df["Category"].fillna("").astype(str).str.strip()
    df["Status_str"] = df["Status"].fillna("").astype(str).str.strip()
    df["Project_str"] = df["Project URL"].fillna("").astype(str).str.lower().str.strip()

    is_heavy = df["Project_str"].apply(lambda u: any(h in u for h in HEAVY_REPOS))
    is_dead = df["Status_str"].isin(["RepoDeleted", "RepoArchived", "Deleted"])

    # ==========================================================
    # NHANH 1: ORDER-DEPENDENT (OD / OD-Vic)
    # ==========================================================
    od_all = df[df["Category_str"].isin(["OD", "OD-Vic"])]
    od_accepted = od_all[od_all["Status_str"] == "Accepted"]
    od_clean = od_accepted[
        (~is_heavy.loc[od_accepted.index]) & (~is_dead.loc[od_accepted.index])
    ].copy()

    # Uu tien repo co so bai vua phai (2-15 bai) va nhom OD-Vic len dau
    repo_counts_od = od_clean["Project URL"].value_counts()
    od_clean["repo_test_count"] = od_clean["Project URL"].map(repo_counts_od)
    od_clean = od_clean.sort_values(
        by=["Category_str", "repo_test_count", "Project URL"],
        ascending=[False, False, True],
    )
    od_out = OUT_DIR / "candidates_od.csv"
    od_clean.drop(columns=["Category_str", "Status_str", "Project_str"]).to_csv(
        od_out, index=False
    )

    # ==========================================================
    # NHANH 2: NON-ORDER-DEPENDENT (NOD -> Loc sang Async Wait)
    # ==========================================================
    nod_all = df[df["Category_str"].str.contains("NOD", na=False)]
    nod_status_counts = nod_all["Status_str"].replace("", "(Empty/NaN)").value_counts()

    nod_with_fix = nod_all[
        nod_all["Status_str"].isin(["Accepted", "DeveloperFixed", "InspiredAFix", "Opened"])
    ]
    nod_clean_fix = nod_with_fix[
        (~is_heavy.loc[nod_with_fix.index]) & (~is_dead.loc[nod_with_fix.index])
    ].copy()

    # Pool du phong: cac bai NOD chua co PR/Status nhung repo nhe (de kiem chung neu tap co PR qua it)
    nod_backup = nod_all[
        (nod_all["Status_str"] == "") & (~is_heavy.loc[nod_all.index])
    ].copy()
    repo_counts_nod = nod_backup["Project URL"].value_counts()
    nod_backup["repo_test_count"] = nod_backup["Project URL"].map(repo_counts_nod)
    nod_backup = nod_backup.sort_values(
        by=["repo_test_count", "Project URL"], ascending=[False, True]
    )

    nod_fix_out = OUT_DIR / "candidates_nod_with_pr.csv"
    nod_backup_out = OUT_DIR / "candidates_nod_backup.csv"

    nod_clean_fix.drop(columns=["Category_str", "Status_str", "Project_str"]).to_csv(
        nod_fix_out, index=False
    )
    nod_backup.drop(columns=["Category_str", "Status_str", "Project_str"]).to_csv(
        nod_backup_out, index=False
    )

    # ==========================================================
    # IN TOM TAT & XUAT BAO CAO PHEU LOC TINH
    # ==========================================================
    print("\n--- NHANH 1: ORDER-DEPENDENT (OD / OD-Vic) ---")
    print(f"  Tong OD / OD-Vic          : {len(od_all)}")
    print(f"  Status == Accepted        : {len(od_accepted)}")
    print(f"  Sau khi loai repo nang    : {len(od_clean)} bai ({od_clean['Project URL'].nunique()} repo)")
    print(f"  -> Da luu: {od_out}")

    print("\n--- NHANH 2: NON-ORDER-DEPENDENT (NOD) ---")
    print(f"  Tong dong chua NOD        : {len(nod_all)}")
    print(f"  Co PR/Fix (4 trang thai)  : {len(nod_with_fix)}")
    print(f"  Sau khi loai repo nang    : {len(nod_clean_fix)} bai ({nod_clean_fix['Project URL'].nunique()} repo)")
    print(f"  Pool du phong (chua PR)   : {len(nod_backup)} bai ({nod_backup['Project URL'].nunique()} repo)")
    print(f"  -> Da luu: {nod_fix_out}")
    print(f"  -> Da luu: {nod_backup_out}")

    top_od_repos = od_clean["Project URL"].value_counts().head(15)
    top_nod_fix_repos = nod_clean_fix["Project URL"].value_counts().head(15)

    report_lines = [
        "# BÁO CÁO PHỄU LỌC TĨNH TỪ IDoFT (GIAI ĐOẠN 1 - BƯỚC 2)",
        "",
        f"> **Thời điểm chạy:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"> **File nguồn:** `data/raw/idoft/pr-data.csv`  ",
        f"> **Tổng số dòng trong IDoFT Java (`pr-data.csv`):** **{total_rows}**",
        "",
        "## 1. Phễu lọc Nhánh `OD / OD-Vic`",
        "",
        "| Tầng lọc | Số lượng bài test | Số repo duy nhất |",
        "| :--- | :---: | :---: |",
        f"| Tổng dòng `Category` thuộc `OD` hoặc `OD-Vic` | {len(od_all)} | {od_all['Project URL'].nunique()} |",
        f"| Có `Status == Accepted` (có PR Ground Truth) | {len(od_accepted)} | {od_accepted['Project URL'].nunique()} |",
        f"| Loại repo quá nặng / bị xóa (`candidates_od.csv`) | **{len(od_clean)}** | **{od_clean['Project URL'].nunique()}** |",
        "",
        "### Top 15 repo ứng viên `OD / OD-Vic` (đã loại repo quá nặng)",
        "",
        "| Repo | Số bài test ứng viên |",
        "| :--- | :---: |",
    ]
    for url, cnt in top_od_repos.items():
        report_lines.append(f"| {url} | {cnt} |")

    report_lines.extend([
        "",
        "## 2. Phễu lọc Nhánh `NOD` (ứng viên cho `Async Wait`)",
        "",
        "| Tầng lọc | Số lượng bài test | Số repo duy nhất |",
        "| :--- | :---: | :---: |",
        f"| Tổng dòng có chứa `NOD` | {len(nod_all)} | {nod_all['Project URL'].nunique()} |",
        f"| Có PR/Fix (`Accepted`, `DeveloperFixed`, `InspiredAFix`, `Opened`) | {len(nod_with_fix)} | {nod_with_fix['Project URL'].nunique()} |",
        f"| Loại repo quá nặng / bị xóa (`candidates_nod_with_pr.csv`) | **{len(nod_clean_fix)}** | **{nod_clean_fix['Project URL'].nunique()}** |",
        f"| Pool dự phòng chưa có PR (`candidates_nod_backup.csv`) | {len(nod_backup)} | {nod_backup['Project URL'].nunique()} |",
        "",
        "### Phân bố `Status` của toàn bộ nhóm `NOD` trong IDoFT",
        "",
        "| Status | Số lượng |",
        "| :--- | :---: |",
    ])
    for st, cnt in nod_status_counts.items():
        report_lines.append(f"| `{st}` | {cnt} |")

    report_lines.extend([
        "",
        "### Top repo ứng viên `NOD` có PR/Fix",
        "",
        "| Repo | Số bài test ứng viên |",
        "| :--- | :---: |",
    ])
    for url, cnt in top_nod_fix_repos.items():
        report_lines.append(f"| {url} | {cnt} |")

    REPORT_PATH.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"\n[OK] Da xuat bao cao pheu loc tinh tai: {REPORT_PATH}")


if __name__ == "__main__":
    main()
