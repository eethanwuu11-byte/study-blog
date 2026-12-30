---
title: "Docker 容器停掉再啟動，還是同一個嗎？"
date: 2026-12-19
description: "我在同一組 Docker Compose 服務裡做了兩次操作。Web 停止再啟動，ID 沒變。Checker 名稱沒變，ID 卻換了。從這兩筆紀錄看懂 stop、start、up 和 down。"
tags: [Docker, Docker-Compose, DevOps, 學習筆記]
---

我把網站停掉，再把它開回來。Web 的容器 ID 一個字都沒變。

另一邊，我只改了 Checker 檢查網站的網址。它還叫 `cxcxc-checker`，容器 ID 卻換了。

兩個服務最後都顯示 `Up`，但有一個容器已經換過了。怎麼看出來的？

![Docker 生命週期架構圖｜Web 停止再啟動後沿用原 ID，Checker 重建後換了 ID。](./docker-lifecycle-flow.svg)

## 把兩次操作的 ID 排在一起

12 月 18 日，我在 GitHub Codespaces 跑了兩個服務。Web 用 Nginx 提供網站，Checker 則定期向 Web 發送 HTTP 請求。下面是當天記下來的容器短 ID。

| 服務 | 我做的操作 | 操作前 | 操作後 |
|---|---|---|---|
| Web | `stop` 再 `start` | `e74a22818ccd` | `e74a22818ccd` |
| Checker | 修改 `command` 再 `up -d` | `6167b7844229` | `a4aceab3bb09` |

Web 停止時，裡面的 Nginx 程序結束了。Docker 還保留著這個容器，所以我執行 `start` 時，Nginx 在原本的容器裡重新啟動。

Checker 的情況不一樣。我把檢查目標從 `localhost:8080` 改成 `cxcxc-web` 的 80 埠。這個網址寫在 Compose 的 `command` 裡。執行 `up -d` 時，Compose 偵測到設定變更，重建了 Checker，Web 則繼續運作。

**服務名稱可以沿用。要判斷容器有沒有被換掉，我會比對操作前後的 Container ID。** 如果設定和映像檔都沒變，單純再跑一次 `up -d`，通常會沿用現有容器。

## 停掉之後，怎麼找到它？

我這個專案有兩份 Compose 設定檔，所以每次都用 `-f` 指定同一份。下面這組指令適用於已啟動的練習專案，執行期間網站會短暫中斷。

```bash
# 先記下 Web 的 ID
docker compose -f compose.cxcxc.yaml ps -a -q cxcxc-web

# 停止 Web，再查看狀態和 ID
docker compose -f compose.cxcxc.yaml stop cxcxc-web
docker compose -f compose.cxcxc.yaml ps -a cxcxc-web
docker compose -f compose.cxcxc.yaml ps -a -q cxcxc-web

# 啟動 Web，第三次查看 ID
docker compose -f compose.cxcxc.yaml start cxcxc-web
docker compose -f compose.cxcxc.yaml ps -a -q cxcxc-web
```

這裡最容易漏掉的是 `-a`。預設的 `docker compose ps` 只列出執行中的容器。加上 `-a` 才看得到已停止的容器，`-q` 則只印出 ID，方便逐次比對。

這個實驗可以驗證兩件事。中間那次應該看得到 Web 處於 `Exited`，而三次查到的 ID 應該相同。

## 如果最後用的是 down 呢？

收工時，我執行了 `docker compose -f compose.cxcxc.yaml down`。這次 Web、Checker 和專案的預設網路 `cxcxc_default` 都被移除了。映像檔和專案檔案還在。

這也解釋了為什麼我下次還能把網站架起來。建置時，我已經用 `COPY` 把網站成品放進映像檔。再用同一版映像檔建立新容器，首頁可以長得一模一樣，容器 ID 卻會不同。

但如果我只在舊容器的可寫入層留了一份檔案，移除容器後，那份檔案也會跟著消失。要跨容器保留的資料，我會先確認它有掛到主機目錄或具名卷，並另外做好備份。

下次看到網站又回傳 `200`，我會把兩個問題分開看。網站能不能回應，交給 Checker 驗證。提供服務的還是不是原來那個容器，就看 ID。

延伸閱讀　[Docker 兩個容器都在運作，為什麼網站卻連不上？](https://eethanwuu11-byte.github.io/study-blog/docker-localhost)

Docker 官方文件　[stop](https://docs.docker.com/reference/cli/docker/compose/stop/) · [up](https://docs.docker.com/reference/cli/docker/compose/up/) · [ps](https://docs.docker.com/reference/cli/docker/compose/ps/) · [down](https://docs.docker.com/reference/cli/docker/compose/down/) · [資料儲存](https://docs.docker.com/engine/storage/)

## 一分鐘圖解

<video controls playsinline preload="none" poster="https://eethanwuu11-byte.github.io/study-blog/static/minute/life.jpg" src="https://eethanwuu11-byte.github.io/study-blog/static/minute/life.mp4" aria-label="重啟後，還是原來的容器嗎？，一分鐘中文旁白與繁體中文字幕" style="width:100%;height:auto;aspect-ratio:16/9;display:block;background:#122e40;border-radius:10px"></video>

<a href="https://eethanwuu11-byte.github.io/study-blog/static/minute/life.mp4" target="_blank" rel="noopener">單獨播放影片</a>　01:00 · 中文旁白 · 繁中字幕
