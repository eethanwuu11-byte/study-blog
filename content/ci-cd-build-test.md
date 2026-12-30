---
title: "GitHub Actions 兩次紅燈：少一個引號，和少一行 title，差在哪裡？"
description: "我在 Quartz 部落格做了兩次故障實驗。從原始 Log、Git 差異與修復後的執行結果，找出 Build 和 Test 各自能攔住什麼。"
date: 2026-12-28
tags: [DevOps, GitHub-Actions, Quartz, CI-CD]
---

我在一篇文章的標題少打了一個雙引號，整個網站建置失敗。接著我做了個更徹底的實驗，直接把另一篇文章的標題整行拿掉。這一次，Quartz 居然建置成功了。

那為什麼兩次都沒部署？

2026 年 12 月 16 日，我在自己的學習部落格做了這兩次故障演練。中間我改過一次 GitHub Actions 工作流程。把兩次的執行結果排在一起，答案就很清楚。

| 我改了什麼 | Build | Test | Deploy |
| --- | --- | --- | --- |
| 標題少一個結尾引號 | 失敗 | 當時未設置 | 跳過 |
| 補回引號 | 通過 | 當時未設置 | 通過 |
| 加入檢查後，新增一篇沒有 title 的文章 | 通過 | 失敗 | 跳過 |
| 補上 title | 通過 | 通過 | 通過 |

## 先看架構，哪個工作決定能不能上線？

文章開頭兩條 `---` 之間的區塊叫 Front Matter。我用 YAML 在裡面填標題和日期。推送到 main 後，GitHub Actions 會取出這個版本，安裝依賴與外掛，再交給 Quartz 產生靜態網頁。

![第一版由 Build 直接接 Deploy，第二版加入 Test。缺引號與缺 title 分別在不同階段攔下部署。](./ci-cd-build-test-flow.svg)

圖中兩條版本路徑發生在不同時間。第一版的 Deploy 等 Build 成功就能執行。第二版在中間加了 Test，透過 `needs: build` 和 `needs: test` 指定先後順序。

我最容易混淆的是圖裡的兩份資料。Build 上傳的是 `public/` 裡的網站成品。Test 另外取出同一版原始碼，讀的是 `content/` 裡的 Markdown。**成品已經產生，仍然可能因為原稿缺欄位而無法發布。**

## 案例一｜錯誤指向第 3 行，我卻改了第 2 行

### 1. 發現問題

