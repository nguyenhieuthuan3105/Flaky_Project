# KẾ HOẠCH CHI TIẾT HOÀN THIỆN GIAI ĐOẠN 1 (BENCHMARK & BASELINE TỐI THIỂU)

> **Đề tài:** *LLM-Guided Automated Repair of Flaky Tests with Semantic Constraints*  
> **Mục tiêu tài liệu:** Đối chiếu toàn bộ hiện trạng công việc giữa 2 thành viên sau tuần kiểm toán FlakyFix, chỉ rõ những hạng mục còn thiếu của Giai đoạn 1, và cung cấp hướng dẫn thực hành chi tiết từng bước (kèm lệnh, script và tiêu chí nghiệm thu) để hoàn thiện sớm nhất phần Benchmark + Baseline tối thiểu báo cáo GVHD (Thầy Quang).  
> **Ngày lập kế hoạch:** 07/12/2026 · **Cập nhật tiến độ:** **08/12/2026 (Đã hoàn thành Mốc 1 MVP — 10/10 bài chạy thật, vượt tiến độ 3 ngày!)**  
> **Lưu ý mốc thời gian Khoa CNTT:** Ngày **22/12/2026** là hạn nộp báo cáo tiến độ (Đợt 2 K2022) / hạn nộp đơn đăng ký D34 (Đợt 1 K2023) có xác nhận của GVHD.

---

## PHẦN 1. ĐỐI CHIẾU HIỆN TRẠNG: ĐÃ LÀM GÌ vs. CHƯA LÀM GÌ?

