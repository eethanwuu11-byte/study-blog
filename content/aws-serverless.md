---
title: "Serverless 評論網站｜按一次愛心，Lambda 和 Fargate 各怎麼跑？"
date: 2027-01-01
description: "比較 API Gateway、Lambda 與 ALB、ECS Fargate 的請求處理方式。"
tags: [AWS, Lambda, ECS, Serverless]
---

## Serverless 對照 ①　API Gateway ＋ Lambda

**按一次愛心，API Gateway 就把這次請求交給 Lambda 函式，程式處理完便回傳結果。**

![API Gateway 叫用 Lambda 函式，透過 RDS Proxy 寫入愛心紀錄](./serverless-lambda.png)

**原本的架構遇到了什麼問題？**

即使半夜沒人按讚，自管 EC2 仍要維持服務、更新作業系統，並預留尖峰容量。

**新增這個服務能解決什麼問題？**

API Gateway 依 HTTP 方法和路徑選擇函式。Lambda 按需執行程式，AWS 管理底層主機。

**新架構又增加了哪些成本與維運風險？**

API 請求與函式執行會計費。新環境初始化可能增加延遲，並行數提高也可能耗盡資料庫連線。

### 追一個請求｜PUT /reviews/888/like

手機送出請求，API Gateway 呼叫按讚函式。函式核對身分與權限，透過 VPC 連到 RDS Proxy，再由 PostgreSQL 寫入。交易提交後，函式把結果交回 API Gateway，手機才點亮愛心。

同一個 API 也能把 `GET /reviews` 交給讀取函式。登入、新增與刪除評論可以各自分開，也可共用同一個函式，依程式維護需求決定。

## Serverless 對照 ②　ALB ＋ ECS on Fargate

**讓網站在容器裡持續監聽，ALB 把每次按讚送給一個健康的任務，Fargate 提供運算環境。**

![ALB 將按讚請求交給由 ECS 管理的 Fargate 任務](./serverless-fargate.png)

**原本的架構遇到了什麼問題？**

網站已經包成 Docker 映像檔，團隊仍要在 EC2 安裝容器執行環境、修補主機、安排容量。

**新增這個服務能解決什麼問題？**

ECS Service 維持指定的任務數量，Fargate 提供 CPU 和記憶體。網站可沿用原本的 HTTP 路由。

**新架構又增加了哪些成本與維運風險？**

常駐任務沒收到請求也會計費。仍要更新映像、配置資源、調整擴縮規則，並監控健康檢查。

### 追同一個請求｜PUT /reviews/888/like

ALB 從目標群組選一個健康的 Task。容器裡的網站收到請求，驗證權限後經 RDS Proxy 寫入主庫，再由 ALB 把成功結果傳回手機。處理完這筆，網站繼續等下一筆。

部署新版時，GitHub Actions 建置映像並推送到 ECR。部署流程以新版任務定義更新 ECS 服務，Fargate 啟動新任務。每次按讚都能直接使用已就緒的容器。

## Lambda 和 Fargate 怎麼選？先看誰在等下一筆請求

兩者都由 AWS 管理底層主機。判斷方式是看程式要怎麼啟動、何時結束，以及誰控制同時執行的數量。

### 一分鐘沒人按讚，接著連來三筆請求

**Lambda**　在圖中的同步 API 設計裡，三筆有效請求各叫用函式一次。前一筆完成後，AWS 可能重用同一個執行環境。若請求重疊，就需要更多並行容量。三次叫用不代表新建三台主機。

**Fargate**　若 ECS Service 維持兩個健康 Task，空檔仍有兩個任務在跑。ALB 把三筆請求分給它們，同一個 Task 能處理多筆。需要更多容量時，ECS Service Auto Scaling 可依指標增加任務。

### 能不能用 Docker 區分？

Lambda 也能用容器映像部署，但程式仍要遵循 Lambda 的叫用方式。Fargate 能讓網站長時間執行，也能跑一次性任務，工作結束就退出。ECS 也可搭配自管 EC2，這時主機容量仍由團隊負責。

### 怎麼估算成本和容量？

一般隨需 Lambda 主要看叫用次數、記憶體與執行時間，單次執行有逾時限制。Fargate 主要看分配的 CPU、記憶體和任務執行時間。比較相同流量下的延遲與整體費用，也要計入入口和資料庫。

### 把工作分回評論網站

**看照片**　CloudFront 命中就回傳，沒命中再取 S3 原圖。上傳後才需要的縮圖工作，可由 S3 事件觸發 Lambda。縮圖要寫到不同前綴，並避免同一版本重複處理。

**看評論**　兩種後端都能先查 Redis，再由程式向唯讀副本查詢。剛提交且必須立刻看到的資料走主庫。既有 Docker 網站若持續有流量，可先評估 ECS on Fargate。

**按愛心**　在同一筆交易中，以使用者與評論的唯一組合防重送，只有新增明細成功才讓主庫原子加一。RDS Proxy 能重用連線，無法消除熱門評論的資料列鎖。

### 流量突然湧入，先保護哪裡？

假設主庫只留 150 條連線給網站，1,000 次同時執行的函式若各開一條直連，需求就超出上限。可限制 API 速率及 Lambda 並行數，或限制 ECS 任務數與每個連線池大小。通知、縮圖等可延後的工作交給 SQS 排隊。
