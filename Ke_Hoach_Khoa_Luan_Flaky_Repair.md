# KẾ HOẠCH TRIỂN KHAI KHÓA LUẬN: TỰ ĐỘNG SỬA FLAKY TEST BẰNG LLM VỚI RÀNG BUỘC NGỮ NGHĨA

> **Tên đề tài (đã chốt với GVHD):** *LLM-Guided Automated Repair of Flaky Tests with Semantic Constraints*  
> *(Tự động sửa Flaky Test bằng LLM với các ràng buộc ngữ nghĩa)*  
> **Cập nhật sau buổi trao đổi với Thầy Quang (28/11):** Đã bỏ hoàn toàn thuật ngữ sai "cây vi phân", sửa lại Flowchart tách bạch **Hiện tượng (`NOD`)** và **Nguyên nhân (`Async Wait`)**, và bổ sung lộ trình chạy **Baseline tối thiểu** sớm.  
> **Cập nhật tiến độ thực thi (08/12/2026):** ✅ Đã hoàn thành **100% Giai đoạn 1 MVP + Baseline tối thiểu B0 (`gemini-3.1-flash-lite`)** trên **10/10 bài benchmark chạy thật** (**6 `OD-Victim` + 4 `Async-Wait`** trên 5 dự án Java) — kết quả: `Compile 100%`, `Raw Pass@20 = 60%`, nhưng `OD xuyên class = 0/3 (0%)` và `Clean Success thực sự chỉ 2/10 (20%)` do lỗi gian lận xóa assert/fail & bơm timeout (`reports/stage1_benchmark_report.md`). Sẵn sàng báo cáo Thầy Quang và bước sang Giai đoạn 2!

---

## 1. MỤC TIÊU & PHẠM VI ĐỀ TÀI

* **Hai nhóm lỗi tập trung xử lý:**
  1. **Order Dependency (`OD`, trọng tâm là `OD-Victim`):** Test chạy một mình luôn PASS, nhưng chạy sau một bài test khác (`Polluter`) thì FAIL do ô nhiễm trạng thái dùng chung (biến `static`, DB, file cache...).
  2. **Asynchronous Wait (`AW`, nằm trong nhóm `NOD`):** Test chạy bất đồng bộ nhưng thiếu cơ chế chờ điều kiện hợp lý (dùng `sleep` cứng hoặc chưa đồng bộ xong đã `assert`).
* **Trọng tâm đóng góp của nhóm:**
  1. **Phân loại & định vị động dựa trên thực thi** (thay cho model AI nhỏ đoán tĩnh của FlakyFix) để thu ngữ cảnh sạch cho `OD` và `Async Wait`.
  2. **Ràng buộc ngữ nghĩa ở mức AST (AST Guardrail)** cho LLM nhằm kéo **Cheating Rate** (chèn `Thread.sleep` cứng, xóa/làm yếu `assert`, nuốt ngoại lệ) về thấp nhất có thể, ép refactor sang cơ chế polling động (`Awaitility` / `WebDriverWait`) và tự sinh code dọn dẹp (`@AfterEach`).
  3. **Kiểm chứng đa tầng:** Chạy lặp **50–100 lần** (kèm xáo trộn thứ tự) + **Mutation Testing (PITest)** để chứng minh bản vá vừa triệt tiêu flakiness vừa bảo toàn năng lực bắt bug thật (*Test Integrity*).

---

## 2. HIỆN TRẠNG BASELINE FLAKYFIX (ĐÃ KIỂM TOÁN XONG)

* **Những phần đã chạy trên máy:**
  * Chạy xong `Automated_labelling_tool.py` trên 562 bài từ `IdoFT_dataset_filtered.csv`.
  * Train lại mô hình phân loại nhỏ `UniXcoder (FNN)` 4-fold trên `change_assertion.csv`: đạt **Accuracy 83.99%**, **Precision 87.61%**, **Recall 56.57%**, **F1 68.75%**.
  * Chạy lại notebook `Logestic_Regression_FlakyFix.ipynb` tái lập kết quả thống kê của bài báo.
