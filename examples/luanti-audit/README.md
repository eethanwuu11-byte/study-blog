# Luanti 攻防演練的 R6 稽核範本

[完整 CloudFormation JSON](./r6-audit.json) · [離線測試](./test_template.py) · [稽核與雙機聯測筆記](https://eethanwuu11-byte.github.io/study-blog/aws-cloudformation-audit) · [第四組防守架構圖](https://eethanwuu11-byte.github.io/study-blog/luanti-defense-architecture)

這是演練用稽核堆疊的公開版。**一個 JSON 檔就包含全部 16 項資源與 Python 分類器**，不需要原本的產生器、私有 ZIP 或外部 Lambda 程式碼。機器身分改存摘要，部署環境的名稱、物件路徑與告警名單由使用者提供。這份範本只建立 R6 稽核層，遊戲主機、備份、CloudTrail、外部探測和修復流程都由其他系統提供。

## 先用合成事件測試

把 `r6-audit.json` 和 `test_template.py` 放在同一個目錄。下列命令使用 Python 3.11 或更新版本的標準函式庫，無須 AWS 憑證。測試會執行範本中的 Python 程式，請先閱讀你下載的版本。

```sh
python -m json.tool r6-audit.json --no-ensure-ascii
python test_template.py
```

第一行會印出整份範本。第二行以合成事件和記憶體中的模擬資料表跑 12 項測試，包含事件來源、其他主機排除、P1／P2 分級、身分遮蔽、刪除標記、權限和事件 ID 去重。測試不會建立資源或發送通知。

## 如何讀這份範本

| 邏輯名稱 | 數量 | 用途 |
| --- | ---: | --- |
| `AuditAPI`、`Host`、`Alarms`、`Commands`、`Deployment` | 5 | EventBridge 接收指定 API、EC2 狀態、告警、SSM 命令狀態和本堆疊事件 |
| 每條規則對應的 `Allow` | 5 | 依帳號和來源規則 ARN 授權呼叫 Lambda |
| `Classify`、`BoundedRetries` | 2 | 分級、限制非同步重試與事件有效時間 |
| `Writer` | 1 | 只允許寫入專用資料表、建立日誌串流及寫入日誌 |
| `Audit`、`PrivateLog` | 2 | DynamoDB 條件寫入防止重複，CloudWatch Logs 保存事件摘要 |
| `Errors` | 1 | 偵測分類函式錯誤，沒有對外通知動作 |

想直接讀 Python，可以在範本目錄執行下列命令。它會依 [Fn::Join](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/intrinsic-function-reference-join.html) 的分隔符還原 [ZipFile](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-properties-lambda-function-code.html) 內的原始碼並印出。

```sh
python -c "import json, pathlib; t=json.loads(pathlib.Path('r6-audit.json').read_text(encoding='utf-8')); sep,lines=t['Resources']['Classify']['Properties']['Code']['ZipFile']['Fn::Join']; print(sep.join(lines))"
```

## 需要自行提供的 10 個參數

所有參數都沒有預設值。下表的範例名稱只用來說明格式。請在自己的環境提供值，避免將實際部署參數、收據或稽核紀錄提交到公開儲存庫。

| 參數 | 用途 |
| --- | --- |
| `Game`、`Nic`、`Group` | 依序為要監看的 EC2 執行個體、網路介面、安全群組 ID，使用 17 碼十六進位尾碼 |
| `Backup` | 既有 S3 儲存貯體名稱，不含 `s3://` |
| `Trail` | 既有 CloudTrail 追蹤名稱，不含 ARN |
| `WorldKey`、`TestKey` | 兩個不同的 S3 物件鍵，例如 `maps/save.zip` 和 `checks/sample.txt`。只填路徑，兩者皆非密鑰 |
| `RulePrefix` | 限定要稽核的 EventBridge 規則名稱前綴。若只監看這個堆疊，使用堆疊名稱加上尾端的 `-`，例如 `demo-audit-` |
| `P1Alarms`、`P2Alarms` | 各填至少一個既有 CloudWatch 告警名稱。以半形逗號分隔、不加空格，例如 `example-lag,example-gap`。兩份名單不要重複，分類器自己的錯誤告警會自動列入 P1 |

兩份告警名單同時供 EventBridge 和 Lambda 使用。規則收到的 API 事件會再經分類器核對資源範圍。若要辨識 S3 物件刪除，請先確認既有追蹤涵蓋目標物件的 [CloudTrail 資料事件](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/logging-data-events-with-cloudtrail.html)。這個堆疊不修改追蹤設定。

## 驗證和使用範圍

- 公開版已通過 AWS [ValidateTemplate](https://docs.aws.amazon.com/AWSCloudFormation/latest/APIReference/API_ValidateTemplate.html) 及 12 項離線測試。原演練堆疊曾成功建立 16 項資源，公開版沒有另外部署，也未跑 cfn-lint 或 cfn-guard。
- 使用一般 AWS 商業區域，為同一帳號、同一區域的事件設計。選短而唯一的堆疊名稱，例如 `demo-audit`。建立前先核對變更集，範本包含 IAM 角色，需要 `CAPABILITY_IAM`。
- 分類器不會開關 EC2、修改防火牆、復原備份或將訊息傳到外部。工作階段摘要僅供關聯，無法單獨辨識操作人。執行中的事件 ID、告警名稱與日誌仍屬內部資料。
- 日誌保留 14 天，資料表索引的 TTL 設在收件後 14 天。資料表與日誌群組均設定 [Retain](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-attribute-deletionpolicy.html)。刪除堆疊後這兩項資源仍會保留，請另行管理存取、保存期限與費用。
