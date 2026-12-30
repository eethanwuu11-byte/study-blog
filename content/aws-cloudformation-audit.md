---
title: "用 CloudFormation 做攻防稽核，12 筆 P2 代表斷線 12 次嗎？"
description: "我在 Luanti 攻防演練用 Python 產生 CloudFormation 範本，部署 16 項 AWS 資源。再用 20 筆簽章收據，拆解 AWS 查詢逾時與遊戲握手的差別。"
date: 2026-12-30
tags: [AWS, CloudFormation, DevOps, SRE]
---

最後一筆收據寫著 `up`，旁邊的告警等級卻是 `P2`。

我把前一筆翻出來，才發現這兩欄各自在回答不同的問題。這一輪能連上遊戲嗎？前一輪的異常可以結案了嗎？

這次 Luanti 遊戲伺服器攻防演練，我負責 R6 監控與稽核。12 月 29 日，我用 AWS CloudFormation 部署事件稽核系統。隔天和負責外部連線測試的 R5 跑了 10 分鐘聯測。20 筆收據全都驗簽通過，卻有 12 筆標成 P2。要解讀這個結果，得先知道每一份紀錄從哪裡來。

想先看整組怎麼防守，可以從 [[luanti-defense-architecture|Luanti 防守架構｜防火牆 2 秒補回，玩家就能繼續玩嗎？]] 的架構圖開始。這篇聚焦在我負責的事件稽核和雙機聯測。

## 兩條路徑，各自看得到什麼？

![上方是 AWS 事件經 EventBridge 送到 Lambda 分級，下方是 R5 查詢 AWS 並測試遊戲連線，再由 R6 獨立驗簽。](./aws-cloudformation-paths.svg)

假設有人在 AWS 主控台按了停止執行個體，我會先查 CloudTrail 的 API 紀錄，再對照 EC2 狀態變更事件。前者能幫我追查誰用哪個身分送出請求，後者能看出主機的狀態怎麼變化。共用的雲端身分仍需要搭配交接紀錄，才能追到實際操作的人。

玩家從外面連不連得上，則由另一台電腦實測。R5 每 30 秒先向 AWS 核對身分與目標主機，通過後才嘗試遊戲握手。每一輪都寫一份帶有簽章的 JSON 收據，包含序號、時間、狀態、原因和告警等級。我在 R6 的 Windows 本機，從共用資料夾唯讀取回收據並逐筆驗簽。

**這次的 12 筆 P2 來自外部測試程式。** 雲端那套稽核系統提供另一份可以交叉比對的紀錄。

## 我把哪些東西寫進 CloudFormation？

我用 Python 的 `build.py` 組出 `r6-audit.json`。例如主機 ID 透過參數傳入，函式和規則之間則用範本內的名稱互相引用。下次換測試環境時，就能清楚看出哪些值需要替換、哪些關係要保留。

| 範本裡的資源 | 數量 | 在這個專案的工作 |
| --- | ---: | --- |
| EventBridge 規則 | 5 | 分別接收 API 操作、EC2 狀態、CloudWatch 告警、SSM 命令結果和堆疊狀態 |
| Lambda 呼叫權限 | 5 | 每條規則各有一份對應的函式呼叫權限 |
| Lambda 函式、非同步呼叫設定 | 2 | 分級事件，限制重試次數和事件有效時間 |
| IAM 角色 | 1 | 允許分類函式寫入指定的日誌與索引 |
| DynamoDB 資料表、CloudWatch 日誌群組 | 2 | 用事件 ID 建立索引，保留可供核對的日誌 |
| CloudWatch 告警 | 1 | 監看分類函式本身的執行錯誤 |

這 16 項資源都屬於稽核堆疊。既有遊戲主機由參數指定，分類函式也沒有重啟主機或修改防火牆的權限。

