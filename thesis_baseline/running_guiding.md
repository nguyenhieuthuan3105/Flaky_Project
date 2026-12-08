# HƯỚNG DẪN SỬ DỤNG HỆ THỐNG & QUY TRÌNH THỰC THI BENCHMARK FLAKY TEST

> **Vị trí tài liệu:** `running_guiding.md` (đặt tại thư mục gốc `thesis_baseline/`)  
> **Quy ước đường dẫn:** Mọi đường dẫn tương đối trong tài liệu này đều được tính từ thư mục gốc `thesis_baseline/`. Khi thực thi lệnh PowerShell, mở terminal tại `thesis_baseline/` (ký hiệu là `<ROOT>`).  
> **Phạm vi:** Hướng dẫn chi tiết từng tham số câu lệnh, cách sử dụng các công cụ hỗ trợ trong [`scripts/`](scripts/), và toàn bộ luồng thực thi từ A $\rightarrow$ Z: lọc IDoFT, nhận diện repo nặng/nhẹ, clone đúng commit, cấu hình JDK, xác định test cần chạy, cách chạy bằng Terminal lẫn IDE (IntelliJ IDEA / VS Code), và vị trí tra cứu mã nguồn test + Ground Truth.

---

## MỤC LỤC

1. [Tổng quan Flow làm việc (End-to-End Pipeline)](#1-tổng-quan-flow-làm-việc-end-to-end-pipeline)
2. [Giải thích chi tiết từng tham số trong các câu lệnh](#2-giải-thích-chi-tiết-từng-tham-số-trong-các-câu-lệnh)
3. [Hướng dẫn sử dụng toàn bộ công cụ hỗ trợ trong `scripts/`](#3-hướng-dẫn-sử-dụng-toàn-bộ-công-cụ-hỗ-trợ-trong-scripts)
4. [Khâu 1 — Lọc từ IDoFT & Xác định đúng 2 loại lỗi (`OD-Victim` và `Async Wait`)](#4-khâu-1--lọc-từ-idoft--xác-định-đúng-2-loại-lỗi-od-victim-và-async-wait)
5. [Khâu 2 — Dựa vào đâu để biết Repo NẶNG hay NHẸ?](#5-khâu-2--dựa-vào-đâu-để-biết-repo-nặng-hay-nhẹ)
6. [Khâu 3 — Clone chính xác Repo & Checkout đúng phiên bản CÒN LỖI](#6-khâu-3--clone-chính-xác-repo--checkout-đúng-phiên-bản-còn-lỗi)
7. [Khâu 4 — Setup môi trường (Chọn đúng JDK 8 / 11 / 17 / 21 cho từng Repo)](#7-khâu-4--setup-môi-trường-chọn-đúng-jdk-8--11--17--21-cho-từng-repo)
8. [Khâu 5 — Xác định chính xác Test cần chạy & Test chạy cùng khi xáo thứ tự](#8-khâu-5--xác-định-chính-xác-test-cần-chạy--test-chạy-cùng-khi-xáo-thứ-tự)
9. [Khâu 6 — Cách chạy Test bằng Terminal (PowerShell) và bằng IDE (IntelliJ IDEA / VS Code)](#9-khâu-6--cách-chạy-test-bằng-terminal-powershell-và-bằng-ide-intellij-idea--vs-code)
10. [Khâu 7 — Xem trực tiếp Test Code & Bản vá chuẩn (Ground Truth) ở đâu?](#10-khâu-7--xem-trực-tiếp-test-code--bản-vá-chuẩn-ground-truth-ở-đâu)

---

## 1. Tổng quan Flow làm việc (End-to-End Pipeline)

```text
[1] Kho gốc IDoFT (data/raw/idoft/pr-data.csv — 8.075 dòng)
        │
        ▼  Chạy: python scripts/filter_idoft.py
[2] Danh sách ứng viên đã lọc sơ bộ + Báo cáo phễu lọc tĩnh
        ├── data/candidates/candidates_od.csv           (267 bài / 40 repo nhẹ)
        ├── data/candidates/candidates_nod_with_pr.csv  (61 bài / 14 repo nhẹ)
        └── reports/funnel_stage1_static.md
        │
        ▼  Chọn repo nhẹ -> git clone -> git checkout <SHA Detected>
[3] Mã nguồn repo ở thời điểm CÒN LỖI (repos/<ten_repo>/)
        │
        ▼  Đọc pom.xml -> . .\scripts\use-jdk.ps1 <8|11|17> -> mvn test-compile
[4] Biên dịch ra bytecode (target/classes + target/test-classes) & tải JAR vào ~/.m2
        │
        ▼  Kiểm chứng chạy thật
[5] Thực thi & Tái hiện lỗi:
        ├── Nhánh OD-Victim : Chạy Isolation (PASS 100%) + OrderedJUnit4Runner (Polluter -> Victim: FAIL)
        └── Nhánh Async Wait: Chạy lặp 20–30 lần độc lập / ép tải CPU (lúc PASS lúc FAIL)
        │
        ▼  Đạt chuẩn -> Lưu kết quả
[6] Đầu ra đóng băng:
        ├── logs/repro/<test_id>_fail.log          (Bằng chứng log lỗi thật)
        ├── data/ground_truth/<test_id>/           (flaky_test.java, fixed_test_gt.java, gt_diff.patch)
        └── data/benchmark_od_aw.csv               (Bảng chuẩn dùng cho Giai đoạn 2, 3, 4)
```

---

## 2. Giải thích chi tiết từng tham số trong các câu lệnh

### 2.1. Lệnh chuyển đổi phiên bản JDK
```powershell
. .\scripts\use-jdk.ps1 8
```
| Thành phần | Ý nghĩa chi tiết |
| :--- | :--- |
| `. ` *(dấu chấm + khoảng trắng ở đầu)* | Kỹ thuật **Dot-Sourcing** trong PowerShell. Nếu bỏ dấu chấm (chỉ gõ `.\scripts\use-jdk.ps1 8`), script chạy trong một scope con rồi biến `$env:JAVA_HOME` tự biến mất khi script kết thúc. Có dấu `. ` ở đầu sẽ **giữ lại biến môi trường `JAVA_HOME` và `Path`** cho toàn bộ cửa sổ PowerShell hiện tại. |
| `.\scripts\use-jdk.ps1` | Đường dẫn tương đối tới script đổi JDK (chạy từ thư mục gốc `thesis_baseline/`). |
| `8` | Tham số `-Version` truyền vào script (chấp nhận `"8"`, `"11"`, `"17"`, `"21"`). Script tự tìm thư mục `jdk-8.*` trong `C:\Program Files\Eclipse Adoptium\`. |

---

### 2.2. Lệnh biên dịch dự án Maven
```powershell
mvn test-compile -DskipTests "-Dcheckstyle.skip=true" "-Denforcer.skip=true" "-Dmaven.javadoc.skip=true"
```
| Tham số | Ý nghĩa chi tiết |
| :--- | :--- |
| `mvn` | Gọi công cụ build Apache Maven (yêu cầu đã cài Maven trong `PATH`). |
| `test-compile` | **Lifecycle phase** yêu cầu Maven biên dịch cả **mã nguồn chính** (`src/main/java` $\rightarrow$ `target/classes`) lẫn **mã nguồn kiểm thử** (`src/test/java` $\rightarrow$ `target/test-classes`), đồng thời tải toàn bộ thư viện phụ thuộc (JAR) vào cache `$env:USERPROFILE\.m2\repository`, nhưng **chưa chạy test**. |
| `-DskipTests` | Bỏ qua bước chạy test (khi dùng phase `test` hoặc `install`). Không có dấu chấm nên không bắt buộc ngoặc kép. |
| `"-Dcheckstyle.skip=true"` | Tắt plugin kiểm tra định dạng code (Checkstyle) — tránh trường hợp dự án cũ báo lỗi format khoảng trắng làm dừng build. |
| `"-Denforcer.skip=true"` | Tắt plugin ép phiên bản Maven/JDK cứng (Maven Enforcer) — nhiều repo 2019–2021 cấm Maven 3.9 dù code vẫn biên dịch bình thường. |
| `"-Dmaven.javadoc.skip=true"` | Tắt bước sinh tài liệu Javadoc (vốn hay lỗi cú pháp HTML trên JDK mới và tốn thời gian). |
| `"-Dspotbugs.skip=true"` / `"-Drat.skip=true"` | *(Dùng thêm khi gặp repo Apache)* Tắt kiểm tra lỗi tĩnh SpotBugs và kiểm tra header bản quyền Apache RAT. |
| `-pl <ModulePath> -am` | *(Dùng khi repo có nhiều module, tức cột `Module Path` khác `.`)*: `-pl` (`--projects`) chỉ build riêng module đó; `-am` (`--also-make`) tự động build thêm các module nội bộ mà module đó phụ thuộc, bỏ qua các module không liên quan khác. |
| **Tại sao phải bọc `"..."` quanh `-Dfoo.bar=baz`?** | **Đặc thù của Windows PowerShell:** PowerShell thấy dấu chấm (`.`) sau `-D...` sẽ tự tách thành 2 đối số (`-Dcheckstyle` và `.skip=true`), làm Maven báo lỗi `Unknown lifecycle phase ".skip=true"`. Bọc ngoặc kép `"..."` giúp PowerShell truyền nguyên chuỗi xuống Maven. |

---

### 2.3. Lệnh chạy 1 bài test lẻ bằng Maven Surefire
```powershell
mvn -q surefire:test "-Dtest=dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest#canHandleFragmentedMessageReceived"
```
| Tham số | Ý nghĩa chi tiết |
| :--- | :--- |
| `-q` | **Quiet mode** — ẩn các dòng log `[INFO]` dài dòng, chỉ in lỗi nếu fail. *(Bỏ `-q` nếu cần xem đầy đủ log chạy).* |
| `-o` | *(Tùy chọn)* **Offline mode** — bắt Maven chỉ dùng JAR đã có sẵn trong `.m2`, không kết nối internet (chạy nhanh hơn 1–2 giây sau khi đã compile xong). |
| `surefire:test` | Gọi thẳng mục tiêu `test` của plugin **Maven Surefire** mà **không chạy lại các phase `compile`/`test-compile`**, giúp chạy test nhanh (~2–3 giây/lần). *(Điều kiện: phải chạy `mvn test-compile` trước đó ít nhất 1 lần).* |
| `"-Dtest=Class#method"` | Chỉ định đích danh **1 bài test duy nhất** theo cú pháp `ten.package.TenClass#tenHamTest`. Lưu ý: **trong CSV IDoFT phân tách class và method bằng dấu chấm (`.`), còn khi truyền vào Maven phải đổi dấu chấm cuối thành dấu thăng (`#`)**. |
| `"-Dsurefire.runOrder=random"` | *(Hoặc `reversealphabetical`)* Yêu cầu Surefire xáo trộn thứ tự chạy các class/test để thử kích hoạt lỗi phụ thuộc thứ tự. |

---

### 2.4. Lệnh gom Classpath & chạy `OrderedJUnit4Runner`
Xét khối lệnh minh họa khi chạy tái hiện lỗi `OD_01` trên `aismessages` (chạy từ thư mục gốc `thesis_baseline/`):

```powershell
$jars = Get-ChildItem "$env:USERPROFILE\.m2\repository" -Recurse -Filter "*.jar" | Where-Object { $_.FullName -match "junit|hamcrest|jmock|objenesis|cglib|asm" } | Select-Object -ExpandProperty FullName
$cp = "repos\aismessages\target\test-classes;repos\aismessages\target\classes;scripts;" + ($jars -join ";")

java -cp $cp OrderedJUnit4Runner dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest#canFlushEmpty dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest#canHandleFragmentedMessageReceived
```

#### Giải thích từng thành phần:

1. **Dòng 1 — Tìm đường dẫn các file thư viện `.jar`:**
   * `$jars = ...` : Khai báo biến PowerShell chứa danh sách đường dẫn file `.jar`.
   * `Get-ChildItem "$env:USERPROFILE\.m2\repository" -Recurse -Filter "*.jar"` : Quét đệ quy (`-Recurse`) toàn bộ thư mục cache Maven của user hiện tại (`%USERPROFILE%\.m2\repository`), chỉ lấy file đuôi `.jar`.
   * `| Where-Object { $_.FullName -match "junit|hamcrest|jmock|objenesis|cglib|asm" }` : Lọc giữ lại các file `.jar` có đường dẫn khớp tên thư viện mà dự án cần (ví dụ JUnit, Hamcrest, JMock, Objenesis, CGLIB, ASM). *(Lưu ý: Cách lọc regex này chỉ nên dùng khi test nhanh offline; với mọi repo mới nhiều thư viện, nên dùng **Cách chuẩn bằng Maven `dependency:build-classpath`** ở Mục 9.1B để Maven tự xuất chính xác 100% thư viện từ `pom.xml`).*
   * `| Select-Object -ExpandProperty FullName` : Trích ra chuỗi đường dẫn đầy đủ thay vì đối tượng FileInfo của PowerShell.

2. **Dòng 2 — Ghép thành chuỗi Classpath (`$cp`):**
   * `repos\aismessages\target\test-classes` : Thư mục chứa file `.class` của **mã test** sau khi `mvn test-compile`.
   * `repos\aismessages\target\classes` : Thư mục chứa file `.class` của **mã nguồn chính**.
   * `scripts` : Thư mục chứa file `OrderedJUnit4Runner.class`.
   * `($jars -join ";")` : Nối toàn bộ đường dẫn `.jar` bằng dấu chấm phẩy `;` *(trên Windows, Java ngăn cách các mục Classpath bằng `;`; trên Linux/macOS là `:`)*.

3. **Dòng 3 — Chạy JVM thực thi chính xác thứ tự `[Polluter -> Victim]`:**
   * `java` : Gọi máy ảo Java đúng phiên bản JDK đã chọn qua `use-jdk.ps1`.
   * `-cp $cp` : Truyền toàn bộ Classpath vừa ghép cho JVM biết nơi nạp các class của dự án, thư viện JUnit và runner.
   * `OrderedJUnit4Runner` : Tên lớp Java chứa hàm `main(...)` điều khiển thứ tự chạy test.
   * **Đối số 1:** `dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest#canFlushEmpty` $\rightarrow$ Bài test được ép chạy **TRƯỚC** (**Polluter** — gây ô nhiễm trạng thái `static`).
   * **Đối số 2:** `dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest#canHandleFragmentedMessageReceived` $\rightarrow$ Bài test được ép chạy **SAU** (**Victim** — gặp `NullPointerException` do trạng thái bị ô nhiễm).
   * *(Có thể truyền 1 đối số để chạy Isolation, hoặc 2, 3, ..., N đối số để chạy bất kỳ chuỗi thứ tự nào trong cùng 1 JVM).*

> **Tại sao không dùng Maven `mvn surefire:test "-Dtest=Class#m1+m2"` cho bài `OD` cùng class?**  
> Trong JUnit 4, Surefire chỉ **lọc** các method cần chạy chứ **không ép thứ tự thực thi** giữa `m1` và `m2` (JUnit 4 tự sắp xếp theo `MethodSorters.DEFAULT`). Do đó cần dùng `OrderedJUnit4Runner` — gọi trực tiếp JUnit 4 API (`Request.aClass(cls).filterWith(...).sortWith(...)`) để:
> 1. Ép chạy **đúng 100% thứ tự** truyền vào;
> 2. Giữ nguyên `@BeforeClass` / `@AfterClass` chạy **đúng 1 lần** cho các test cùng class (đúng cơ chế của **iDFlakies** và **iFixFlakies**).

---

## 3. Hướng dẫn sử dụng toàn bộ công cụ hỗ trợ trong `scripts/`

Thư mục [`scripts/`](scripts/) hiện có **5 công cụ cốt lõi**:

| Tên file | Ngôn ngữ | Công dụng | Cách chạy mẫu (từ `thesis_baseline/`) |
| :--- | :---: | :--- | :--- |
| [`scripts/sync_repos.py`](scripts/sync_repos.py) | Python | Dành cho thành viên mới `git pull`: tự động clone `idoft` + toàn bộ repo Java trong `benchmark_od_aw.csv` và `git checkout` đúng `SHA Detected` (thêm `--compile` để tự động `mvn test-compile` đúng JDK). | `python .\scripts\sync_repos.py --compile` |
| [`scripts/use-jdk.ps1`](scripts/use-jdk.ps1) | PowerShell | Đổi nhanh JDK 8 / 11 / 17 / 21 cho cửa sổ terminal hiện tại mà không làm thay đổi cài đặt toàn hệ thống. | `. .\scripts\use-jdk.ps1 8` |
| [`scripts/filter_idoft.py`](scripts/filter_idoft.py) | Python | Đọc `data/raw/idoft/pr-data.csv`, lọc ra ứng viên `OD/OD-Vic` & `NOD`, loại repo quá nặng, tự xuất báo cáo phễu lọc tĩnh `reports/funnel_stage1_static.md`. *(Tự động nhận đường dẫn tương đối trên mọi máy).* | `python .\scripts\filter_idoft.py` |
| [`scripts/OrderedJUnit4Runner.java`](scripts/OrderedJUnit4Runner.java) | Java (JUnit 4) | Chạy danh sách test JUnit 4 theo **đúng thứ tự chỉ định** trong cùng 1 JVM (hỗ trợ cả cùng class lẫn khác class). Trả về `ExitCode=0` nếu tất cả PASS, `ExitCode=1` nếu có FAIL kèm full stacktrace. | `java -cp $cp OrderedJUnit4Runner ClassA#m1 ClassB#m2` |
| [`scripts/reproduce_benchmark.py`](scripts/reproduce_benchmark.py) | Python | Script bọc tự động đọc `data/benchmark_od_aw.csv`, tự chọn đúng JDK, chạy lại Isolation + Repro cho từng bài (hoặc toàn bộ) và ghi log chuẩn (có đầy đủ tiêu đề `TEST_ID`, `POLLUTER`, `VICTIM`, `ISOLATION_RESULT`, `REPRO_RESULT`) + file JSON tóm tắt vào `logs/repro/`. | `python .\scripts\reproduce_benchmark.py --all` |

*(Ghi chú: `OrderedJUnit4Runner.class` đã được biên dịch bằng JDK 8 nên tương thích chạy được trên **cả JDK 8, 11, 17, 21**. Nếu cần biên dịch lại trên máy mới, dùng `javac -cp <junit4.jar> scripts/OrderedJUnit4Runner.java`. Với các dự án dùng **JUnit 5 / Jupiter**, sẽ bổ sung thêm `OrderedJUnit5Runner.java` tương ứng).*

### 3.1. Khởi tạo nhanh sau khi `git clone` / `git pull` (`scripts/sync_repos.py`)

Do thư mục `repos/` và `data/raw/idoft/` được loại khỏi Git trong [`.gitignore`](.gitignore) (để giữ repository nhẹ, tránh lỗi nested `.git` và tránh xung đột giấy phép mã nguồn mở), thành viên trong nhóm sau khi `git pull` chỉ cần làm theo **3 bước Quick Start** sau để đồng bộ toàn bộ mã nguồn benchmark về máy:

1. **Đảm bảo yêu cầu môi trường tối thiểu trên Windows:**
   * Đã cài **Git**, **Apache Maven 3.8+**, **Python 3.10+** (có `pandas`), và **Temurin JDK 8 & 11** tại `C:\Program Files\Eclipse Adoptium\` (cài nhanh bằng PowerShell Admin: `choco install temurin8 temurin11 -y`).
   * Bật hỗ trợ đường dẫn dài trên Git (chạy 1 lần duy nhất):
     ```powershell
     git config --global core.longpaths true
     ```
2. **Chạy `scripts/sync_repos.py` tại thư mục gốc `thesis_baseline/`:**
   ```powershell
   # Cách 1 (Khuyên dùng): Tự động clone IDoFT + clone & checkout đúng SHA mọi repo trong benchmark_od_aw.csv + tự biên dịch đúng JDK
   python .\scripts\sync_repos.py --compile

   # Cách 2: Chỉ clone & checkout đúng SHA (chưa chạy mvn test-compile)
   python .\scripts\sync_repos.py

   # Cách 3: Chỉ đồng bộ các repo benchmark, bỏ qua bước clone IDoFT
   python .\scripts\sync_repos.py --skip-idoft --compile
   ```
   | Tham số | Chức năng |
   | :--- | :--- |
   | *(không truyền cờ)* | Clone `TestingResearchIllinois/idoft` (`--depth 1`) vào `data/raw/idoft/`, đọc `data/benchmark_od_aw.csv`, tự động `git clone` từng repo vào `repos/<project_name>` và `git checkout <sha_detected>`. |
   | `--compile` | Sau khi checkout đúng `SHA Detected`, tự động thiết lập `JAVA_HOME` theo cột `jdk_version` và chạy `mvn test-compile` (đã kèm các cờ bỏ qua Checkstyle/Enforcer/Javadoc/SpotBugs/RAT và `-pl <module_path> -am` nếu là dự án nhiều module). |
   | `--skip-idoft` | Bỏ qua bước clone kho `idoft` (dùng khi chỉ muốn cập nhật nhanh các repo mới thêm vào `benchmark_od_aw.csv`). |
3. **Kiểm chứng tái hiện ngay lập tức:**
   ```powershell
   python .\scripts\reproduce_benchmark.py --all
   ```
   Nếu mọi bài đều in `confirmed=True`, môi trường đã sẵn sàng 100% để làm việc tiếp hoặc thêm bài benchmark mới.

### 3.2. Trình tái hiện tự động & Giả lập tải CI kiểu Shaker (`scripts/reproduce_benchmark.py`)

[`scripts/reproduce_benchmark.py`](scripts/reproduce_benchmark.py) là công cụ trung tâm để **chạy lại, kiểm chứng và xuất log chuẩn** cho toàn bộ tập benchmark trong [`data/benchmark_od_aw.csv`](data/benchmark_od_aw.csv).

#### Các lệnh chạy mẫu (từ thư mục gốc `thesis_baseline/`):
```powershell
# Chạy tái hiện 1 bài cụ thể (VD: OD_01 hoặc AW_01)
python .\scripts\reproduce_benchmark.py --test-id OD_01
python .\scripts\reproduce_benchmark.py --test-id AW_01 --repro-runs 5

# Chạy tái hiện toàn bộ các bài đã chốt trong data/benchmark_od_aw.csv
python .\scripts\reproduce_benchmark.py --all --iso-runs 5 --repro-runs 5
```

#### Giải thích các tham số dòng lệnh:
| Tham số | Bắt buộc? | Ý nghĩa |
| :--- | :---: | :--- |
| `--test-id <ID>` | 1 trong 2 | Chỉ chạy đúng 1 bài test có mã `test_id` tương ứng trong `data/benchmark_od_aw.csv` (VD: `OD_03`, `AW_01`). |
| `--all` | 1 trong 2 | Chạy lần lượt toàn bộ các bài trong `data/benchmark_od_aw.csv`. |
| `--iso-runs <N>` | Không *(mặc định `5`)* | Số lần chạy độc lập (Isolation Run) cho nhánh `OD-Victim`. |
| `--repro-runs <N>` | Không *(mặc định `5`)* | Số lần chạy kích hoạt lỗi (cặp `Polluter -> Victim` với OD, hoặc chạy lặp/ép tải với Async-Wait). |

#### Cơ chế hoạt động theo từng `repro_mode` trong `data/benchmark_od_aw.csv`:
| `repro_mode` | Áp dụng cho | Cơ chế thực thi bên trong `reproduce_benchmark.py` |
| :--- | :---: | :--- |
| `order_polluter` | `OD-Victim` | 1. Tự chọn đúng JDK (`jdk_version`) và đọc `target/cp.txt`.<br>2. Chạy độc lập `Victim` `iso_runs` lần qua `OrderedJUnit4Runner` (yêu cầu PASS 100%).<br>3. Chạy cặp `Polluter -> Victim` trong cùng 1 JVM `repro_runs` lần (yêu cầu FAIL). |
| `cpu_stress_core0_<N>` | `Async-Wait` *(nhạy tải CPU)* | **Giả lập tải CI kiểu Shaker (ICSME 2020) không cần Docker:**<br>1. Chạy 3 lần ở trạng thái máy rảnh (*Idle*) để chứng minh bài test không phải bug cứng.<br>2. Sinh `<N>` tiến trình đốt CPU (VD: `cpu_stress_core0_2` = 2 tiến trình) và dùng Windows API `SetProcessAffinityMask` **ghim cả `<N>` tiến trình tải lẫn JVM chạy test vào chung 1 nhân CPU duy nhất (Core 0)** để kích hoạt race condition / timeout giống môi trường CI runner giới hạn vCPU.<br>3. Tự động dọn sạch toàn bộ tiến trình tải trong khối `finally` ngay khi chạy xong và có timeout chống treo deadlock (`10s`/lần). |
| `normal_timing` | `Async-Wait` *(hardcoded timeout)* | Chạy độc lập không cần ép tải (dành cho các bài có timeout quá ngắn như `pool.awaitTermination(2000ms)` vốn tự nổ `AssertionError` với số lượng kết quả ngẫu nhiên khác nhau ở mỗi lần chạy). |

#### Đầu ra tự động được sinh ra tại `logs/repro/`:
* **`logs/repro/<test_id>_fail.log`**: File log đọc trực tiếp cho người review/GVHD, luôn có khối tiêu đề chuẩn ở đầu file (`TEST_ID`, `PROJECT`, `CATEGORY`, `POLLUTER`, `VICTIM`, `EXECUTION_ORDER`, `ISOLATION_RESULT`/`IDLE_RESULT`, `REPRO_RESULT`, `PR_GROUND_TRUTH`, `TIMESTAMP`) theo sau bởi stacktrace gốc sạch sẽ.
* **`logs/repro/<test_id>_result.json`**: File JSON có cấu trúc (chứa `confirmed`, `iso_pass`, `repro_fail`, `avg_sec`, `repro_mode`...) phục vụ script tổng hợp bảng biểu và so sánh đối chứng ở Giai đoạn 2–4.

---

## 4. Khâu 1 — Lọc từ IDoFT & Xác định đúng 2 loại lỗi (`OD-Victim` và `Async Wait`)

### 4.1. Tài liệu nguồn gốc
* File dữ liệu gốc: [`data/raw/idoft/pr-data.csv`](data/raw/idoft/pr-data.csv) (clone từ `https://github.com/TestingResearchIllinois/idoft`, bản 07/12/2026 gồm **8.075 dòng**).
* Ý nghĩa 8 cột chuẩn trong `pr-data.csv`:
  1. `Project URL`: Link GitHub dự án Java.
  2. `SHA Detected`: Mã commit **tại thời điểm bài test còn bị flaky** (dùng để `git checkout`).
  3. `Module Path`: Đường dẫn submodule Maven (`.` nghĩa là dự án 1 module nằm ngay thư mục gốc).
  4. `Fully-Qualified Test Name (packageName.ClassName.methodName)`: Tên đầy đủ package + class + tên hàm test bị flaky.
  5. `Category`: Phân loại flaky do nhóm UIUC gán bằng `iDFlakies` / `NonDex`.
  6. `Status`: Trạng thái Pull Request sửa lỗi (`Accepted`, `Opened`, `DeveloperFixed`, `InspiredAFix`, `RepoArchived`, `Deleted`, hoặc để trống).
  7. `PR Link`: Link Pull Request trên GitHub (nguồn lấy **Ground Truth** bản sửa của lập trình viên và thường nêu rõ tên `Polluter`).
  8. `Notes`: Ghi chú bổ sung (link issue hoặc link commit sửa trực tiếp khi `PR Link` trống).

### 4.2. Quy tắc 3 tầng xác định đúng 2 loại lỗi của đề tài

| Nhóm lỗi mục tiêu | Tầng 1: Lọc cột `Category` trong IDoFT | Tầng 2: Lọc cột `Status` & `PR Link` | Tầng 3: Xác minh sâu (Đọc PR / Code + Chạy thật) |
| :--- | :--- | :--- | :--- |
| **1. `OD-Victim`** *(Phụ thuộc thứ tự — Nạn nhân)* | `Category` là `OD-Vic` (ưu tiên nhất) hoặc `OD`. *(Loại `OD-Brit` vì Brittle chạy 1 mình sẽ fail, khác với Victim).* | `Status == Accepted` (`data/candidates/candidates_od.csv` — 267 bài / 40 repo nhẹ, 100% có PR đã merge). | • Mở `PR Link` xem cách sửa: thường chuyển `@BeforeClass` $\rightarrow$ `@Before`, reset/clear biến `static`, khôi phục trạng thái ở `@After`.<br>• **Chạy thật:** Chạy 1 mình **PASS 100%**, chạy sau `Polluter` thì **FAIL**. |
| **2. `Async Wait`** *(Chờ bất đồng bộ / Timing)* | `Category` có chứa `NOD` (*Non-Order-Dependent*). | `Status` thuộc `{Accepted, DeveloperFixed, InspiredAFix, Opened}` (`data/candidates/candidates_nod_with_pr.csv` — 61 bài / 14 repo nhẹ); dự phòng là `data/candidates/candidates_nod_backup.csv`. | **Bắt buộc qua Bước 1B của Flowchart (vì `NOD` bao gồm cả các lỗi không phải Async Wait):**<br>• Mở `PR Link` (hoặc commit ở cột `Notes`) & file test `.java`: kiểm tra có cấu trúc bất đồng bộ/chờ (`Thread.sleep`, `CountDownLatch`, `ExecutorService`, `Future`, `CompletableFuture`, `Awaitility`, `timeout`, `parallel`, `WebSocket`, `async`) hay không.<br>• **Loại bỏ** các ca `NOD` chỉ do `Random`, `TimeZone`, `LocalDateTime.now()`, hoặc mạng ngoài.<br>• **Chạy thật:** Chạy độc lập 20–30 lần (hoặc ép tải CPU) phải ra **lúc PASS lúc FAIL**. |

---

## 5. Khâu 2 — Dựa vào đâu để biết Repo NẶNG hay NHẸ?

Kiểm tra độ nặng/nhẹ của một repo dựa vào **3 căn cứ** (từ nhanh đến chính xác):

1. **Căn cứ 1 — Danh sách chặn cứng `HEAVY_REPOS` trong [`scripts/filter_idoft.py`](scripts/filter_idoft.py):**
   * Script tự động loại 23 dự án phân tán quá lớn (như `wildfly`, `hadoop`, `hbase`, `flink`, `spark`, `kafka`, `cassandra`, `nifi`, `elasticsearch`, `trino`...) vì có 50–300 module, tải hàng GB thư viện và build mất 30–60 phút/lần.
2. **Căn cứ 2 — Kiểm tra cột `Module Path` + `pom.xml` trên GitHub (trước khi clone):**
   * **Repo SIÊU NHẸ (Ưu tiên số 1):** Cột `Module Path` là `.` và trong `pom.xml` gốc **không có thẻ `<modules>`** (1 module duy nhất). Ví dụ:
     * Nhánh OD: `tbsalling/aismessages`, `ktuukkan/marine-api`, `rrd4j/rrd4j`, `j256/ormlite-core`, `alibaba/fastjson`, `FasterXML/jackson-dataformat-xml`.
     * Nhánh NOD/AW: `TooTallNate/Java-WebSocket`, `pinterest/secor`.
   * **Repo TRUNG BÌNH (Dùng được nếu chỉ build 1 submodule):** Có nhiều module nhưng `Module Path` chỉ rõ 1 module con gọn nhẹ (ví dụ `hutool-core`, `cat-client`, `log4j-core`, `querydsl-hibernate-search`). Khi build dùng `-pl <ModulePath> -am`.
   * **Repo NẶNG (Tránh):** Đòi hỏi dịch vụ ngoài phức tạp (Docker Compose, RabbitMQ server, Hadoop MiniCluster, DB cài ngoài).
3. **Căn cứ 3 — Quy tắc Thực nghiệm Fast-Fail (5 phút):**
   * Sau khi clone và chạy `mvn test-compile`: nếu build **quá 5 phút** hoặc báo lỗi thiếu JAR từ server Maven cũ đã chết (HTTP 404/401) không sửa được trong 10 phút $\rightarrow$ **bỏ qua ngay, ghi lý do `BUILD_FAIL` vào báo cáo Phễu lọc** và chuyển sang repo kế tiếp.

---

## 6. Khâu 3 — Clone chính xác Repo & Checkout đúng phiên bản CÒN LỖI

### Quy trình 3 lệnh chuẩn (chạy từ `thesis_baseline/`):
```powershell
cd repos
git clone <Project URL>
cd <ten_repo>
git checkout <SHA Detected>
```

### 3 lưu ý bắt buộc:
1. **KHÔNG thêm `--depth 1` khi clone repo mục tiêu:**
   * Chỉ dùng `--depth 1` khi clone repo `idoft` (để lấy file `pr-data.csv` mới nhất).
   * Với **repo Java mục tiêu**, mã `SHA Detected` nằm trong lịch sử commit cũ; nếu dùng `--depth 1`, lệnh `git checkout <SHA Detected>` sẽ lỗi `reference is not a tree`.
2. **Kiểm tra trạng thái sau khi checkout:**
   * Chạy `git rev-parse HEAD` — mã SHA in ra phải khớp 100% với cột `SHA Detected` trong CSV.
   * Thông báo `You are in 'detached HEAD' state` là **bình thường và đúng yêu cầu** (mã nguồn đang đứng tại đúng thời điểm lỗi flaky tồn tại, trước khi PR sửa được merge).
3. **Tra cứu commit sửa lỗi (Ground Truth) trực tiếp từ Git local:**
   ```powershell
   # Liệt kê các commit sau SHA Detected có chỉnh sửa file test
   git log --oneline <SHA Detected>..origin/HEAD -- <duong_dan_file_test.java>

   # Xem chi tiết đoạn diff sửa lỗi của commit fix
   git show <fix_commit_sha> -- <duong_dan_file_test.java>
   ```

---

## 7. Khâu 4 — Setup môi trường (Chọn đúng JDK 8 / 11 / 17 / 21 cho từng Repo)

### Cách xác định chính xác phiên bản JDK của từng repo:
Sau khi `git checkout <SHA Detected>`, mở file `pom.xml` gốc và tìm theo thứ tự 3 thẻ sau:
1. `<java.version>` (ví dụ `<java.version>1.8</java.version>` $\rightarrow$ JDK 8; `<java.version>11</java.version>` $\rightarrow$ JDK 11)
2. `<maven.compiler.source>` hoặc `<maven.compiler.release>`
3. `<source>` bên trong cấu hình `maven-compiler-plugin` (ví dụ `aismessages/pom.xml` ghi `<source>1.8</source>` $\rightarrow$ chọn **JDK 8**).

### Bảng chọn JDK & xử lý lỗi biên dịch thường gặp:
| Dấu hiệu trong `pom.xml` hoặc lỗi Maven | Hành động xử lý (chạy từ `thesis_baseline/`) |
| :--- | :--- |
| `<source>1.8</source>` / `1.7` / `1.6` | `. .\scripts\use-jdk.ps1 8` |
| `<source>11</source>` | `. .\scripts\use-jdk.ps1 11` |
| `<source>17</source>` | `. .\scripts\use-jdk.ps1 17` |
| Lỗi `package javax.xml.bind does not exist` hoặc `tools.jar` | Đang build repo Java 8 bằng JDK 11/17 $\rightarrow$ hạ xuống **JDK 8** (`use-jdk.ps1 8`). |
| Lỗi `Unsupported class file major version 55/61` | Đang build repo Java 11/17 bằng JDK 8 $\rightarrow$ nâng lên **JDK 11** hoặc **JDK 17**. |
| Lỗi Checkstyle / Enforcer / Javadoc / SpotBugs | Thêm các cờ `"-Dcheckstyle.skip=true" "-Denforcer.skip=true" "-Dmaven.javadoc.skip=true" "-Dspotbugs.skip=true" "-Drat.skip=true"`. |

---

## 8. Khâu 5 — Xác định chính xác Test cần chạy & Test chạy cùng khi xáo thứ tự

### 8.1. Xác định chính xác tên bài Test mục tiêu
* Lấy từ cột **`Fully-Qualified Test Name (packageName.ClassName.methodName)`** trong `data/candidates/candidates_od.csv` hoặc `data/candidates/candidates_nod_with_pr.csv`.
* **Quy tắc chuyển đổi định dạng:**
  * Trong CSV IDoFT: `net.sf.marineapi.ais.event.AbstractAISMessageListenerTest.testBasicListenerWithUnexpectedMessage`
  * Đổi dấu chấm `.` cuối cùng (giữa Tên Class và Tên Method) thành dấu `#`:
    `net.sf.marineapi.ais.event.AbstractAISMessageListenerTest#testBasicListenerWithUnexpectedMessage`

### 8.2. Có cần chạy hết toàn bộ test của dự án không? **KHÔNG!**
Chạy toàn bộ test suite vừa chậm vừa dễ nhiễu bởi các test khác. Luôn thực thi **có mục tiêu theo từng cấp độ**:

#### Nhánh A — Nhóm `Async Wait` (`NOD`):
* Chỉ chạy **ĐỘC LẬP 1 mình bài test mục tiêu** lặp lại **20–30 lần**.
* Nếu 30 lần máy rảnh đều PASS $\rightarrow$ chạy lặp thêm 20 lần dưới điều kiện **ép tải CPU** (giả lập cơ chế Shaker) để kích hoạt race condition/timing fail.

#### Nhánh B — Nhóm `OD-Victim` (Xác định các test chạy cùng khi xáo thứ tự):
1. **Bước 1 (Bắt buộc) — Isolation Run:** Chạy **1 mình bài `Victim`** 5 lần liên tiếp $\rightarrow$ Phải **PASS 5/5**.
2. **Bước 2 — Tìm bài test `Polluter` (kẻ gây ô nhiễm) theo 3 tầng từ nhanh nhất $\rightarrow$ rộng dần:**
   * **Tầng 1 (Nhanh nhất — ~30 giây): Đọc `PR Link` trên GitHub hoặc xem commit fix trong Git!**
     * Phần lớn PR của IDoFT/iDFlakies ghi trực tiếp tên `Polluter` trong phần mô tả PR, hoặc nhìn diff PR sẽ thấy ngay biến `static` nào bị ô nhiễm và hàm test nào trong class ghi vào biến đó (ví dụ trong `NMEAMessageHandlerTest.java`, chỉ có 4 hàm `@Test` $\rightarrow$ xác định ngay `canFlushEmpty` làm bẩn `Mockery context`).
   * **Tầng 2 (Khi PR không nêu đích danh Polluter — ~2 phút): Chạy tất cả các test CÙNG CLASS trước `Victim`!**
     * Mở file `ClassName.java` của `Victim`, lấy danh sách tất cả các hàm `@Test` khác trong cùng class đó (thường 5–20 hàm), truyền toàn bộ đứng **trước** `Victim` vào `OrderedJUnit4Runner` (`Class#m1 Class#m2 ... Class#victim`).
     * Nếu nổ FAIL $\rightarrow$ `Polluter` nằm trong class đó! Chia đôi danh sách (tìm kiếm nhị phân — **Delta Debugging**) 2–3 lần sẽ cô lập đúng 1 hàm `Polluter`.
   * **Tầng 3 (Khi Polluter nằm ở CLASS KHÁC — Cross-class OD):**
     * Nếu chạy cùng class vẫn PASS $\rightarrow$ mở rộng chạy cả module bằng Surefire xáo thứ tự:
       ```powershell
       mvn surefire:test "-Dsurefire.runOrder=reversealphabetical"
       # Hoặc lặp 5-10 lần với thứ tự ngẫu nhiên:
       mvn surefire:test "-Dsurefire.runOrder=random"
       ```
     * Khi Surefire báo `Victim` FAIL, xem thứ tự các class chạy trước nó trong log console hoặc `target/surefire-reports/` rồi dùng tìm kiếm nhị phân (Delta Debugging) để cô lập đúng cặp `PolluterClass#polluterMethod -> VictimClass#victimMethod`.

---

## 9. Khâu 6 — Cách chạy Test bằng Terminal (PowerShell) và bằng IDE (IntelliJ IDEA / VS Code)

### 9.1. Cách 1 — Chạy bằng Terminal (PowerShell) *(Khuyên dùng để ghi log & tự động hóa)*

#### A. Chạy 1 test độc lập (Isolation Run):
```powershell
# Đứng tại thư mục gốc thesis_baseline/
. .\scripts\use-jdk.ps1 <8_hoac_11>
Push-Location repos\<ten_repo>

mvn -q surefire:test "-Dtest=ten.package.TenClass#tenHamTest"
Write-Host "ExitCode=$LASTEXITCODE"   # 0 = PASS, 1 = FAIL

Pop-Location
```

#### B. Chạy đúng thứ tự `Polluter -> Victim` bằng `OrderedJUnit4Runner` (Cách CHUẨN cho MỌI repo):
Thay vì tự lọc `.jar` thủ công bằng regex, dùng Maven xuất đúng 100% danh sách classpath từ `pom.xml` ra `target\cp.txt`:

```powershell
# Đứng tại thư mục gốc thesis_baseline/
$root = (Get-Location).Path
. .\scripts\use-jdk.ps1 <8_hoac_11>
Push-Location repos\<ten_repo>

# Bước 1: Chỉ chạy 1 lần sau khi test-compile để Maven xuất danh sách JAR phụ thuộc ra target\cp.txt
mvn -q dependency:build-classpath "-Dmdep.outputFile=target\cp.txt"

# Bước 2: Ghép Classpath chuẩn của repo + thư mục scripts chứa OrderedJUnit4Runner
$cp = "target\test-classes;target\classes;$root\scripts;" + (Get-Content "target\cp.txt" -Raw).Trim()

# Bước 3: Chạy Isolation (1 mình Victim -> kỳ vọng PASS)
java -cp $cp OrderedJUnit4Runner ten.package.VictimClass#victimMethod

# Bước 4: Chạy Polluter -> Victim (kỳ vọng FAIL) và vừa in màn hình vừa lưu log
java -cp $cp OrderedJUnit4Runner ten.package.PolluterClass#polluterMethod ten.package.VictimClass#victimMethod 2>&1 | Tee-Object -FilePath "$root\logs\repro\OD_XX_fail.log"

Pop-Location
```

#### C. Chạy lặp 30 lần cho nhánh `Async Wait` (`NOD`):
```powershell
$pass = 0; $fail = 0
for ($i = 1; $i -le 30; $i++) {
    mvn -q surefire:test "-Dtest=ten.package.AsyncClass#asyncMethod"
    if ($LASTEXITCODE -eq 0) {
        $pass++
        Write-Host "Run $i : PASS" -ForegroundColor Green
    } else {
        $fail++
        Write-Host "Run $i : FAIL" -ForegroundColor Red
    }
}
Write-Host "TONG KET (30 lan): PASS=$pass | FAIL=$fail" -ForegroundColor Yellow
```

---

### 9.2. Cách 2 — Chạy & Debug trực quan bằng IDE

Sử dụng IDE khi cần **đọc code thuận tiện (`Ctrl+Click` nhảy tới định nghĩa hàm)** hoặc **đặt Breakpoint debug xem biến `static` / luồng bất đồng bộ bị sai ở dòng nào**.

#### Tùy chọn 1: **IntelliJ IDEA** *(Mạnh và ổn định nhất cho Java/Maven)*
1. **Mở dự án:** Chọn `File` $\rightarrow$ `Open...` $\rightarrow$ chọn trực tiếp file `repos\<ten_repo>\pom.xml` $\rightarrow$ chọn **Open as Project**.
2. **Chọn đúng JDK cho dự án:**
   * Vào `File` $\rightarrow$ `Project Structure` (`Ctrl + Alt + Shift + S`) $\rightarrow$ mục **Project** $\rightarrow$ **SDK** $\rightarrow$ bấm `+ Add SDK` $\rightarrow$ `JDK` $\rightarrow$ trỏ tới thư mục Temurin JDK tương ứng (`C:\Program Files\Eclipse Adoptium\jdk-8.*` hoặc `jdk-11.*` theo `pom.xml`).
   * Bấm **Reload All Maven Projects** ở tab **Maven** bên phải.
3. **Chạy/Debug 1 test lẻ (Isolation):**
   * Mở file test `.java` $\rightarrow$ bấm nút tam giác xanh lá (▶) bên trái dòng khai báo hàm `@Test` $\rightarrow$ chọn **Run** hoặc **Debug**.
4. **Chạy/Debug cặp `Polluter -> Victim` trong IntelliJ:**
   * Copy tạm [`scripts/OrderedJUnit4Runner.java`](scripts/OrderedJUnit4Runner.java) vào `src/test/java/` của repo (hoặc tạo **Run Configuration** $\rightarrow$ `+` $\rightarrow$ **Application**):
     * **Main class:** `OrderedJUnit4Runner`
     * **Program arguments:** `dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest#canFlushEmpty dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest#canHandleFragmentedMessageReceived`
     * **Use classpath of module:** chọn module của repo.
   * Đặt Breakpoint và bấm **Debug** để theo dõi luồng chạy từ `Polluter` sang `Victim`. *(Nhớ xóa file copy tạm khỏi `src/test/java/` sau khi debug xong để giữ sạch repo).*

#### Tùy chọn 2: **VS Code** *(Nhẹ, mở nhanh)*
1. Cài **Extension Pack for Java** (Microsoft) và **Maven for Java**.
2. Mở **đúng thư mục con của 1 repo** (`File` $\rightarrow$ `Open Folder...` $\rightarrow$ chọn `repos\<ten_repo>` — **không mở thư mục cha** chứa nhiều dự án Java cùng lúc để tránh lỗi Java Language Server).
3. Khai báo các phiên bản JDK trong VS Code (`Ctrl + Shift + P` $\rightarrow$ `Preferences: Open User Settings (JSON)`, thay đường dẫn đúng theo phiên bản đã cài trên máy):
   ```json
   "java.configuration.runtimes": [
     { "name": "JavaSE-1.8", "path": "C:\\Program Files\\Eclipse Adoptium\\<jdk-8-folder>" },
     { "name": "JavaSE-11",  "path": "C:\\Program Files\\Eclipse Adoptium\\<jdk-11-folder>" },
     { "name": "JavaSE-17",  "path": "C:\\Program Files\\Eclipse Adoptium\\<jdk-17-folder>", "default": true }
   ]
   ```
4. Mở file test `.java` $\rightarrow$ bấm nút **Run Test / Debug Test** hiện ngay phía trên từng hàm `@Test` (hoặc mở tab **Testing** ở thanh bên trái).
5. Để chạy đúng cặp `Polluter -> Victim`, mở Terminal tích hợp trong VS Code (`Ctrl + ~`) và chạy bộ lệnh PowerShell ở Mục 9.1B.

---

## 10. Khâu 7 — Xem trực tiếp Test Code & Bản vá chuẩn (Ground Truth) ở đâu?

Có **3 nguồn** để xem trực tiếp mã nguồn kiểm thử tùy mục đích:

### 10.1. Xem bản test GỐC (đang còn lỗi) ngay trong repo đã clone
Theo chuẩn cấu trúc Maven, đường dẫn tương đối của mọi file test tuân theo quy tắc:
```text
repos/<ten_repo>/<Module Path>/src/test/java/<package_doi_cham_thanh_/>/<ClassName>.java
```
**Ví dụ với bài `OD_01` (`aismessages`):**
* Cột CSV: `dk.tbsalling.aismessages.nmea.NMEAMessageHandlerTest.canHandleFragmentedMessageReceived`
* File test gốc: [`repos/aismessages/src/test/java/dk/tbsalling/aismessages/nmea/NMEAMessageHandlerTest.java`](repos/aismessages/src/test/java/dk/tbsalling/aismessages/nmea/NMEAMessageHandlerTest.java)
* Mã nguồn chính tương ứng: [`repos/aismessages/src/main/java/dk/tbsalling/aismessages/nmea/NMEAMessageHandler.java`](repos/aismessages/src/main/java/dk/tbsalling/aismessages/nmea/NMEAMessageHandler.java)

*(Mẹo tìm nhanh bằng PowerShell bên trong thư mục repo: `Get-ChildItem -Recurse -Filter "*NMEAMessageHandlerTest.java"`).*

### 10.2. Xem song song bản Lỗi vs. bản Dev đã sửa (Ground Truth đã trích xuất)
Mỗi bài đã tái hiện thành công được lưu gọn thành 3 file tại `data/ground_truth/<test_id>/`:
* `flaky_test.java` — Bản gốc còn lỗi flaky.
* `fixed_test_gt.java` — Bản đã được lập trình viên sửa (dùng đối chiếu & tính điểm **CodeBLEU**).
* `gt_diff.patch` — Đoạn diff thay đổi (`-` dòng xóa / `+` dòng thêm).

*(Ví dụ mẫu của `OD_01`: [`data/ground_truth/OD_01/flaky_test.java`](data/ground_truth/OD_01/flaky_test.java) · [`data/ground_truth/OD_01/fixed_test_gt.java`](data/ground_truth/OD_01/fixed_test_gt.java) · [`data/ground_truth/OD_01/gt_diff.patch`](data/ground_truth/OD_01/gt_diff.patch)).*

### 10.3. Xem trực tiếp trên GitHub (trước khi clone repo)
* Mở URL ở cột **`PR Link`** (hoặc link commit trong cột **`Notes`**) $\rightarrow$ xem tab **Files changed** để đọc bản vá gốc, bình luận của maintainer và thông tin `Polluter`.
* Mẹo tải nhanh file diff dạng text thuần: thêm `.patch` vào cuối URL của PR (ví dụ `https://github.com/tbsalling/aismessages/pull/41.patch`).
