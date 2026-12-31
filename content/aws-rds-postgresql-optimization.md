---
title: "PostgreSQL 百萬筆評論：從最小權限到索引與鎖定排查"
description: "RDS PostgreSQL 18.7 課程實作。從 GRANT、IAM 資料庫驗證，到 pgbench 壓測、B-tree 複合索引及交易鎖排除。"
date: 2026-12-31
tags: [AWS, RDS, PostgreSQL, Database, SRE, IAM]
---

網站突然變慢，不一定是主機規格不夠；即使 CPU 沒有滿載，也可能是交易被鎖住。這次 12 月 30 日的 RDS 課程與 AI 協作驗收，用一百萬筆合成評論把三件事串起來：誰能使用資料庫、查詢怎麼執行、阻塞發生時該找哪一條連線。

## 01｜權限、登入與網路是三層不同的控制

![EC2 透過 IAM 取得短效登入 token，使用 TLS 連到私有 RDS；資料庫角色決定 SQL 權限，CloudWatch Database Insights 提供診斷。](./aws-rds-postgresql-architecture.svg)

EC2 可以透過 IAM Role 取得短效 AWS 憑證，再產生 RDS IAM 資料庫驗證 token；TCP 5432 的連線仍須通過網路與安全群組。登入資料庫之後，PostgreSQL 的角色及 GRANT 才決定能做哪些 SQL 操作。

| 檢查 | 實測結果 |
| --- | --- |
| 一般應用角色 SELECT、INSERT、UPDATE | 成功 |
| 測試交易 ROLLBACK | 成功，測試資料未殘留 |
| DROP TABLE | 拒絕，應用角色不是表擁有者 |
| IAM 資料庫登入、TLS | 成功，TLS 1.3 |
| IAM 角色權限 | 能查詢一百萬筆；刪表仍遭拒絕 |

IAM token 的有效期為 15 分鐘，用於建立連線，不代表已建立的連線會在 15 分鐘後自動斷開。首次 IAM 連線逾時，重新產生 token 並延長連線等待時間後成功。小型 RDS 的記憶體餘裕並不大，後續仍需監測資源，不把 IAM 當成沒有成本的功能。

## 02｜慢在哪裡？先量測，不先升級硬體

測試環境為 PostgreSQL 18.7、db.t4g.micro，固定一百萬筆評論。以下為等價的實驗查詢（合成資料）：

```sql
SELECT *
FROM reviews
WHERE course = 'aws-saa'
  AND status = '公開'
ORDER BY created_at DESC
LIMIT 20;
```

pgbench 使用 10 條連線、2 個執行緒，測試設定 120 秒。從 Database Insights 的 Top SQL 確認這個查詢是主要負載來源，再透過 EXPLAIN ANALYZE 看到 Parallel Seq Scan、Sort、Gather Merge。查詢只需要 20 筆，卻須先掃描及排序大量資料。

## 03｜增加一個複合索引後，差多少？

![相同 SQL 在索引前掃描並排序資料，在索引後從符合課程的 B-tree 範圍反向掃描，繼續篩選公開資料，取得最新 20 筆。](./aws-rds-postgresql-index.svg)

我用課程指定的複合索引改變實際執行路徑：

```sql
CREATE INDEX CONCURRENTLY reviews_course_created_idx
ON public.reviews (course, created_at);

ANALYZE public.reviews;
```

建立索引後，執行計畫變成 Index Scan Backward。等值限定課程後，沿時間的索引方向尋找較新資料，再確認 status 是否為公開，找到 20 筆便可以停止。索引沒有包含 status，因此不是所有篩選都靠索引完成。

| 測試指標 | 索引前 | 索引後 |
| --- | ---: | ---: |
| pgbench 平均延遲 | 11,844.397 ms | 1.357 ms |
| pgbench TPS | 0.84 | 7,340.54 |
| 單次 EXPLAIN ANALYZE 執行時間 | 10,691.896 ms | 10.424 ms |
| 完成交易數 | 109 | 861,571 |
| 失敗交易 | 0 | 0 |

索引約 30 MB；建立耗時約 21.872 秒，ANALYZE 約 5.132 秒。索引狀態已驗證有效，前後資料量維持不變。

這是固定查詢、重複負載與特定環境下的量測，TPS 變化約 8,700 倍，不是整網站或任何工作負載都會有同樣的提升。單次執行時間與壓測平均延遲屬於不同測試，不能直接混在一起。正式環境還應比較冷／熱快取、不同篩選條件、P95 延遲、寫入及索引維護成本。

## 04｜索引解決不了的問題：Lock

![A 持有資料列鎖、B 等待 UPDATE，C 檢查阻塞來源，取得授權後終止阻塞連線，B 恢復並回滾。](./aws-rds-postgresql-lock.svg)

在另一場練習中，A 開啟交易並鎖住一筆評論，B 嘗試修改同一筆資料，因此等待；C 透過資料庫狀態確認阻塞來源。在明確的隔離實驗範圍內終止 A，未提交交易回滾，B 才能完成 UPDATE。

最終確認 B 可回滾測試交易、評論原狀態保留、沒有剩餘阻塞者、重新取得資料列鎖立即成功，總資料量仍是 1,000,000 筆。

查詢阻塞來源的安全示意：

```sql
SELECT pid, wait_event_type, wait_event,
       pg_blocking_pids(pid) AS blockers
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0;
```

正式服務中，不能看到等待就直接終止其他連線。應確認交易持有者、影響範圍、是否可以正常提交或回滾，以及是否已有變更與操作授權。

## 05｜我的故障排查順序

1. 區分應用程式、網路、驗證與資料庫本身是否有問題。
2. 用 Database Insights 找主要 SQL 與等待事件。
3. 使用執行計畫辨別掃描、排序、索引與資料分布。
4. 用相同條件重新壓測，確認修改確實有效。
5. 若為交易鎖，診斷阻塞鏈，而不是盲目加 CPU 或索引。

我認為這次的關鍵是診斷與驗收：先找到真正的瓶頸，再用資料證明修正有效。下一篇 [[aws-rds-pitr|RDS 災難復原實作]] 則處理更嚴重的問題：萬一資料真的遺失，如何驗證救回來。

延伸閱讀：[RDS IAM Database Authentication](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.IAMDBAuth.html) · [PostgreSQL 18 CREATE INDEX](https://www.postgresql.org/docs/18/sql-createindex.html) · [PostgreSQL 18 索引與排序](https://www.postgresql.org/docs/18/indexes-ordering.html) · [PostgreSQL 18 Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html)