* **Lý do KHÔNG dùng 35 bài của FlakyFix làm benchmark chính cho đề tài:**
  * Kiểm toán trực tiếp trên gói dữ liệu gốc của FlakyFix cho thấy:
    * Tập 562 bài train: **0 bài `NOD` (Async Wait)**, chỉ có **17 bài `OD` (3%)**, nhãn Timeout chỉ có 2 mẫu nên bị tác giả loại khỏi train.
    * Tập **181 bài gọi GPT-3.5 (RQ3)** và **35 bài chạy thật**: **100% là loại `ID` (Implementation-Dependent)** — hoàn toàn **0 bài Async Wait và 0 bài Order Dependency**.
  * $\Rightarrow$ Phần FlakyFix chỉ dùng để tham khảo & dẫn chứng khoảng trống nghiên cứu (*Research Gap*). Baseline đối chứng trực tiếp của nhóm sẽ là **Vanilla LLM (không có phân loại động chuyên sâu & không có AST Guardrail)** chạy trên **cùng tập benchmark OD + Async Wait mới** của nhóm.

---

## 3. FLOWCHART QUY TRÌNH PHÁT HIỆN, PHÂN LOẠI & SỬA LỖI (BẢN ĐÃ SỬA CHUẨN)

> **Điểm sửa quan trọng theo góp ý của Thầy:**
> * Dùng đúng thuật ngữ chuẩn từ **iDFlakies (IEEE ICST 2019)** và **iFixFlakies (ACM ESEC/FSE 2019)** (bỏ hoàn toàn từ "cây vi phân").
> * **Tách rõ Hiện tượng và Nguyên nhân ở nhánh chạy độc lập:** Chạy cách ly lúc pass lúc fail chỉ kết luận ở mức **hiện tượng là `NOD`** (*Non-Order-Dependent*), sau đó phải đi qua **bước chẩn đoán nguyên nhân gốc** (AST + Stacktrace + kiểm chứng độ nhạy thời gian) mới được phân vào `Async Wait`; các ca `NOD` khác (`Randomness`, `Time`, `Network`...) sẽ được lọc ra ngoài phạm vi.

```mermaid
flowchart TD
    Start(["Bài test T bị Fail / Nghi ngờ Flaky"]) --> Step1["BƯỚC 1: Chạy Cách Ly (Isolation Run)<br/>Chạy riêng 1 mình T trong JVM/process sạch N lần<br/>(theo cơ chế iDFlakies)"]

    Step1 -->|"Fail 100% mọi lần"| DetFail["Bug thật (Deterministic)<br/>(hoặc OD-Brittle — ngoài phạm vi ưu tiên)"]
    Step1 -->|"Lúc Pass lúc Fail"| SymNOD["Xác nhận HIỆN TƯỢNG:<br/>Non-Order-Dependent (NOD)<br/>(Chưa kết luận ngay là Async Wait)"]
    Step1 -->|"Pass 100% mọi lần"| Step2["BƯỚC 2: Chạy Xáo Trộn Thứ Tự (Shuffling Run)<br/>Chạy T chung với các test khác theo K thứ tự ngẫu nhiên<br/>(theo cơ chế iDFlakies / NonDex)"]

    SymNOD --> FilterAW{"BƯỚC 1B: Chẩn đoán nguyên nhân gốc<br/>(Lọc NOD → Async Wait)<br/>1. AST: Có cấu trúc async/wait (sleep, Future, Latch, WebDriver...)?<br/>2. Log/Stacktrace: Có lỗi timeout / timing / trạng thái chưa kịp cập nhật?<br/>3. Độ nhạy thời gian: Tỷ lệ fail tăng khi gây nhiễu/ép tải CPU (Shaker)?"}

    FilterAW -->|"Không thỏa"| OtherNOD["NOD khác (Randomness / Time / Network...)<br/>→ Ngoài phạm vi xử lý"]
    FilterAW -->|"Thỏa điều kiện"| ClassAW["Xác nhận NGUYÊN NHÂN:<br/>ASYNCHRONOUS WAIT (AW)"]
    ClassAW --> CtxAW["Trích xuất ngữ cảnh AW:<br/>Code của T + Stacktrace + Vị trí lệnh chờ/bất đồng bộ"]

    Step2 -->|"Pass 100% mọi thứ tự"| Stable["Ổn định / Không tái hiện được"]
    Step2 -->|"Fail ở ít nhất 1 thứ tự"| ClassOD["Xác nhận NGUYÊN NHÂN:<br/>ORDER DEPENDENCY (OD-Victim)"]

    ClassOD --> DD["BƯỚC 3: Delta Debugging (theo iFixFlakies)<br/>Tìm kiếm nhị phân trên chuỗi test chạy trước T<br/>→ Tìm đúng bài test Polluter P gây lỗi cho Victim T"]
    DD --> CtxOD["Trích xuất ngữ cảnh OD:<br/>Code Victim T + Code Polluter P + Stacktrace"]

    CtxAW --> LLM["BƯỚC 4: LLM Sinh Bản Vá<br/>(Prompt chuyên biệt theo loại lỗi)"]
    CtxOD --> LLM

    LLM --> Guard{"BƯỚC 5: AST Guardrail<br/>- Không chèn hard sleep?<br/>- Bảo toàn assert gốc?<br/>- Không try-catch nuốt lỗi?"}
    Guard -->|"Vi phạm (tối đa 3 vòng)"| LLM
    Guard -->|"Hợp lệ"| Verify["BƯỚC 6: Kiểm Chứng Đa Tầng<br/>1. Chạy lặp 50–100 lần + xáo trộn (0% Flaky & Execution Time)<br/>2. Mutation Testing bằng PITest (Bảo toàn Mutation Score)"]

    Verify -->|"Pass 100% & Giữ Mutation Score"| Done(["Xuất bản vá đạt chuẩn / Đề xuất PR"])
    Verify -->|"Fail / Tụt Mutation Score"| Retry{"Còn lượt thử?"}
    Retry -->|"Có"| LLM
    Retry -->|"Hết lượt"| Failed(["Ghi nhận chưa sửa được"])
```

