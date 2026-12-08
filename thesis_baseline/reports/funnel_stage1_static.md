# BÁO CÁO PHỄU LỌC TĨNH TỪ IDoFT (GIAI ĐOẠN 1 - BƯỚC 2)

> **Thời điểm chạy:** 2026-12-08 10:02:50  
> **File nguồn:** `data/raw/idoft/pr-data.csv`  
> **Tổng số dòng trong IDoFT Java (`pr-data.csv`):** **8075**

## 1. Phễu lọc Nhánh `OD / OD-Vic`

| Tầng lọc | Số lượng bài test | Số repo duy nhất |
| :--- | :---: | :---: |
| Tổng dòng `Category` thuộc `OD` hoặc `OD-Vic` | 1544 | 87 |
| Có `Status == Accepted` (có PR Ground Truth) | 330 | 42 |
| Loại repo quá nặng / bị xóa (`candidates_od.csv`) | **267** | **40** |

### Top 15 repo ứng viên `OD / OD-Vic` (đã loại repo quá nặng)

| Repo | Số bài test ứng viên |
| :--- | :---: |
| https://github.com/j256/ormlite-core | 87 |
| https://github.com/apache/dubbo | 43 |
| https://github.com/ktuukkan/marine-api | 12 |
| https://github.com/alibaba/fastjson | 11 |
| https://github.com/apache/archiva | 10 |
| https://github.com/networknt/light-4j | 8 |
| https://github.com/FasterXML/jackson-dataformat-xml | 8 |
| https://github.com/apache/cxf | 8 |
| https://github.com/yangfuhai/jboot | 6 |
| https://github.com/jnr/jnr-posix | 6 |
| https://github.com/rrd4j/rrd4j | 6 |
| https://github.com/apache/shardingsphere-elasticjob | 6 |
| https://github.com/apache/shenyu | 6 |
| https://github.com/ConsenSys/tessera | 6 |
| https://github.com/abel533/Mapper | 4 |

## 2. Phễu lọc Nhánh `NOD` (ứng viên cho `Async Wait`)

| Tầng lọc | Số lượng bài test | Số repo duy nhất |
| :--- | :---: | :---: |
| Tổng dòng có chứa `NOD` | 700 | 62 |
| Có PR/Fix (`Accepted`, `DeveloperFixed`, `InspiredAFix`, `Opened`) | 83 | 16 |
| Loại repo quá nặng / bị xóa (`candidates_nod_with_pr.csv`) | **61** | **14** |
| Pool dự phòng chưa có PR (`candidates_nod_backup.csv`) | 424 | 22 |

### Phân bố `Status` của toàn bộ nhóm `NOD` trong IDoFT

| Status | Số lượng |
| :--- | :---: |
| `(Empty/NaN)` | 450 |
| `Unmaintained` | 111 |
| `Opened` | 43 |
| `Accepted` | 34 |
| `Deleted` | 23 |
| `RepoArchived` | 12 |
| `MovedToGradle` | 10 |
| `DeveloperFixed` | 6 |
| `RepoDeleted` | 6 |
| `MovedOrRenamed` | 4 |
| `Skipped` | 1 |

### Top repo ứng viên `NOD` có PR/Fix

| Repo | Số bài test ứng viên |
| :--- | :---: |
| https://github.com/apache/gora | 35 |
| https://github.com/querydsl/querydsl | 6 |
| https://github.com/apache/logging-log4j2 | 4 |
| https://github.com/vert-x3/vertx-rabbitmq-client | 3 |
| https://github.com/pinterest/secor | 2 |
| https://github.com/dianping/cat | 2 |
| https://github.com/TooTallNate/Java-WebSocket | 2 |
| https://github.com/biojava/biojava | 1 |
| https://github.com/Accenture/mercury | 1 |
| https://github.com/alibaba/fastjson | 1 |
| https://github.com/CrawlScript/WebCollector | 1 |
| https://github.com/nlighten/tomcat_exporter | 1 |
| https://github.com/opengoofy/hippo4j | 1 |
| https://github.com/questdb/questdb | 1 |