**[在 GitHub 閱讀完整的 r6-audit.json](https://github.com/eethanwuu11-byte/study-blog/blob/main/examples/luanti-audit/r6-audit.json)**。公開版保留全部 16 項資源與內嵌的 Lambda 程式，把環境名稱、備份路徑和告警清單改成參數，並用摘要代替機器工作階段的原始識別碼。[參數說明和離線測試](https://github.com/eethanwuu11-byte/study-blog/tree/main/examples/luanti-audit)也放在同一個資料夾，下載後就能用合成事件試跑。

### 一條規則，為什麼要寫兩個資源？

下面是從實際範本節錄的兩段設定。我省略了規則名稱、重試設定和說明欄位。`Game` 是既有主機的參數，`Classify` 是同一份範本裡的 Lambda 函式。這段需要搭配原範本的其他定義。

```json
{
  "Host": {
    "Type": "AWS::Events::Rule",
    "Properties": {
      "State": "ENABLED",
      "EventPattern": {
        "account": [{ "Ref": "AWS::AccountId" }],
        "region": [{ "Ref": "AWS::Region" }],
        "source": ["aws.ec2"],
        "detail-type": ["EC2 Instance State-change Notification"],
        "detail": { "instance-id": [{ "Ref": "Game" }] }
      },
      "Targets": [{
        "Id": "PrivateAudit",
        "Arn": { "Fn::GetAtt": ["Classify", "Arn"] }
      }]
    }
  },
  "HostAllow": {
    "Type": "AWS::Lambda::Permission",
    "Properties": {
      "Action": "lambda:InvokeFunction",
      "Principal": "events.amazonaws.com",
      "SourceArn": { "Fn::GetAtt": ["Host", "Arn"] },
      "SourceAccount": { "Ref": "AWS::AccountId" },
      "FunctionName": { "Ref": "Classify" }
    }
  }
}
```

我讀這段時會沿著兩個方向看。先看 [EventBridge 規則](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-events-rule.html)的 `Targets`，確認事件要送到哪個函式。再回頭看 [Lambda 呼叫權限](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-lambda-permission.html)的 `SourceArn`，確認允許哪條規則呼叫它。這就是表格裡有 5 條規則、又有 5 份權限的原因。

### 堆疊建好後，我怎麼驗收？

第一次部署遇到安全權杖無效，CloudFormation 最後顯示 `ROLLBACK_COMPLETE`。重新確認登入身分並核對變更集後，再次部署，16 項資源都進入 `CREATE_COMPLETE`。

接下來我做了三個檢查。

1. **該收的有沒有收到？** 用 10 筆符合條件的事件測試規則，全部命中。
2. **別台主機的事件會不會混進來？** 放入 1 筆其他主機的事件，規則成功排除。
3. **寫下來的資料能不能追溯？** 抽查 7 筆 DynamoDB 索引，每筆都能在 CloudWatch 日誌找到相同的事件 ID。其中 2 筆 API 操作也能對回 CloudTrail。

這跟我之前做的 [[ci-cd-build-test|GitHub Actions 故障實驗]] 很像。每個檢查各有範圍，知道它驗了什麼，才知道下一步該去哪裡查。

## 把 20 筆收據按時間排開

![20 輪中有 8 輪握手成功且狀態正常，7 輪 AWS 查詢失敗，5 輪握手成功但仍待確認。第 19 輪查詢失敗，第 20 輪握手成功並保留 P2。](./aws-cloudformation-rounds.svg)

我和 R5 分別清點原始檔和接收端副本，序號 01 到 20 都在，沒有重複。雙方的 HMAC-SHA256 驗簽也都通過。這回答了收據有沒有收齊、內容能否通過驗證。接下來要看每一筆測到哪一步。

| 每一輪實際發生的事 | 筆數 | 收據等級 |
| --- | ---: | --- |
| AWS 查詢失敗，這輪沒有執行遊戲握手 | 7 | P2 |
| 異常後第一次握手成功，等待再確認 | 5 | P2 |
| 握手成功，且沒有待確認的異常 | 8 | INFO |

拿第 16 到 18 輪來看，最容易理解這個規則。

- **第 16 輪**出現 `aws_read_failed`。程式無法完成目標核對，狀態記為 `unknown`。
- **第 17 輪**握手成功，狀態回到 `up`。這是異常後第一次成功，程式保留 P2，並標上 `recheck_pending`。
- **第 18 輪**再次成功，符合連續兩次的條件，才回到 INFO。

第 19 輪又遇到一次 AWS 查詢失敗。第 20 輪雖然握手成功，測試卻已到尾聲，沒有下一筆可以確認恢復。這就是開頭那筆 `up` 和 `P2` 同時出現的原因。

## 7 筆查詢失敗，能追到哪裡？

我把失敗輪次的起訖時間相減，發現其中 5 筆約 7 秒，另外 2 筆約 8.5 秒。翻回程式，每個 AWS CLI 子程序的逾時上限剛好是 7 秒。一輪裡會先查 STS 身分，再查 EC2 主機資料，所以整輪耗時可能超過單一命令的時限。

R5 後來把兩個查詢拆開計時。三輪唯讀檢查中，有一輪 STS 超過 15 秒被終止。另外兩輪的 STS 約 1.3 至 1.5 秒，EC2 約 1.45 至 1.67 秒。

這次重現了 STS 逾時。可惜原本的收據只留下 `aws_read_failed`，沒有各步驟的結束碼或例外類型。僅憑整輪耗時，還無法把原來 7 筆逐筆歸因。同期 CloudWatch 的 EC2 狀態檢查也沒有記錄到主機異常。

**我的結論是，20 輪都有收據，13 輪實際執行了握手，13 輪都成功。另 7 輪的遊戲連線狀態仍然未知。** 這份結果無法換算成玩家在這 10 分鐘裡的可用率。這次也沒有測試玩家登入和地圖載入。

下次我會先替 STS 和 EC2 分別記下步驟名稱、耗時、結束碼與錯誤類型，避免把憑證或完整回應寫進日誌。這樣再看到一筆 P2，就能從紀錄查出問題發生在哪一步。

## 一分鐘圖解

<video controls playsinline preload="none" poster="https://eethanwuu11-byte.github.io/study-blog/static/minute/audit.jpg" src="https://eethanwuu11-byte.github.io/study-blog/static/minute/audit.mp4" aria-label="12 筆 P2，斷線 12 次？，一分鐘中文旁白與繁體中文字幕" style="width:100%;height:auto;aspect-ratio:16/9;display:block;background:#122e40;border-radius:10px"></video>

<a href="https://eethanwuu11-byte.github.io/study-blog/static/minute/audit.mp4" target="_blank" rel="noopener">單獨播放影片</a>　01:00 · 中文旁白 · 繁中字幕
