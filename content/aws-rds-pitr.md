---
title: "AWS RDS 災難復原：誤刪評論表後，怎麼救回 1,000,003 筆資料？"
description: "AWS RDS PostgreSQL 的 PITR 實作紀錄，從誤刪整張表、選擇時間點到新資料庫資料與組態驗收。"
date: 2026-12-31
tags: [AWS, RDS, PostgreSQL, SRE, Disaster-Recovery]
---

在資料庫正常運作時，備份只是看起來很安心的設定。真正的問題是，當一張表突然不見，能不能把資料救回來？

12 月 30 日，在隔離的課程練習環境，我操作 AWS RDS PostgreSQL 18.7 的時間點還原（Point-in-Time Recovery，PITR）。這次以一百萬筆合成評論為基準，額外新增三筆，再模擬整張評論表被刪除。

## 01｜實作架構

![EC2 經私人網路存取原 RDS 與還原 RDS；RDS 自動備份與交易日誌供 PITR 建立新執行個體。](./aws-rds-pitr-architecture.svg)

原始 RDS 放在非公開的資料庫子網，EC2 使用 SSM Session Manager 進入操作環境，再透過資料庫安全群組允許的 TCP 5432 連線。資料庫是 Single-AZ 小型執行個體，並非正式的跨 AZ 容錯架構。

還原操作沒有把原本的資料庫倒轉時間，而是建立第二座 RDS。這讓我可以獨立驗證新資料庫，保留事故現場，降低直接對原庫再操作的風險。

## 02｜為什麼不是只靠 Snapshot？

Snapshot 是某時間點的資料基礎；PostgreSQL 的 WAL（Write-Ahead Log）記錄後續資料變動。RDS 的 PITR 用適合的自動備份與交易日誌重建指定時間點的狀態。

日誌定期傳到 AWS 管理的備份儲存，不表示資料庫每隔幾分鐘才記錄一次變化。例如一段日誌涵蓋 17:00 到 17:05，其內容仍能用來重播到 17:02，前提是指定時間落在可還原範圍內。這並不是使用者自己操作的 S3 備份桶。

## 03｜事故時間軸

以下為練習紀錄，時間皆為台灣時間。

| 時間 | 事件與驗證 |
| --- | --- |
| 17:00:02 | 新增三筆測試評論 |
| 17:01:16 | 確認總數為 1,000,003 |
| 17:02:00 | 選擇的 PITR 還原時間 |
| 17:02:56 | 當時查核的最新可還原時間 |
| 17:09:24 | 模擬刪表後記錄時間 |
| 17:09:51 | 再次確認原表不存在 |
| 後續驗收 | 新 RDS Available，原始資料及新增三筆均找回 |

模擬破壞僅限課程資料庫；在正式環境，應先確認備份、變更授權和復原方案，不能為了測試直接刪除產品資料。

## 04｜不能只看 Available

還原完成後，由 EC2 登入新資料庫進行唯讀查核。以下以合成評論表為例：

```sql
SELECT current_user, current_database();
SELECT COUNT(*) FROM public.reviews;
SELECT MAX(id) FROM public.reviews;
SELECT id FROM public.reviews
WHERE id BETWEEN 1000001 AND 1000003
ORDER BY id;
```

| 驗收項目 | 實測 |
| --- | --- |
| PostgreSQL | 18.7 |
| TLS 連線 | TLS 1.3 |
| 刪除前總數 | 1,000,003 |
| 還原後總數 | 1,000,003 |
| 最大 ID | 1,000,003 |
| 最後新增三筆 | 全部存在，內容與建立時間符合紀錄 |

數量相同不必然代表所有資料都一致。這次除了總數，也比對最後新增的三筆內容及建立時間；正式環境還需要針對關鍵資料做更完整的校驗。

## 05｜資料救回來，不代表服務已恢復

比較兩座 RDS 的組態時，還原庫產生新的資源識別碼，原先的 Secrets Manager 代管密碼設定沒有直接沿用，儲存自動擴展設定也與原庫不同。因此仍須重新驗證 IAM 資料庫登入權限、密碼管理、網路、安全群組與備份設定。

| 指標 | 這次練習的結論 |
| --- | --- |
| 資料恢復 | 已驗收，1,000,003 筆 |
| 應用程式流量切換 | 尚未驗收 |
| RPO | 實驗目標點包含三筆新資料；不等同所有事故零資料損失 |
| RTO | 尚未完成端到端服務恢復計時 |

下一步才是改名或調整連線，以及網站回歸測試、保留舊庫作回滾。這不是已經完成的切換。

這個練習讓我理解，SRE 的災難復原不只是建立備份，而是能夠說明救回多少資料、如何驗證，以及服務何時真正恢復。

延伸閱讀： [Amazon RDS 時間點還原](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html) · [備份與還原 RDS](https://docs.aws.amazon.com/AmazonRDS/latest/gettingstartedguide/managing-backup-restore.html)

另見 [[aws-rds-postgresql-optimization|PostgreSQL 百萬筆評論：權限、索引與鎖定排查]]。