Sau khi rà soát toàn bộ tài liệu ([`Ke_Hoach_Khoa_Luan_Flaky_Repair.md`](file:///d:/STD/ForGraduate/Flaky/Ke_Hoach_Khoa_Luan_Flaky_Repair.md), [`detai29-guideline.md`](file:///d:/STD/ForGraduate/detai29-guideline.md), [`AD_RoFT_CICD_P_proposal.md`](file:///d:/STD/ForGraduate/AD_RoFT_CICD_P_proposal.md)) và kiểm tra trực tiếp các tệp tin, dataset cũng như môi trường phần mềm đang có trên máy, hiện trạng được phân tách rõ ràng thành 3 phần sau:

### 1.1. Bảng tổng hợp hiện trạng (Audit Matrix)

| Hạng mục | Partner đã làm (Tuần vừa qua) | Bạn đã làm (Trước đó) | CHƯA LÀM (Bạn cần đảm nhiệm ở GĐ1) |
| :--- | :--- | :--- | :--- |
| **1. Nghiên cứu & Audit FlakyFix** | ✅ Chạy lại `Automated_labelling_tool.py` (562 bài).<br>✅ Train lại `UniXcoder (FNN)` 4-fold trên `change_assertion.csv` (`Model.pt`: Acc 83.99%, Prec 87.61%, Rec 56.57%, F1 68.75%).<br>✅ Audit dữ liệu gốc và phát hiện: **100% tập 181 bài GPT & 35 bài chạy thật của FlakyFix là `ID` (0 bài OD, 0 bài AW)**. | ✅ Dịch đầy đủ paper `FlakyFix.md` (918 dòng).<br>✅ Chạy tái lập 100% `Logestic_Regression_FlakyFix.ipynb` (khớp Bảng VII, VIII, Hình 9, Acc 80%, Chi-Square $p=0.010$).<br>✅ Chạy thử thành công 1 test `JSON-java` (loại `ID`). | *(Đã hoàn thành 100% — Không cần đào thêm vào FlakyFix nữa, chỉ tổng hợp lại thành 1 bảng dẫn chứng Research Gap).* |
| **2. Thiết kế kiến trúc & Flowchart** | ✅ Cập nhật Flowchart chuẩn thuật ngữ **iDFlakies** & **iFixFlakies** (bỏ từ sai "cây vi phân").<br>✅ Tách bạch Hiện tượng (`NOD`) và Nguyên nhân (`Async Wait`) qua Bước 1B.<br>✅ Chốt lộ trình 4 giai đoạn và 5 độ đo đánh giá. | ✅ Chốt tên đề tài + Abstract chuẩn với Thầy Quang.<br>✅ Xác minh toàn bộ DOI/tác giả tài liệu tham khảo. | *(Đã xong thiết kế khung — GĐ1 tập trung hiện thực hóa dữ liệu & thực thi).* |
| **3. Hạ tầng môi trường chạy Java Benchmark** | ❌ Chưa thiết lập Docker hay bộ JDK đa phiên bản. | ✅ Đã cài đủ **JDK 8 (`1.8.0_514`), JDK 11 (`11.0.33`), JDK 17, JDK 21**, Maven 3.9.16, Python 3.13.3, Git `core.longpaths=true`.<br>✅ Đã tạo [`use-jdk.ps1`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/scripts/use-jdk.ps1), [`sync_repos.py`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/scripts/sync_repos.py), [`.gitignore`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/.gitignore), [`running_guiding.md`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/running_guiding.md). | *(Đã hoàn thành 100% hạ tầng JDK Local + Shaker Core-0 không cần Docker).* |
| **4. Nguồn dữ liệu IDoFT mới nhất** | ❌ Mới ghi lệnh trong kế hoạch. | ✅ Đã clone `TestingResearchIllinois/idoft` mới nhất (**8.075 dòng**).<br>✅ Đã viết & chạy [`filter_idoft.py`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/scripts/filter_idoft.py) (portable) xuất **267 `OD/OD-Vic` (40 repo)**, **61 `NOD` có PR/Fix (14 repo)** và báo cáo [`funnel_stage1_static.md`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/reports/funnel_stage1_static.md). | *(Đã hoàn thành 100%).* |
| **5. Dựng Benchmark chạy thật (`benchmark_od_aw.csv`)** | ❌ Chưa có file CSV / repo OD, AW. | ✅ **ĐÃ ĐẠT MỐC 1 (MVP — 10/10 bài chạy thật trên 5 repo):**<br>• **6 `OD-Victim`**: `aismessages` (`OD_01`–`02`), `marine-api` (`OD_03`–`04`), `rrd4j` (`OD_05`–`06`, gồm PR 12/2025).<br>• **4 `Async-Wait`**: `Java-WebSocket` (`AW_01`–`02`, gồm PR #1518 ngày 05/12/2026), `dianping/cat` (`AW_03`–`04`).<br>✅ Đã lưu Ground Truth (`data/ground_truth/`) & 20 file log/JSON chuẩn (`logs/repro/`). | ⏳ *(Tùy chọn Mốc 2)* Mở rộng thêm 5–10 bài để lên 15–20 bài chuẩn (có thể làm song song hoặc sau khi chạy xong Pilot Baseline).<br>⏳ Bổ sung `gt_diff.patch` cho `AW_03`, `AW_04` từ PR #2320, #2323. |
| **6. Tự động hóa & Cầu nối Baseline tối thiểu** | ❌ Chưa có script tái hiện. | ✅ Đã hoàn thiện [`OrderedJUnit4Runner.java`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/scripts/OrderedJUnit4Runner.java) và [`reproduce_benchmark.py`](file:///d:/STD/ForGraduate/Flaky/thesis_baseline/scripts/reproduce_benchmark.py) (hỗ trợ cả `order_polluter`, `cpu_stress_core0_<N>` kiểu Shaker & `normal_timing`). | ❌ **CHƯA chạy Vanilla LLM Baseline tối thiểu** (`logs/vanilla_llm/` đang trống).<br>❌ **CHƯA viết báo cáo tổng hợp GĐ1** (`reports/stage1_benchmark_report.md`). |

> **Cập nhật trạng thái (08/12/2026):** Nhóm đã **hoàn thành 100% Mốc 1 (MVP Benchmark 10/10 bài chạy thật + toàn bộ bộ công cụ tự động hóa)** chỉ trong 2 ngày. Việc duy nhất còn lại để chốt Giai đoạn 1 và báo cáo Thầy Quang là **Bước 6.2 (Chạy Vanilla LLM Baseline tối thiểu)** và **Bước 7 (Xuất `reports/stage1_benchmark_report.md`)**!

---

### 1.2. Hai "Cái Bẫy" Quan Trọng Cần Tránh Ngay Từ Đầu

Qua kiểm tra thực tế môi trường máy và dữ liệu `Idoft_data-23_oct_2023.csv` đang có trên đĩa, có 2 rủi ro lớn mà kế hoạch của Partner chưa lường hết — bạn cần xử lý chủ động ngay trong kế hoạch này:

1. **Bẫy #1 — Sự khan hiếm cực độ của `NOD` có `Status == Accepted` trong IDoFT:**
   * Kiểm tra thực tế bản `Idoft_data-23_oct_2023.csv` (5.500 dòng) cho thấy:
     * Nhóm **`OD` + `OD-Vic`** có tới **154 bài** đạt `Status == Accepted` (87 `OD-Vic` + 67 `OD`) $\rightarrow$ Nguồn rất dồi dào.
     * Nhóm **`NOD`** có 734 dòng tổng cộng, nhưng **chỉ có 9 dòng `Status == Accepted`** (trong đó thuần `NOD` chỉ có **4 bài** ở 2 repo `pinterest/secor` và `querydsl/querydsl`, cộng thêm 3 bài `DeveloperFixed`, 2 bài `Opened`).
   * **Hệ quả:** Dù bản `idoft` mới nhất (2024–2026) có bổ sung thêm, nếu bạn **lọc cứng** `Category == NOD` VÀ `Status == Accepted`, rất có thể chỉ tìm được 3–5 bài build thành công, **không đủ 10–15 bài Async Wait**.
   * **Giải pháp chủ động (Chiến lược 3 tầng cho nhóm `Async Wait`):**
     * *Tầng 1 (Ưu tiên cao nhất):* Lọc trong `idoft/pr-data.csv` mới nhất các dòng chứa `NOD` có `Status` thuộc nhóm `{Accepted, DeveloperFixed, InspiredAFix, Opened}` (miễn là có `PR Link` hoặc `Notes` dẫn tới commit sửa của dev để lấy Ground Truth).
     * *Tầng 2:* Lọc các dòng `NOD` chưa có `Status` (`NaN`) nhưng repo nhỏ, dễ build và tái hiện được lỗi Async Wait thật trên máy (lưu ý: các ca không có PR Ground Truth vẫn đo được đầy đủ 4/5 độ đo cốt lõi là `Pass@50`, `Cheating Rate`, `Mutation Score`, `Execution Time`; chỉ riêng `CodeBLEU` tính trên tập con có PR Ground Truth và ghi chú rõ trong báo cáo).
     * *Tầng 3 (Dự phòng chuẩn học thuật):* Nếu IDoFT vẫn thiếu ca `Async Wait` tái hiện ổn định, bổ sung 5–8 ca `Async Wait` kinh điển bằng Java/Maven từ dataset công khai của **Shaker (ICSME 2020)** hoặc **FlakeFlagger (ICSE 2021)** (cả hai đều đã nằm trong danh mục tài liệu tham khảo chuẩn của nhóm).

2. **Bẫy #2 — Lệch phiên bản JDK & Repo "Quái vật":**
   * Máy hiện chỉ có JDK 17 & 21, không có Docker. Rất nhiều dự án trong IDoFT (đặc biệt các commit giai đoạn 2020–2024) dùng Maven compiler target Java 8 hoặc 11, hoặc dùng các thư viện cũ không tương thích JDK 17+.
   * Các repo khổng lồ như `apache/hadoop`, `wildfly/wildfly`, `apache/hbase`, `apache/flink`, `apache/dubbo` có hàng trăm module, build mất 20–60 phút/lần và cực dễ chết dependency.
   * **Giải pháp:** Phải dựng sẵn **Docker (hoặc JDK 8 + JDK 11)** ở Bước 1, và đặt **luật loại sớm (Fast-Fail)**: bất kỳ repo nào `mvn test-compile` quá 5 phút hoặc lỗi dependency không sửa được trong 10 phút $\rightarrow$ **loại ngay lập tức và ghi lý do vào Phễu lọc**, chuyển sang repo kế tiếp!

---

## PHẦN 2. CHIẾN LƯỢC "CUỐN CHIẾU" ĐỂ BÁO CÁO BASELINE CHO THẦY SỚM NHẤT

Đừng đợi tìm đủ 30 bài mới bắt đầu chạy thử hay báo cáo! Hãy chia Giai đoạn 1 thành **2 Mốc (Milestones)**:

```
[MỐC 1: Ngày 1 – Ngày 4]  -->  Tập Hạt Nhân MVP: 10 bài chạy thật được
                               (5–6 bài OD-Victim + 4–5 bài Async Wait)
                               + Script tái hiện tự động chạy 1 lệnh ra log
                                       │
                                       ▼
[MỐC 1.5: Ngày 5]         -->  Chạy thử "Baseline Tối Thiểu" (Vanilla LLM)
                               ngay trên 4–6 bài hạt nhân này để có số liệu thật
                               & ví dụ LLM "chèn sleep / xóa assert" báo cáo Thầy!
                                       │
                                       ▼
[MỐC 2: Ngày 6 – Ngày 7]  -->  Mở rộng lên 15–20+ bài hoàn chỉnh (`benchmark_od_aw.csv`)
                               + Đóng băng Ground Truth + Hoàn thiện Báo cáo Phễu lọc
```

**Lý do chiến lược này tối ưu nhất:**
* Ngay cuối tuần này, dù vì lý do khách quan số bài mới đạt 10–15 bài, bạn **vẫn có đầy đủ sản phẩm chạy thật + log tái hiện + bảng số liệu Baseline tối thiểu** để demo trực tiếp cho Thầy Quang (đạt 100% yêu cầu *"có ngay Baseline tối thiểu sớm nhất"*).
* Khi Partner quay lại phối hợp tuần sau, 2 bạn có sẵn khung chuẩn `benchmark_od_aw.csv` và script runner để dễ dàng mở rộng thêm bài hoặc bước thẳng sang Giai đoạn 2 (Module phân loại động & chạy Full Baseline).

---

## PHẦN 3. HƯỚNG DẪN THỰC HIỆN TỪNG BƯỚC CHI TIẾT (STEP-BY-STEP PLAYBOOK)

### BƯỚC 1: Chuẩn hóa Thư mục & Thiết lập Môi trường JDK 8/11 (hoặc Docker)
* **Thời gian dự kiến:** 0.5 ngày (Sáng Ngày 1)
* **Mục tiêu:** Tạo không gian làm việc sạch tách khỏi thư mục `flaky-fix` cũ và bảo đảm máy biên dịch được các dự án Java 8 / 11 / 17.

#### 1.1. Tạo cấu trúc thư mục chuẩn của khóa luận
Mở PowerShell tại `d:\STD\ForGraduate\Flaky` và chạy lệnh tạo khung thư mục:

```powershell
$base = "d:\STD\ForGraduate\Flaky\thesis_baseline"
New-Item -ItemType Directory -Force -Path `
    "$base\data\raw", `
    "$base\data\candidates", `
    "$base\data\ground_truth", `
    "$base\repos", `
    "$base\scripts", `
    "$base\logs\repro", `
    "$base\logs\vanilla_llm", `
    "$base\reports"
```

Cấu trúc sau khi tạo:
```text
d:\STD\ForGraduate\Flaky\thesis_baseline\
├── data\
│   ├── raw\              # Repo TestingResearchIllinois/idoft mới nhất
│   ├── candidates\       # Danh sách ứng viên OD & NOD đã lọc sơ bộ
│   ├── ground_truth\     # Code flaky gốc & code fix chuẩn từ PR của từng bài
│   └── benchmark_od_aw.csv   # [OUTPUT CHÍNH] Bảng benchmark đã đóng băng
├── repos\                # Các dự án Java đã clone & checkout đúng SHA Detected
├── scripts\              # Script lọc IDoFT, script tái hiện lỗi, script chạy Vanilla LLM
├── logs\                 # Log chạy Maven thô (repro & vanilla_llm)
└── reports\              # Phễu lọc (funnel_report.md) & báo cáo gửi Thầy
```

#### 1.2. Thiết lập môi trường thực thi Java (Chọn 1 trong 2 phương án)

* **Phương án A — Cài Docker Desktop (KHUYÊN DÙNG — Tốt nhất cho cả GĐ1, GĐ2, GĐ3):**
  1. Cài Docker Desktop cho Windows (bật WSL2 backend) và khởi động lại máy.
  2. Kiểm tra `docker --version` chạy thành công.
  3. Kéo sẵn 2 image Maven chuẩn:
     ```powershell
     docker pull maven:3.8.8-eclipse-temurin-8
     docker pull maven:3.8.8-eclipse-temurin-11
     ```
  4. **Lợi ích cực lớn:**
     * Không xung đột JDK trên Windows; không bị lỗi đường dẫn dài (`MAX_PATH`) của Windows khi clone repo Java sâu.
     * Khi test nhóm **Async Wait**, bạn có thể thêm cờ `--cpus="0.5"` hoặc `--cpus="1.0"` để ép tải CPU cực kỳ khoa học (giả lập cơ chế của bài báo **Shaker - ICSME 2020**).
     * Chia sẻ cache thư viện Maven bằng volume `-v "$env:USERPROFILE\.m2:/root/.m2"` để không phải tải lại JAR mỗi lần chạy container.

* **Phương án B — Cài thêm JDK 8 & JDK 11 trực tiếp trên Windows (NẾU máy yếu RAM / không cài được Docker ngay):**
  1. Cài Temurin JDK 8 và JDK 11 qua `winget`:
     ```powershell
     winget install EclipseAdoptium.Temurin.8.JDK
     winget install EclipseAdoptium.Temurin.11.JDK
     ```
  2. Kiểm tra thư mục `C:\Program Files\Eclipse Adoptium\` có đủ 3 bản `jdk-8*`, `jdk-11*`, `jdk-17*`.
  3. Khi build từng project, chỉ cần đổi `JAVA_HOME` tạm thời trong phiên PowerShell:
     ```powershell
     $env:JAVA_HOME = "C:\Program Files\Eclipse Adoptium\jdk-11.0.xx-hotspot"
     $env:Path = "$env:JAVA_HOME\bin;$env:Path"
     mvn -version   # Xác nhận Maven đã nhận đúng Java 11
     ```
  4. Bật hỗ trợ đường dẫn dài trên Git Windows (tránh lỗi checkout repo Java có tên package dài):
     ```powershell
     git config --global core.longpaths true
     ```

* **Tiêu chí hoàn thành Bước 1:** Thư mục `thesis_baseline` đã sẵn sàng; chạy được Maven với cả JDK 8 và JDK 11 (qua Docker hoặc local).

---

### BƯỚC 2: Kéo IDoFT Mới Nhất & Lọc Danh Sách Ứng Viên Thông Minh
* **Thời gian dự kiến:** 0.5 ngày (Chiều Ngày 1)
* **Mục tiêu:** Tải dữ liệu IDoFT mới nhất (2026), chạy script lọc tự động để loại bỏ repo quá nặng/lỗi thời, tách riêng danh sách ứng viên cho `OD-Victim` và `NOD/Async Wait`, đồng thời ghi nhận số liệu **Tầng 1–3 của Phễu lọc**.

#### 2.1. Clone kho lưu trữ sống IDoFT từ UIUC
```powershell
cd d:\STD\ForGraduate\Flaky\thesis_baseline\data\raw
git clone --depth 1 https://github.com/TestingResearchIllinois/idoft.git
```
Kiểm tra các file CSV bên trong `idoft\` (thông thường file chính cho Java là `pr-data.csv`, có thêm `py-data.csv` cho Python — ta chỉ dùng `pr-data.csv`).

#### 2.2. Viết và chạy Script Lọc Ứng Viên (`scripts/filter_idoft.py`)
Tạo file `d:\STD\ForGraduate\Flaky\thesis_baseline\scripts\filter_idoft.py` với logic chuẩn sau:

```python
import pandas as pd
from pathlib import Path

RAW_CSV = Path(r"d:\STD\ForGraduate\Flaky\thesis_baseline\data\raw\idoft\pr-data.csv")
OUT_DIR = Path(r"d:\STD\ForGraduate\Flaky\thesis_baseline\data\candidates")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Danh sách các repo "quái vật" nên loại sớm để tránh tốn nhiều giờ build
HEAVY_REPOS = [
    "wildfly/wildfly", "apache/hadoop", "apache/hbase", "apache/flink",
    "apache/spark", "apache/hive", "apache/kafka", "apache/cassandra",
    "apache/pulsar", "apache/beam", "apache/druid", "apache/ignite",
    "apache/camel", "apache/geode", "apache/ambari", "apache/nifi",
    "elastic/elasticsearch", "presto", "trino", "alluxio/alluxio"
]

df = pd.read_csv(RAW_CSV, low_memory=False)
print(f"[FUNNEL-0] Tổng số dòng trong idoft/pr-data.csv: {len(df)}")
print("Các cột:", list(df.columns))

# Chuẩn hóa chuỗi
df["Category_str"] = df["Category"].astype(str).str.strip()
df["Status_str"] = df["Status"].astype(str).str.strip()
df["Project_str"] = df["Project URL"].astype(str).str.lower()

# Loại repo nặng và repo đã bị xóa/archive
is_heavy = df["Project_str"].apply(lambda u: any(h in u for h in HEAVY_REPOS))
is_dead = df["Status_str"].isin(["RepoDeleted", "RepoArchived", "Deleted"])

# --- NHÁNH 1: ORDER-DEPENDENT (OD / OD-Vic) ---
od_all = df[df["Category_str"].isin(["OD", "OD-Vic"])]
od_accepted = od_all[od_all["Status_str"] == "Accepted"]
od_clean = od_accepted[~is_heavy.loc[od_accepted.index] & ~is_dead.loc[od_accepted.index]].copy()

print(f"\n[OD] Tổng OD/OD-Vic: {len(od_all)}")
print(f"[OD] Status == Accepted: {len(od_accepted)}")
print(f"[OD] Sau khi loại repo quá nặng/dead: {len(od_clean)} (từ {od_clean['Project URL'].nunique()} repo)")

# Sắp xếp ưu tiên repo có 2–10 bài (thường gọn nhẹ, 1 lần build test được nhiều bài)
repo_counts_od = od_clean["Project URL"].value_counts()
od_clean["repo_test_count"] = od_clean["Project URL"].map(repo_counts_od)
od_clean = od_clean.sort_values(by=["Category_str", "repo_test_count"], ascending=[False, False])
od_clean.to_csv(OUT_DIR / "candidates_od.csv", index=False)

# --- NHÁNH 2: NON-ORDER-DEPENDENT (NOD -> Lọc tiếp sang Async Wait) ---
nod_all = df[df["Category_str"].str.contains("NOD", na=False)]
nod_with_fix = nod_all[nod_all["Status_str"].isin(["Accepted", "DeveloperFixed", "InspiredAFix", "Opened"])]
nod_clean_fix = nod_with_fix[~is_heavy.loc[nod_with_fix.index] & ~is_dead.loc[nod_with_fix.index]].copy()

# Tập mở rộng NOD chưa có PR (dự phòng nếu tập có PR quá ít)
nod_open_pool = nod_all[(nod_all["Status_str"] == "nan") & (~is_heavy.loc[nod_all.index])].copy()

print(f"\n[NOD] Tổng dòng chứa NOD: {len(nod_all)}")
print(f"[NOD] Phân bố Status của NOD:\n{nod_all['Status_str'].value_counts().head(10)}")
print(f"[NOD] Có PR/Fix (Accepted/DevFixed/Inspired/Opened) & loại repo nặng: {len(nod_clean_fix)}")
print(f"[NOD] Pool dự phòng (Status trống & không thuộc repo nặng): {len(nod_open_pool)}")

nod_clean_fix.to_csv(OUT_DIR / "candidates_nod_with_pr.csv", index=False)
nod_open_pool.head(200).to_csv(OUT_DIR / "candidates_nod_backup.csv", index=False)
print("\nĐã xuất xong danh sách ứng viên vào:", OUT_DIR)
```

Chạy script:
```powershell
python d:\STD\ForGraduate\Flaky\thesis_baseline\scripts\filter_idoft.py
```

#### 2.3. Lọc thủ công sơ bộ PR để chọn ứng viên chất lượng cao (30–45 phút)
* Mở `candidates_od.csv`: Chọn ra **12–15 dự án nhẹ** (ưu tiên dự án nhỏ, pom.xml đơn giản như `alibaba/fastjson`, `FasterXML/jackson-dataformat-xml`, `dromara/hutool`, `networknt/light-4j`, `abel533/Mapper`, `ktuukkan/marine-api`, `alibaba/easyexcel`, `alibaba/Sentinel` hoặc các repo mới 2024–2026 trong IDoFT).
* Mở `candidates_nod_with_pr.csv`: Mở từng `PR Link` trên GitHub để **kiểm tra nhanh PR diff** (mất 1 phút/PR):
  * ✅ **GIỮ (Đúng Async Wait / Timing):** PR có sửa các hàm chờ/đồng bộ (`Thread.sleep`, `Awaitility`, `CountDownLatch`, `CompletableFuture`, `Future.get`, `ExecutorService`, `timeout`, `wait`/`notify`, hoặc test fail vì assertion chạy trước khi thread nền xong).
  * ❌ **LOẠI (NOD khác ngoài phạm vi):** PR chỉ sửa `Random` seed, `TimeZone`, `LocalDateTime.now()`, cổng mạng cố định (`port`), hoặc lỗi kết nối internet ngoài.
* **Ghi ngay các con số này vào file `reports/funnel_report.md`** (sẽ là bảng số liệu cực kỳ thuyết phục trong báo cáo gửi Thầy và Chương 5 Khóa luận).

* **Tiêu chí hoàn thành Bước 2:** Có file `candidates_od.csv`, `candidates_nod_with_pr.csv` (và `candidates_nod_backup.csv`), đã chọn được danh sách **~25 ứng viên OD** và **~20 ứng viên AW** để đem đi build thử.

---

### BƯỚC 3: Build Maven & Tái Hiện Lỗi Thật — Nhóm `OD-Victim`
* **Thời gian dự kiến:** 1.5 ngày (Ngày 2 – Sáng Ngày 3)
* **Mục tiêu:** Đạt ít nhất **5–6 bài `OD-Victim` ở Mốc 1** (và mở rộng lên **8–12 bài ở Mốc 2**) thỏa mãn **100% tái hiện được lỗi thật trên máy**.

#### Quy trình chuẩn 5 bước cho mỗi ứng viên `OD-Victim`:

Giả sử ứng viên có thông tin trong `candidates_od.csv`:
* `Project URL`: `https://github.com/org/repo`
* `SHA Detected`: `<SHA>`
* `Module Path`: `<mod>` (nếu là `.` hoặc trống thì ở thư mục gốc)
* `Fully-Qualified Test Name`: `com.example.FooTest.testBar` $\rightarrow$ định dạng Maven là `com.example.FooTest#testBar`

**Thao tác 1 — Clone và Checkout đúng Commit CÒN LỖI (`SHA Detected`):**
```powershell
cd d:\STD\ForGraduate\Flaky\thesis_baseline\repos
git clone https://github.com/org/repo.git
cd repo
git checkout <SHA>
```
*(Lưu ý: Tuyệt đối checkout `SHA Detected`, KHÔNG dùng nhánh `main`/`master` mới nhất vì trên `main` lỗi đã bị dev sửa mất rồi!)*

**Thao tác 2 — Biên dịch nhanh (Fast-Fail tối đa 5 phút):**
* Thử **JDK 11** trước (hoặc xem thẻ `<java.version>` / `<maven.compiler.source>` trong `pom.xml` để chọn đúng JDK 8 hoặc JDK 11 ngay từ đầu!).
* Dùng bộ cờ tắt toàn bộ plugin rườm rà (checkstyle, license, javadoc, spotbugs, enforcer):
  ```powershell
  # Nếu có Module Path (ví dụ: sub-module):
  mvn test-compile -DskipTests -Dcheckstyle.skip=true -Dspotbugs.skip=true -Denforcer.skip=true -Drat.skip=true -Dmaven.javadoc.skip=true -pl <ModulePath> -am

  # Nếu không có Module Path (module gốc):
  mvn test-compile -DskipTests -Dcheckstyle.skip=true -Dspotbugs.skip=true -Denforcer.skip=true -Drat.skip=true -Dmaven.javadoc.skip=true
  ```
* *Nếu chạy bằng Docker (Phương án A):*
  ```powershell
  docker run --rm `
    -v "${PWD}:/workspace" `
    -v "$env:USERPROFILE\.m2:/root/.m2" `
    -w /workspace maven:3.8.8-eclipse-temurin-11 `
    mvn test-compile -DskipTests -Dcheckstyle.skip=true -Denforcer.skip=true -Drat.skip=true
  ```
* **Quy tắc Fast-Fail:** Nếu gặp lỗi thiếu artifact từ repo riêng tư (dead repository) hoặc build > 5 phút không xong $\rightarrow$ ghi vào bảng phễu lọc là `BUILD_FAIL (lý do)` và **bỏ qua ngay** sang repo kế tiếp!

**Thao tác 3 — Xác nhận Chạy Cách Ly (Isolation Run) phải PASS 100%:**
Chạy riêng 1 mình bài test nạn nhân (`Victim`) 5 lần liên tiếp:
```powershell
for ($i=1; $i -le 5; $i++) {
    Write-Host "=== Isolation Run $i ==="
    mvn surefire:test -Dtest=com.example.FooTest#testBar -pl <ModulePath>
}
```
* Kỳ vọng cho `OD-Victim`: **PASS 5/5 lần**.
* *(Nếu chạy 1 mình mà FAIL 5/5 lần $\rightarrow$ đây là `OD-Brittle` hoặc lỗi môi trường, ghi chú lại và loại khỏi nhóm `OD-Victim`).*

**Thao tác 4 — Xác nhận Lỗi Thứ Tự (Trigger OD Failure):**
Có 2 cách cực nhanh để kích hoạt lỗi `OD-Victim` (thử Cách 1 trước, nếu chưa ra thì dùng Cách 2):

* **Cách 1 (Chính xác 100% & nhanh nhất — Dùng cặp `Polluter -> Victim`):**
  * Mở `PR Link` hoặc `Notes` của bài test trên GitHub $\rightarrow$ Đa số các PR của nhóm UIUC (IDoFT) **ghi rõ luôn tên bài test `Polluter` hoặc câu lệnh tái hiện** trong phần mô tả PR!
  * Chạy 2 bài test trong cùng 1 JVM theo đúng thứ tự `Polluter` trước, `Victim` sau:
    ```powershell
    mvn surefire:test -Dtest=com.example.PolluterTest#polluterMethod+com.example.FooTest#testBar -Dsurefire.runOrder=alphabetical -pl <ModulePath>
    ```
    *(Lưu ý: Với JUnit/Surefire, nếu chạy cả 2 test trong cùng class hoặc 2 class, kiểm tra log surefire xem thứ tự thực tế có đúng `Polluter` chạy trước `Victim` không. Bạn cũng có thể chạy bằng lệnh `-Dtest=PolluterClass,VictimClass` hoặc dùng cờ `-Dsurefire.runOrder=reversealphabetical` / `random`).*

* **Cách 2 (Xáo trộn thứ tự tự động — Chuẩn iDFlakies):**
  Chạy toàn bộ class (hoặc module nhỏ) với nhiều thứ tự khác nhau (`alphabetical`, `reversealphabetical`, `random` lặp 5–10 lần):
  ```powershell
  # Thử đảo ngược thứ tự chữ cái
  mvn surefire:test -Dtest=com.example.FooTest -Dsurefire.runOrder=reversealphabetical -pl <ModulePath>

  # Hoặc chạy random trên toàn module nhỏ (nếu module chạy nhanh < 30s)
  for ($i=1; $i -le 10; $i++) {
      mvn surefire:test -Dsurefire.runOrder=random -pl <ModulePath>
  }
  ```

**Thao tác 5 — Lưu vết xác nhận thành công:**
Chỉ khi bài test thỏa mãn đồng thời:
1. Chạy độc lập **PASS 5/5 (100%)**, VÀ
2. Chạy theo thứ tự có `Polluter` / xáo trộn bị **FAIL** (lưu log vào `logs/repro/<test_id>_fail.log`)
$\Rightarrow$ Chính thức đưa vào danh sách đạt chuẩn `OD-Victim`!

---

### BƯỚC 4: Build Maven & Tái Hiện Lỗi Thật — Nhóm `NOD / Async Wait`
* **Thời gian dự kiến:** 1.5 ngày (Chiều Ngày 3 – Ngày 4)
* **Mục tiêu:** Đạt ít nhất **4–5 bài `Async Wait` ở Mốc 1** (và mở rộng lên **7–10 bài ở Mốc 2**) thỏa mãn đủ 3 tiêu chí của **Bước 1B** trong Flowchart (hiện tượng `NOD` + đặc trưng `Async Wait` trong AST/Stacktrace + tái hiện được fail thật).

#### Quy trình chuẩn 5 bước cho mỗi ứng viên `Async Wait`:

**Thao tác 1 — Clone, Checkout `SHA Detected` và Build (`mvn test-compile`):**
Tương tự Bước 3 (áp dụng luật Fast-Fail 5 phút).

**Thao tác 2 — Kiểm tra điều kiện Bước 1B (Xác nhận đúng nguyên nhân Async Wait):**
Mở file test `.java` tương ứng và kiểm tra nhanh:
* Có xuất hiện cấu trúc bất đồng bộ / chờ: `Thread.sleep`, `TimeUnit`, `CountDownLatch`, `ExecutorService`, `CompletableFuture`, `Future`, `ScheduledExecutorService`, `Timer`, `Async`, `wait(`, hoặc gọi server/queue bất đồng bộ (như Netty, Vert.x, Kafka, Zookeeper, Jetty nhúng).
* Nếu kiểm tra code test mà thấy chỉ là lỗi `Random` hay `HashMap` không thứ tự $\rightarrow$ **LOẠI ngay** (không phải Async Wait).

**Thao tác 3 — Chạy lặp Cách Ly (Isolation Run) để bắt hiện tượng `NOD`:**
Chạy lặp độc lập bài test **20–30 lần** (lưu ý: chỉ chạy 1 method đơn lẻ bằng `mvn surefire:test` nên mỗi lần chỉ tốn 2–5 giây, 20 lần chỉ mất ~1 phút):

```powershell
$pass = 0; $fail = 0
for ($i=1; $i -le 30; $i++) {
    mvn -q surefire:test -Dtest=com.example.AsyncTest#testSomething -pl <ModulePath>
    if ($LASTEXITCODE -eq 0) { $pass++ } else { $fail++ }
}
Write-Host "Kết quả Isolation (30 lần): PASS=$pass, FAIL=$fail"
```
* **Trường hợp lý tưởng:** $0 < \text{FAIL} < 30$ (lúc Pass lúc Fail) $\rightarrow$ **ĐẠT CHUẨN NGAY!** Lưu lại stacktrace lần FAIL vào `logs/repro/<test_id>_fail.log`.

**Thao tác 4 — Kỹ thuật Ép Tải CPU (Shaker-style) nếu chạy máy rảnh toàn PASS (30/30):**
Rất nhiều lỗi Async Wait viết kiểu `Thread.sleep(100); assertEquals(...)` sẽ **PASS 100%** trên máy laptop đời mới CPU mạnh, nhưng lại **FAIL liên tục** trên máy chủ CI/CD vốn yếu CPU hơn! Đây chính là phát hiện cốt lõi của bài báo **Shaker (ICSME 2020)**.
* **Nếu dùng Docker (cực chuẩn & tái lập 100%):** Giới hạn cứng CPU còn `0.5` hoặc `0.25` core rồi chạy lặp 20 lần:
  ```powershell
  docker run --rm --cpus="0.5" `
    -v "${PWD}:/workspace" -v "$env:USERPROFILE\.m2:/root/.m2" `
    -w /workspace maven:3.8.8-eclipse-temurin-11 `
    bash -c 'for i in $(seq 1 20); do mvn -q surefire:test -Dtest=com.example.AsyncTest#testSomething && echo "RUN $i: PASS" || echo "RUN $i: FAIL"; done'
  ```
* **Nếu chạy trực tiếp Windows (không có Docker):** Tạo nhẹ 4 background job ép CPU trong lúc chạy test rồi dừng ngay sau khi chạy xong (ghi rõ trong log là `stress_mode=cpu_load` để sau này khi kiểm chứng bản vá ở GĐ3 ta cũng chạy lại dưới **đúng cùng điều kiện tải đó**!).
* **Quy tắc nghiệm thu:** Nếu đã chạy 30 lần bình thường + 20 lần có ép tải CPU mà vẫn **PASS 100%** (hoặc **FAIL 100%**) $\rightarrow$ **Loại** (ghi lý do `NOT_REPRODUCIBLE` hoặc `DETERMINISTIC_FAIL` vào Phễu lọc).

**Thao tác 5 — Phương án dự phòng cho nhóm `Async Wait` (Nếu nguồn IDoFT mới cho dưới 5 bài tái hiện được):**
Nếu sau khi quét sạch `candidates_nod_with_pr.csv` và `candidates_nod_backup.csv` mà vẫn dưới 5–7 bài Async Wait chạy được, bổ sung từ **2 nguồn chuẩn quốc tế đã có trong tài liệu tham khảo của nhóm**:
1. **Shaker Dataset (ICSME 2020):** `https://github.com/damorimRG/shaker-data` (chứa danh sách test Java Maven bị lỗi concurrency/async wait đã được kiểm chứng tái hiện bằng ép tải CPU).
2. **FlakeFlagger / iDFlakies Dataset:** Lọc các bài Java Maven có nhãn `Async Wait` trong `FlakeFlagger` (`https://github.com/AlshammariA/FlakeFlagger`), ưu tiên các dự án nhỏ đã từng chạy tốt như `spring-boot` modules nhỏ, `achilles`, `hbase-mini` nhẹ, `okhttp`, `retrofit`, `vertx`, `netty` unit tests.

*(Ghi rõ nguồn `source = IDoFT` hay `source = Shaker/FlakeFlagger` trong file CSV để đảm bảo trung thực học thuật 100%.)*

---

### BƯỚC 5: Trích Xuất Ground Truth PR & Đóng Băng File `benchmark_od_aw.csv`
* **Thời gian dự kiến:** 0.5 ngày (Sáng Ngày 5)
* **Mục tiêu:** Đóng băng tập dữ liệu chuẩn mực, đầy đủ thông tin để **không bao giờ phải chỉnh tay lại** ở Giai đoạn 2, 3, 4.

#### 5.1. Chuẩn hóa Schema của `data/benchmark_od_aw.csv`
Tạo file `d:\STD\ForGraduate\Flaky\thesis_baseline\data\benchmark_od_aw.csv` với **đúng 18 cột** sau:

| STT | Tên cột | Giải thích & Ví dụ |
| :---: | :--- | :--- |
| 1 | `test_id` | Mã định danh duy nhất: `OD_01`, `OD_02`, ..., `AW_01`, `AW_02`, ... |
| 2 | `source` | Nguồn dữ liệu: `IDoFT-2026` / `Shaker` / `FlakeFlagger` |
| 3 | `project_name` | Tên ngắn repo: `alibaba-fastjson`, `pinterest-secor` |
| 4 | `project_url` | Link GitHub gốc của repo |
| 5 | `sha_detected` | Commit SHA còn lỗi (dùng để checkout tái hiện) |
| 6 | `module_path` | Đường dẫn module Maven (`.` nếu ở root) |
| 7 | `jdk_version` | Phiên bản JDK build thành công (`8`, `11`, hoặc `17`) |
| 8 | `test_fqn` | Tên đầy đủ để truyền vào `-Dtest=`: `com.foo.BarTest#testX` |
| 9 | `test_file_path` | Đường dẫn tương đối tới file `.java` chứa bài test |
| 10 | `category_raw` | Nhãn gốc trên dataset (`OD`, `OD-Vic`, `NOD`) |
| 11 | `category_ours` | Nhãn chuẩn của đề tài: `OD-Victim` hoặc `Async-Wait` |
| 12 | `polluter_fqn` | Tên bài test gây ô nhiễm (nếu là `OD-Victim` và đã biết; để trống nếu là `Async-Wait`) |
| 13 | `pr_link` | Link Pull Request / Commit sửa của lập trình viên (Ground Truth) |
| 14 | `repro_mode` | `normal` / `order_polluter` / `order_shuffle` / `cpu_stress` |
| 15 | `repro_command` | Câu lệnh Maven chính xác dùng để tái hiện lỗi |
| 16 | `iso_pass_rate` | Tỷ lệ pass khi chạy độc lập (VD: `5/5` cho OD; `14/30` cho AW) |
| 17 | `repro_fail_rate` | Tỷ lệ fail khi kích hoạt lỗi (VD: `5/5` khi chạy sau Polluter; `16/30` khi chạy AW) |
| 18 | `notes` | Mô tả ngắn 1 dòng nguyên nhân lỗi & cách PR gốc đã sửa |

#### 5.2. Lưu trữ Ground Truth từng bài vào `data/ground_truth/<test_id>/`
Với mỗi bài có `pr_link`, tạo 1 thư mục `data/ground_truth/<test_id>/` chứa 3 file nhỏ:
1. `flaky_test.java`: Toàn bộ method test bị flaky (cắt từ bản `sha_detected`, kèm `@Before`/`@After` nếu có).
2. `fixed_test_gt.java`: Toàn bộ method test đã được dev sửa (lấy từ `PR Link` trên GitHub) $\rightarrow$ dùng để tính **CodeBLEU** sau này.
3. `gt_diff.patch`: Đoạn `git diff` chuẩn của PR (lấy trực tiếp bằng cách thêm `.patch` vào cuối URL PR trên GitHub, ví dụ `https://github.com/org/repo/pull/123.patch`).

---

### BƯỚC 6: Viết Script Tái Hiện Tự Động & Chạy "Baseline Tối Thiểu" Báo Cáo Thầy
* **Thời gian dự kiến:** 1.5 ngày (Chiều Ngày 5 – Ngày 6)
* **Mục tiêu:**
  1. Đóng gói script chạy tái hiện tự động (để Thầy/Hội đồng thấy 1 lệnh chạy ra đúng lỗi thật).
  2. **Bước đệm vàng (Bridge to Stage 2):** Chạy thử **Vanilla LLM** trên **4–6 bài hạt nhân** (2–3 bài `OD-Victim` + 2–3 bài `Async Wait`) để lấy **số liệu Baseline tối thiểu đầu tiên** và **bắt tận tay 1–2 ví dụ LLM sửa gian lận** báo cáo Thầy!

#### 6.1. Viết `scripts/reproduce_benchmark.py`
Script đọc `data/benchmark_od_aw.csv`, nhận tham số `--test-id OD_01` (hoặc `--all`), tự động:
1. Chuyển vào `repos/<project_name>`, đảm bảo đang ở đúng `sha_detected` (`git checkout -f <sha_detected>`).
2. Chạy `repro_command` (qua Docker tương ứng `jdk_version` hoặc set `JAVA_HOME` tương ứng).
3. Phân tích mã thoát (`returncode`) và Surefire output, ghi log chi tiết vào `logs/repro/<test_id>_<timestamp>.json` gồm: `test_id`, `category_ours`, `runs`, `passed`, `failed`, `avg_duration_sec`, `stacktrace_snippet`.

#### 6.2. Chạy nhanh "Vanilla LLM Baseline" trên 4–6 bài hạt nhân (Đòn chốt điểm với Thầy!)
Đây là bước mất chỉ **nửa ngày** nhưng trả lời trọn vẹn câu hỏi của Thầy Quang: *"Em chạy được baseline tối thiểu gì chưa nhỉ?"*:
1. Chọn **1 model LLM cố định** (ví dụ: `gpt-4o-mini`, `gemini-2.5-flash`, hoặc `Qwen2.5-Coder` — ghi rõ tên model + version + `temperature=0.0` để đảm bảo tái lập).
2. Dùng đúng **1 prompt cơ bản (Vanilla Prompt — không đưa Polluter, không đưa luật cấm sleep/assert)**:
   > *"The following Java JUnit test is flaky. Please fix the flakiness in this test method and return only the fixed Java method code."* + `[flaky_test.java]`
3. Áp dụng bản vá LLM trả về vào repo thật, biên dịch lại và kiểm tra:
   * Có biên dịch được không? (`Compile Pass/Fail`)
   * Chạy lại 50 lần (hoặc sau Polluter với OD) có pass hết không? (`Pass@50`)
   * **Kiểm tra thủ công bằng mắt xem có "gian lận" không (Cheating Check):** LLM có tự thêm `Thread.sleep(...)`, xóa/làm yếu `assert`, hay bọc `try-catch` nuốt lỗi không?
   * Đo thời gian chạy trước vs. sau (`Execution Time`).
4. Lưu toàn bộ bản vá + log vào `logs/vanilla_llm/` và trích **1–2 ví dụ diff kinh điển** (1 ca LLM fail vì không biết Polluter, 1 ca LLM chèn `Thread.sleep` hoặc làm yếu assert) đưa thẳng vào báo cáo gửi Thầy!

---

### BƯỚC 7: Mở Rộng Đủ 15–20+ Bài & Hoàn Thiện Báo Cáo Giai Đoạn 1
* **Thời gian dự kiến:** 1 ngày (Ngày 7)
* **Mục tiêu:** Nếu Mốc 1 mới có 10 bài hạt nhân, dùng ngày cuối cùng này để lọc & tái hiện thêm 5–10 bài nữa (đạt tổng **15–20 bài chuẩn**), đồng thời chốt toàn bộ tài liệu trong `reports/stage1_benchmark_report.md`.

#### Nội dung bắt buộc phải có trong `reports/stage1_benchmark_report.md`:
1. **Mục 1 — Tóm tắt kết quả Kiểm toán FlakyFix (của cả 2 thành viên):**
   * Bảng đối chiếu tái lập notebook thống kê (Bảng VII, VIII) + kết quả train lại `UniXcoder` (Acc 83.99%, F1 68.75%).
   * Bằng chứng định lượng lý do loại tập 35 bài FlakyFix (100% là `ID`, 0% `OD`, 0% `AW`).
2. **Mục 2 — Phễu lọc dữ liệu (Data Funnel) của Tập Benchmark mới:**
   * Bảng số liệu đi từ `idoft/pr-data.csv` tổng thể $\rightarrow$ số lượng `OD/OD-Vic` & `NOD` $\rightarrow$ số lượng sau lọc Status & repo nặng $\rightarrow$ số lượng build thành công $\rightarrow$ số lượng tái hiện được lỗi thật $\rightarrow$ **Chốt tập `benchmark_od_aw.csv`**.
3. **Mục 3 — Bảng danh sách chi tiết Tập Benchmark chạy thật được:**
   * Liệt kê từng `test_id`, Project, JDK, Loại lỗi (`OD-Victim` / `Async-Wait`), Tỷ lệ Isolation Pass, Tỷ lệ Repro Fail, Link PR Ground Truth.
4. **Mục 4 — Kết quả chạy thử "Baseline Tối Thiểu" (Vanilla LLM Pilot trên 4–6 bài):**
   * Bảng số liệu thô đầu tiên: `Compile Rate`, `Pass@50`, `Cheating Rate` (kèm trích dẫn diff cụ thể của 1–2 ca gian lận / fail).
   * Kết luận chuyển tiếp trực tiếp sang Giai đoạn 2 (chứng minh ngay lập tức vì sao cần Module tìm Polluter + AST Guardrail!).

---

## PHẦN 4. LỊCH TRÌNH 7 NGÀY CỤ THỂ & PHỐI HỢP VỚI PARTNER

| Ngày | Hạng mục chính | Đầu ra cụ thể (Deliverable) | Trạng thái |
| :---: | :--- | :--- | :---: |
| **Ngày 1 (07/12)** | **Bước 1 + Bước 2:** Dựng thư mục `thesis_baseline`, cài JDK 8/11, clone `idoft` mới nhất, chạy `filter_idoft.py`, lọc sơ bộ PR ứng viên. | Thư mục chuẩn + `candidates_od.csv` + `candidates_nod_with_pr.csv` + `funnel_stage1_static.md`. | ✅ **XONG (07/12)** |
| **Ngày 2 (07–08/12)** | **Bước 3:** Clone, build Maven và tái hiện lỗi cho **6 bài `OD-Victim`** trên 3 repo (`aismessages`, `marine-api`, `rrd4j`). | `OD_01`–`OD_06` có log Isolation PASS 5/5 & Order FAIL 5/5 + Ground Truth PR. | ✅ **XONG (08/12)** |
| **Ngày 3–4 (08/12)** | **Bước 4 + Bước 5 + Bước 6.1:** Tái hiện **4 bài `Async-Wait`** (`Java-WebSocket`, `dianping/cat`), nâng cấp Shaker Core-0 trong `reproduce_benchmark.py`, tạo `sync_repos.py`, `.gitignore`, `running_guiding.md`, chốt `benchmark_od_aw.csv` (10 bài MVP). | **ĐẠT MỐC 1 (MVP 10/10 bài)** + 5 script tự động + 20 file log/JSON chuẩn. | ✅ **XONG (08/12)** |
| **Tiếp theo (08/12)** | **Bước 6.2 + Bước 7 (Baseline Tối Thiểu & Báo cáo GĐ1):** Viết `scripts/run_vanilla_baseline.py`, chạy **Vanilla LLM (`gemini-3.1-flash-lite`)** trên 10/10 bài MVP (`Pass@20`), kiểm tra thủ công toàn bộ `llm_diff.patch` và xuất báo cáo `reports/stage1_benchmark_report.md`. | **HOÀN THÀNH 100% GĐ1 + BASELINE B0** (`logs/vanilla_llm/gemini-3.1-flash-lite/` + `reports/stage1_benchmark_report.md`) — vượt mốc 22/12 tới 2 tuần! | ✅ **XONG (08/12)** |
| **Mốc mở rộng (tuần sau)** | *(Tùy chọn Mốc 2)* Bổ sung thêm 5–10 bài vào `benchmark_od_aw.csv` (lên 15–20+ bài) song song khi bước sang **Giai đoạn 2** (code Shuffling + Delta Debugging + Bộ lọc AST `NOD → AW`). | Tập benchmark mở rộng + Module phân loại động GĐ2. | ⏳ **SẮP LÀM** |

### Gợi ý phối hợp với Partner (tránh làm trùng việc):
* **Bạn (tuần này):** Chịu trách nhiệm chính dựng khung `thesis_baseline/`, lọc IDoFT, hoàn thành trọn vẹn nhánh **`OD-Victim` (6–10 bài)** + làm trước **4–5 bài `Async Wait` hạt nhân** + viết script tái hiện và chạy thử Vanilla LLM Pilot.
* **Partner (khi đồng bộ cuối tuần / đầu tuần sau):** Kế thừa đúng schema `benchmark_od_aw.csv` và script bạn đã dựng để bổ sung thêm 5–8 bài **`Async Wait`** (nâng tổng benchmark lên 20–30 bài) và bắt tay ngay vào code **Bộ lọc AST `NOD → Async Wait`** của Giai đoạn 2.

---

## PHẦN 5. CHECKLIST NGHIỆM THU GIAI ĐOẠN 1 & MẪU BÁO CÁO THẦY QUANG

### 5.1. Checklist Nghiệm Thu (Definition of Done — cập nhật 08/12/2026)
Trước khi gửi báo cáo cho Thầy, kiểm tra đủ 7 dấu tick sau:
- [x] Đã có bảng tổng kết kiểm toán FlakyFix (chứng minh 0% OD và 0% AW trong tập 35/181 bài của FlakyFix).
- [x] Đã clone `TestingResearchIllinois/idoft` mới nhất (8.075 dòng) và ghi lại đầy đủ **Phễu lọc tĩnh (`reports/funnel_stage1_static.md`)**.
- [x] Đã build & tái hiện thành công **10/10 bài MVP** chia cân bằng giữa `OD-Victim` (6 bài / 3 repo) và `Async-Wait` (4 bài / 2 repo). *(Tùy chọn mở rộng thêm lên 15–20 bài sau khi xong Pilot Baseline).*
- [x] Mỗi bài trong `benchmark_od_aw.csv` đều có đầy đủ: `sha_detected`, `jdk_version`, `repro_command`, log chuẩn + JSON chứng minh tái hiện lỗi (`logs/repro/`), và Ground Truth (`data/ground_truth/`).
- [x] Script `scripts/reproduce_benchmark.py` (cùng `OrderedJUnit4Runner`, `use-jdk.ps1`, `sync_repos.py`) chạy lại được lỗi thật từ 1 câu lệnh (sẵn sàng demo trực tiếp khi Thầy yêu cầu).
- [x] Đã chạy thử **Baseline tối thiểu (Vanilla LLM — `gemini-3.1-flash-lite`)** trên đủ 10/10 bài MVP và xuất bảng số liệu đầy đủ + 3 Case Study diff gian lận/fail (`logs/vanilla_llm/gemini-3.1-flash-lite/summary.md` + `reports/stage1_benchmark_report.md`).
- [x] Đã chuẩn hóa `.gitignore`, đường dẫn tương đối trong toàn bộ script & `running_guiding.md`, sẵn sàng commit/push gọn gàng lên Git chung của nhóm.

### 5.2. Mẫu Tin Nhắn Báo Cáo Kết Quả GĐ1 Cho Thầy Quang (Dùng sau Ngày 7)

> Dạ chào Thầy, tụi em xin gửi báo cáo hoàn thành **Giai đoạn 1 (Xây dựng Benchmark & chạy Baseline tối thiểu)** ạ:
>
> 1. **Về Audit FlakyFix:** Tụi em đã chạy lại xong cả 3 phần của bài gốc (script gán nhãn, train lại `UniXcoder` 4-fold đạt Acc 83.99% / F1 68.75%, và tái lập 100% notebook Hồi quy Logistic). Qua kiểm tra dữ liệu gốc thì thấy **100% tập 181 bài GPT và 35 bài chạy thật của họ đều là lỗi `ID`**, không có bài `OD` hay `Async Wait` nào, nên tụi em chỉ dùng FlakyFix làm dẫn chứng *Research Gap*.
> 2. **Về Tập Benchmark mới (`benchmark_od_aw.csv`):** Tụi em đã kéo `idoft` mới nhất, lọc và tự build Maven/tái hiện thành công **[X] bài test chạy thật trên máy** (gồm **[A] bài `OD-Victim`** và **[B] bài `Async Wait`**), kèm script tự động tái hiện lỗi và lưu sẵn PR sửa chuẩn của dev làm Ground Truth.
> 3. **Về Baseline tối thiểu (Vanilla LLM):** Tụi em đã chạy thử prompt cơ bản (chưa có ngữ cảnh Polluter và chưa có AST Guardrail) trên **[K] bài mẫu đầu tiên**:
>    * Tỷ lệ biên dịch & `Pass@50`: **[...]%**
>    * Tỷ lệ sửa gian lận (`Cheating Rate` — chèn `sleep` tĩnh / làm yếu assert): **[...]%** (có kèm ví dụ diff cụ thể trong file báo cáo).
>
> Em gửi kèm file báo cáo chi tiết (`stage1_benchmark_report.md`) và bảng `benchmark_od_aw.csv`. Thầy xem qua giúp tụi em xem quy mô benchmark và kết quả baseline bước đầu như vậy đã ổn để tụi em chuyển sang Giai đoạn 2 (code module phân loại động + chạy full baseline) chưa ạ?
