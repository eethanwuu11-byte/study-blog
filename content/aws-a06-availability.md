---
title: "AWS A06 課程網站：從 CloudFormation 實作到高可用架構設計"
description: "EC2、VPC、私有 S3、IAM、CloudFormation 的部署和漂移修復實作，以及 ALB、Auto Scaling 的雙 AZ 升級方案。"
date: 2026-12-31
tags: [AWS, EC2, S3, CloudFormation, DevOps, SRE]
---

以前在學 AWS 時，我會先問怎麼建立一台 EC2。完成 A06 課程網站與後續 IaC 練習後，我開始問另一件事：如果設定被人改掉、主機故障，這個網站能不能被重新建立？

本篇分成兩部分：已實作的單台 EC2 網站與尚未部署的高可用延伸設計。兩者不能混為一談。

## 01｜已實作：網站、圖片與權限如何串起來？

![實作版單台 EC2 網站、VPC、公私子網、S3 和 CloudFormation 控制路徑。](./aws-a06-baseline.svg)

12 月 24 日的 CloudFormation 課程堆疊完成建立。12 月 26 日再透過 AI 協作實作，從部署、修改、偵測漂移到清理。實作版使用 Sydney Region、Amazon Linux 2023、t3.micro、Apache、私有照片 S3。原始課程亦有 Docker/Nginx 網站及獨立的監控練習。

- 網路：公有子網經 Internet Gateway 對外，Private Subnet 預留內部服務，並未設置應用主機。
- 運算：單台 EC2 提供網站，安全群組允許課程所需的 HTTP 流量。
- 儲存：S3 保持私有；EC2 使用 Instance Profile 取得 IAM Role 臨時憑證，僅能讀取練習照片桶。
- 控制：CloudFormation 依 YAML 建立資源。使用者的 HTTP 請求不會每次走 CloudFormation。

## 02｜部署生命週期與實際驗收

| 階段 | 結果 |
| --- | --- |
| 初始網路及 S3 堆疊 | CREATE_COMPLETE，10 項資源、4 筆輸出 |
| Change Set 啟用 S3 Versioning | UPDATE_COMPLETE，原桶保留 |
| 模擬設定漂移 | 版本控制從 Enabled 被改為 Suspended |
| 漂移修復 | DRIFTED → IN_SYNC，差異資源 1 → 0 |
| 靜態驗證 | cfn-lint 抓到錯誤的資源引用；修正版通過 |
| 加入 EC2、IAM Role、Instance Profile | 13 項資源、7 筆輸出 |
| 主機及本機 HTTP | EC2 健康檢查通過；Apache 本機測試成功 |
| 存取 S3 | EC2 列出私有桶物件成功 |
| 外部瀏覽器 | 憑證問題，當時未完成端到端驗收 |
| 清理 | DELETE_COMPLETE，練習新增資源已清理 |

這次沒有證實該堆疊是高可用正式服務，也沒有在同一個實驗中成功完成原生 IaC Generator 逆向產生；保留了相應的限制，避免把局部通過寫成全數完成。

## 03｜另一場網站監控練習：讓錯誤真的發出通知

在 Docker/Nginx 課程環境，我測試過網站錯誤從 access log 經 CloudWatch Agent 到 CloudWatch Logs，接著由 Metric Filter 統計 HttpErrorCount，再由 Alarm 觸發 SNS 通知。

實驗紀錄為 15 次 HTTP 404，超過五分鐘內累計 10 次的告警門檻；狀態從 OK 轉為 ALARM，並收到通知。這驗證的是事件到通知的流程，不代表已驗收自動修復或高可用切換。

## 04｜下一步：如何設計雙 AZ 高可用網站？

![延伸設計：ALB 跨兩個公有子網，Auto Scaling Group 內兩台私有 EC2，S3 與 CloudWatch 協助儲存和監控。此方案尚未部署。](./aws-a06-ha-design.svg)

假如網站從單台 EC2 擴充到正式服務，我會把對外入口交給跨 AZ 的 Application Load Balancer，讓兩個 AZ 的應用 EC2 加入 Auto Scaling Group。ALB 將流量送給健康的目標；ASG 可依指定容量、擴展策略與健康檢查替換異常主機。圖中的兩台 EC2 是示意，不是本次實測台數。

設計中 ALB 位於兩個公有子網；工作負載位於兩個私有子網。若需出網取得映像或套件，必須另行設計 NAT 或服務端點；圖中以 S3 Gateway Endpoint 示意私有 EC2 讀取 S3，其他必要網路路徑未展開。權限、日誌及憑證也必須獨立驗收。

## 05｜我會怎麼驗收高可用？

| 驗收情境 | 預期檢查 |
| --- | --- |
| 單台應用失效 | ALB 健康目標變少，其他健康主機仍回應 |
| AZ 故障 | 另一 AZ 有足夠健康容量 |
| 擴容 | 新主機建置、註冊與健康檢查都成功 |
| 圖片更新 | 避免每台 EC2 的本機副本不一致；可考慮 S3 + CloudFront |
| 告警 | 可量化 HTTP 成功率、延遲、健康目標與通知送達 |

這些是下一版的驗收計畫，並非本次已完成的測試。ALB 無法修復資料錯誤；ASG 也需要適當的健康檢查與容量設定。高可用不只是多建立幾台 EC2，而是要在故障時仍能達成服務目標。

延伸閱讀：[EC2 Auto Scaling 健康檢查](https://docs.aws.amazon.com/autoscaling/ec2/userguide/health-checks-overview.html) · [CloudFormation Stack](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/stacks.html)