我推送了 [30709dde](https://github.com/eethanwuu11-byte/study-blog/commit/30709ddeeb83d431804532a427ec97de4e531c9f)，打開 [Actions 失敗紀錄](https://github.com/eethanwuu11-byte/study-blog/actions/runs/49761114489)。Build 亮紅燈，Deploy 顯示 skipped。我先點進失敗的 Build，找到這兩行。

```text
Failed to process markdown `content/練習壞掉.md`: Invalid frontmatter: deficient indentation (3:1)
Process completed with exit code 1.
```

最後一行只告訴我指令失敗。上一行才給了我檔名、解析失敗的區塊，以及解析器發現異常的位置。

### 2. 定位原因

我打開那次提交的檔案，從第 3 行往上一行看。

```yaml
---
title: "壞掉的標題
date: 2026-12-16
---
```

第 3 行的 `date` 看起來沒有多餘空格。第 2 行卻開了一個雙引號，一直到換行都沒關上。解析器讀到下一行才報錯。如果我只盯著 indentation 調整日期的縮排，就會漏掉前一行的問題。

### 3. 修復

我在 [d847baab](https://github.com/eethanwuu11-byte/study-blog/commit/d847baab7e00b1a844fb62f1042d953500bbb9a3) 只補了一個字元，保留日期與內文，讓這次修正的效果可以單獨驗證。

```diff
-title: "壞掉的標題
+title: "壞掉的標題"
```

### 4. 驗收

[修復後的執行紀錄](https://github.com/eethanwuu11-byte/study-blog/actions/runs/49761640723) 顯示 Build 和 Deploy 都成功。確認原本那篇文章能通過後，我才在 [2e66b890](https://github.com/eethanwuu11-byte/study-blog/commit/2e66b890a0fe2280301f951e69074ac5e5128953) 刪除練習檔。先修再刪，才能證明補上引號確實解決了問題。

## 案例二｜整行標題都拿掉，Build 怎麼還會過？

### 1. 先建立正常基準

我在 [f7ae0bbd](https://github.com/eethanwuu11-byte/study-blog/commit/f7ae0bbd17fbb81b5695a27ebbeffd43154d81ed) 修改 `.github/workflows/deploy.yml`，加上「每篇都要有 title 和 date」這一步。先讓原有文章跑完一次，[三個工作全部通過](https://github.com/eethanwuu11-byte/study-blog/actions/runs/49762974440)，再加入這篇刻意漏掉標題的 [練習文章](https://github.com/eethanwuu11-byte/study-blog/commit/35e1640c0adda0874ca105339ff3df0f0005fb21)。

```yaml
---
date: 2026-12-16
---
```

### 2. 找出第一個失敗的工作

[這次的 Actions 紀錄](https://github.com/eethanwuu11-byte/study-blog/actions/runs/49763186915) 顯示 Build 成功、Test 失敗、Deploy 跳過。我直接打開 Test，看見自己寫的錯誤訊息。

```text
缺 title：content/練習沒標題.md
Process completed with exit code 1.
```

只有日期的 YAML 仍能被這次的 Quartz 建置接受。每篇必須填寫標題，是我另外加上的部落格規則。下面是當時工作流程實際執行的檢查。

```bash
find content -name '*.md' | while read -r f; do
  grep -q '^title:' "$f" || { echo "缺 title：$f"; exit 1; }
  grep -q '^date:' "$f" || { echo "缺 date：$f"; exit 1; }
done
```

它會逐檔尋找以 `title:` 和 `date:` 開頭的行。一旦找不到，就印出出錯的檔名，回傳失敗狀態。Deploy 依賴 Test 成功，所以這次沒有繼續發布。

### 3. 修復

我在 [5b62d1f5](https://github.com/eethanwuu11-byte/study-blog/commit/5b62d1f5a441ad438b46ee25225a3a3ccf8db010) 補上標題，也順手更新了練習內文。下面只列出與檢查有關的部分。

```diff
 ---
+title: "補上的標題"
 date: 2026-12-16
 ---
```

### 4. 驗收

我分兩次確認結果。第一次看[補標題後的執行紀錄](https://github.com/eethanwuu11-byte/study-blog/actions/runs/49763427841)，文章還在，Build、Test、Deploy 都通過。第二次看[刪除練習文章後的紀錄](https://github.com/eethanwuu11-byte/study-blog/actions/runs/49763467393)，三個工作仍然通過。

這裡能確認的是部署工作成功。若要驗收讀者實際看到的內容，我還會在刪除測試頁前開啟網站，核對頁面標題、首頁連結和更新版本。這次保留的紀錄沒有涵蓋這一步。

## 綠燈還漏掉了什麼？

假設文章開頭只有一行 `title:`，冒號後面完全空白。照上面的程式，它仍會通過標題檢查。甚至正文範例裡剛好有一行以 `title:` 開頭，也可能被當成合格。

下一步我會把檢查範圍限縮到 Front Matter，用 YAML 解析器讀出欄位，再驗證標題去掉空白後仍有內容、日期也確實有效。這些是後續改進，當天的 Test 只檢查行首。

## 下次遇到紅燈，我會這樣查

1. **先核對版本。** 從出錯的 commit 打開對應執行紀錄，避免讀到後來修好的版本。
2. **找第一個失敗的工作。** 若 Deploy 顯示 skipped，先看它在等哪個上游工作。
3. **從具體錯誤回到檔案。** 解析錯誤連前一行一起看。自訂錯誤就回到工作流程，找出印出那句話的條件。
4. **保留出錯樣本，修復後再跑。** 先證明同一篇文章能通過，再清理練習檔。
5. **把部署與讀者驗收分開。** 前者看 Actions，後者實際打開頁面核對。

兩次畫面最後都寫著 `exit code 1`。真正幫我找到答案的，是往上多讀一行，看看哪個程式在讀哪一份檔案，又是哪條規則讓它停下來。

## 一分鐘圖解

<video controls playsinline preload="none" poster="https://eethanwuu11-byte.github.io/study-blog/static/minute/ci.jpg" src="https://eethanwuu11-byte.github.io/study-blog/static/minute/ci.mp4" aria-label="兩次紅燈，先查哪裡？，一分鐘中文旁白與繁體中文字幕" style="width:100%;height:auto;aspect-ratio:16/9;display:block;background:#122e40;border-radius:10px"></video>

<a href="https://eethanwuu11-byte.github.io/study-blog/static/minute/ci.mp4" target="_blank" rel="noopener">單獨播放影片</a>　01:00 · 中文旁白 · 繁中字幕