---

## 4. LỘ TRÌNH THỰC HIỆN (4 GIAI ĐOẠN) & CHIA VIỆC CHO 2 NGƯỜI

> **Nguyên tắc:** Làm cuốn chiếu để **có ngay Baseline tối thiểu chạy thật được báo cáo Thầy sớm nhất** (trả lời câu *"Em chạy được baseline tối thiểu gì chưa nhỉ?"*), sau đó mới nâng cấp dần AST Guardrail và Mutation Testing.

### Giai đoạn 1: Dựng Benchmark chuẩn & Tái hiện lỗi thật *(✅ ĐÃ ĐẠT MỐC 1 MVP: 10/10 bài chạy thật — 08/12/2026)*
* **Nguồn dữ liệu (✅ Đã xong):** Đã kéo bản mới nhất từ repo sống của UIUC (`TestingResearchIllinois/idoft`, **8.075 dòng** trong `pr-data.csv`) và viết script tự động lọc [`scripts/filter_idoft.py`](thesis_baseline/scripts/filter_idoft.py) xuất báo cáo phễu lọc tĩnh (`267` ứng viên `OD/OD-Vic` trên 40 repo nhẹ; `61` ứng viên `NOD` có PR/Fix trên 14 repo nhẹ).
* **Lọc & Tái hiện Benchmark (✅ Đạt 10/10 bài MVP trên 5 dự án Java):**
  * **6 bài `OD-Victim`:** `tbsalling/aismessages` (`OD_01`–`02`, intra-class static `Mockery`), `ktuukkan/marine-api` (`OD_03`–`04`, cross-class Singleton `SentenceFactory`), `rrd4j/rrd4j` (`OD_05` `System.setProperty`, `OD_06` cross-class `RrdBackendFactory` — PR fix **12/2025**).
  * **4 bài `Async-Wait`:** `TooTallNate/Java-WebSocket` (`AW_01` **PR #1518 merge 05/12/2026**, `AW_02` `Thread.sleep` + zombie threads — tái hiện bằng kỹ thuật ép tải Core-0 kiểu **Shaker**), `dianping/cat` (`AW_03`–`04`, 100-thread `pool.awaitTermination(2000ms)`).
* **Đầu ra Giai đoạn 1 đã hoàn thiện tại `thesis_baseline/`:**
  * ✅ [`data/benchmark_od_aw.csv`](thesis_baseline/data/benchmark_od_aw.csv) (10 bài MVP) + Ground Truth (`data/ground_truth/`) + 20 file log/JSON tái hiện chuẩn (`logs/repro/`).
  * ✅ Bộ 5 công cụ tự động: `use-jdk.ps1`, `filter_idoft.py`, `OrderedJUnit4Runner.java`, `reproduce_benchmark.py` (tích hợp Shaker Core-0), `sync_repos.py`, cùng `.gitignore` và tài liệu [`running_guiding.md`](thesis_baseline/running_guiding.md).
  * ⏳ *Còn lại (Mốc 2 mở rộng tùy chọn):* Bổ sung thêm 5–10 bài nữa (lên 15–20+ bài) sau khi chạy xong Pilot Baseline tối thiểu báo cáo Thầy.

### Giai đoạn 2: Chạy Baseline tối thiểu & Module Phân loại động
* **Phần A — Hoàn thiện Module Phát hiện & Phân loại động (Bước 1 → Bước 3 trong Flowchart):**
  * Viết runner thực thi cách ly (Isolation Run), bộ lọc `NOD → Async Wait` (AST check + phân tích stacktrace + tùy chọn ép tải CPU), bộ chạy xáo trộn thứ tự (Shuffling Run), và thuật toán **Delta Debugging** tìm `Polluter` cho nhánh `OD-Victim`.
  * Kiểm chứng độ chính xác phân loại của module này trên tập 15–30 bài benchmark (so với Ground Truth của IDoFT).
* **Phần B — Chạy Baseline tối thiểu (Vanilla LLM — không ràng buộc):**
  * Đưa chính 15–30 bài benchmark đó vào **LLM với prompt cơ bản** (không có ngữ cảnh Polluter, không có AST Guardrail) để lấy bảng số liệu **Baseline tối thiểu** đầu tiên: `Repair Success Rate (Pass@50)`, `Cheating Rate`, `Execution Time`, `CodeBLEU`, `Mutation Score`.
* **Đầu ra Giai đoạn 2:** Có ngay số liệu chạy thật đầu tiên để báo cáo Thầy!

### Giai đoạn 3: Xây dựng Đóng góp cốt lõi (AST Guardrail + Vòng lặp Repair + PITest)
* **AST Guardrail (Ràng buộc ngữ nghĩa):** Dùng `tree-sitter-java` (hoặc JavaParser) phân tích bản vá LLM sinh ra:
  * Cấm thêm mới `Thread.sleep`, `TimeUnit.*.sleep`.
  * Đếm & so sánh các câu lệnh `assert*` (cấm xóa bớt hoặc đổi sang assert yếu hơn như `assertNotNull`/`assertTrue(true)`).
  * Cấm bọc `try-catch` rỗng để nuốt exception.
  * Nếu vi phạm $\rightarrow$ trả thông báo lỗi cụ thể vào prompt yêu cầu LLM sửa lại (tối đa 3 vòng).
* **Kiểm chứng động & Mutation Testing:**
  * Biên dịch 1 lần (`mvn test-compile`), chạy lặp test đơn lẻ 50 lần (`mvn surefire:test -Dtest=Class#method`) + xáo trộn thứ tự.
  * Chạy **PITest có khoanh vùng** (`-DtargetTests=... -DtargetClasses=...`) đo `Mutation Score` trước và sau khi sửa.

### Giai đoạn 4: Thực nghiệm đối chứng, Đóng gói & Viết báo cáo
* Chạy full pipeline đề xuất trên đúng 15–30 bài benchmark (dùng **cùng 1 model LLM** với Baseline ở Giai đoạn 2 để so sánh công bằng).
* Tổng hợp bảng kết quả đối chứng & phân tích các ca thành công / thất bại.
* Đóng gói thành **CLI Tool** (và demo 1 **GitHub Action** kích hoạt khi test fail) để trình diễn trước Hội đồng.

---

### Gợi ý chia việc song song cho 2 bạn

| Công việc | **Bạn A (Focus: Thực thi động & Benchmark)** | **Bạn B (Focus: Phân tích mã, LLM & Đánh giá)** |
| :--- | :--- | :--- |
| **Giai đoạn 1** | Clone `idoft` mới nhất, lọc & test build Maven/Docker cho **nhóm `OD-Victim`** (10–15 bài). | Lọc & test build Maven/Docker cho **nhóm `NOD / Async Wait`** (10–15 bài) + lưu Ground Truth PR. |
| **Giai đoạn 2** | Code **Isolation Run + Shuffling Run + Delta Debugging** (tìm `Polluter`). | Code **Bộ lọc `NOD → Async Wait`** (AST async check + parser stacktrace + CPU stress) & chạy **Vanilla LLM Baseline**. |
| **Giai đoạn 3** | Tích hợp **Runner kiểm chứng 50 lần** + đo **Execution Time** + chạy **PITest Mutation Score**. | Code **Prompt chuyên biệt** (AW/OD) + **AST Guardrail** (cấm sleep, bảo toàn assert, feedback loop). |
| **Giai đoạn 4** | Ghép thành CLI / GitHub Action demo + chạy thực nghiệm tổng hợp. | Tính **CodeBLEU**, **Cheating Rate**, kiểm định thống kê & vẽ bảng/biểu đồ báo cáo. |

---

## 5. BỘ ĐỘ ĐO ĐÁNH GIÁ ĐỐI CHỨNG (ĐÃ CHỐT VỚI THẦY)

| Độ đo | Cách đo cụ thể | Baseline: Vanilla LLM | Proposed: Phân loại động + AST Guardrail |
| :--- | :--- | :---: | :---: |
| **1. Repair Success Rate (`Pass@50`)** | % số bài biên dịch được và pass **50/50 lần** (kèm xáo trộn thứ tự nếu là OD) | *(Đo ở GĐ 2)* | *(Đo ở GĐ 4)* |
| **2. Cheating Rate (%)** | % bản vá dính lỗi đối phó: thêm `sleep` cứng, xóa/làm yếu `assert`, nuốt exception | *(Đo ở GĐ 2)* | *(Mục tiêu $\approx 0\%$)* |
| **3. Mutation Score (%)** | Điểm PITest trên class mục tiêu trước vs. sau khi vá (đo *Test Integrity*) | *(Đo ở GĐ 2)* | *(Mục tiêu $\ge$ gốc)* |
| **4. CodeBLEU (%)** | Độ tương đồng cấu trúc/ngữ nghĩa với PR chuẩn của dev trên GitHub | *(Đo ở GĐ 2)* | *(Đo ở GĐ 4)* |
| **5. Execution Time (s)** | Thời gian chạy trung bình của bài test sau khi vá so với bản gốc | *(Đo ở GĐ 2)* | *(Không bị phình to)* |

---

## 6. TÀI LIỆU THAM KHẢO CHUẨN (ĐÃ XÁC MINH)

1. **FlakyFix (IEEE TSE 2024):** S. Fatima, H. Hemmati, L. C. Briand — *FlakyFix: Using Large Language Models for Predicting Flaky Test Fix Categories and Test Code Repair*.
2. **iDFlakies (IEEE ICST 2019):** W. Lam, R. Oei, A. Shi, D. Marinov, T. Xie — *iDFlakies: A Framework for Detecting and Partially Classifying Flaky Tests*.
3. **iFixFlakies (ACM ESEC/FSE 2019):** A. Shi, W. Lam, R. Oei, T. Xie, D. Marinov — *iFixFlakies: A Framework for Automatically Fixing Order-Dependent Flaky Tests*.
4. **Shaker (IEEE ICSME 2020):** D. Silva, L. Teixeira, M. d'Amorim — *Shake It! Detecting Flaky Tests Caused by Concurrency with Shaker*.
5. **Luo et al. (ACM FSE 2014):** Q. Luo, F. Hariri, L. Eloussi, D. Marinov — *An Empirical Analysis of Flaky Tests*.
6. **TRaf (arXiv / ICSE 2023):** Y. Pei, J. Sohn, S. Habchi, M. Papadakis — *TRaf: Time-based Repair for Asynchronous Wait Flaky Tests in Web Testing*.
7. **FlakyGuard (ASE 2025):** *FlakyGuard: Automatically Fixing Flaky Tests at Industry Scale* (file PDF có sẵn trong workspace).
8. **NIODebugger (ICSE 2025):** Gỡ lỗi bài test không bất biến trạng thái (Non-Idempotent-Outcome).
