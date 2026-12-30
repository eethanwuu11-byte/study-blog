---
title: "Docker 兩個容器都在運作，為什麼網站卻連不上？"
date: 2026-12-19
tags: [Docker, Docker-Compose, Networking, DevOps, 學習筆記]
description: "同一個 localhost:8080，主機拿到 HTTP 200，容器裡的 curl 卻印出 000。我用三次請求找出原因，再停掉 Web 做了兩次故障演練。"
---

我在 GitHub Codespaces 用 Docker Compose 跑了兩個容器。一個叫 Web，裡面是 Nginx。另一個叫 Checker，每次檢查完網站後等 10 秒，再檢查一次。

兩個容器都顯示 `Up`。我在終端機測網站，得到 `200 OK`。切到 Checker 的日誌，卻看到一排 `000`。

最讓我困惑的是，**我在兩邊填的網址一模一樣，都是 `http://localhost:8080/healthz`。**

## 同一個網址，兩個起點

我把請求畫出來，才發現自己一直站在主機的角度看網路。

![主機透過 8080 連到 Web 的 80。Checker 用 localhost 只會回到自己，改用 cxcxc-web 的 80 才能連到 Web。](./docker-localhost-paths.svg)

我的 Compose 設定把 Web 的連接埠寫成 `8080:80`。左邊的 8080 是主機對外提供的入口，右邊的 80 是 Nginx 在容器內監聽的埠。

這次兩個容器各有自己的網路環境。從 Codespaces 主機連 `localhost:8080`，請求能透過埠轉送抵達 Web。換成 Checker 發出請求，`localhost` 就指向 Checker 自己。它在自己的 8080 找網站，當然找不到。

我需要把 Checker 要查的網址改成 `http://cxcxc-web/healthz`。兩個服務在同一個 Compose 網路，能用服務名稱找到對方。HTTP 預設走 80，剛好是 Nginx 監聽的埠。

## 用三次請求找出差在哪裡

下面把排查整理成三個對照。指令都從 Codespaces 的終端機輸入。加了 `docker exec cxcxc-checker`，後面的 curl 就會在 Checker 裡執行。

```bash
# ① 主機 → 主機發布的 8080
curl -i http://localhost:8080/healthz

# ② Checker → Checker 自己的 8080，重現原本的錯誤
docker exec cxcxc-checker curl -v http://localhost:8080/healthz

# ③ Checker → Web 的 80
docker exec cxcxc-checker curl -v http://cxcxc-web/healthz
```

第三種連法成功時，終端機留下這幾行紀錄。

```text
* Host cxcxc-web:80 was resolved.
* IPv4: 172.19.0.3
* Established connection to cxcxc-web (172.19.0.3 port 80) from 172.19.0.2 port 43204
< HTTP/1.1 200 OK
```

這四行可以分三步讀。

1. **名稱解析**　`cxcxc-web` 在當次實驗解析為 `172.19.0.3`。重建後 IP 可能改變，所以我在設定裡保留服務名稱。
2. **TCP 連線**　Checker 從 `172.19.0.2:43204` 連到 Web 的 `172.19.0.3:80`。43204 是這次用戶端使用的來源埠。這條路徑沒有經過主機發布的 8080。
3. **HTTP 回應**　Nginx 回了 `200 OK`。這只驗證了 `/healthz`。如果我要確認剛寫的文章已上線，還得打開那篇文章，找一段只有新版本才有的文字。

我原先用 `curl -s -o /dev/null -w "%{http_code}"` 只留下回應碼。**`000` 是 curl 沒拿到 HTTP 回應碼時顯示的值。** DNS 查詢失敗、TCP 連不上，都可能看到它。排查時換成 `-v`，才能看出請求停在哪一步。

## 改完設定，怎麼知道 Checker 真的有用？

我把 Compose 檔案裡的檢查網址改好，再套用設定。這個專案有兩份 Compose 檔，所以我用 `-f` 指定本次實驗那一份。

```bash
docker compose -f compose.cxcxc.yaml up -d
docker compose -f compose.cxcxc.yaml logs --tail 5 cxcxc-checker
```

看到 `200` 後，我又想到一個問題。**如果網站真的停了，Checker 看得出來嗎？**

我在自己的練習環境只停掉 Web，讓 Checker 繼續跑，之後手動啟動 Web。做了兩輪，日誌都出現 `200 → 000 → 200`。

| 12 月 18 日實驗 | 首次 000 | 連續失敗 | 首次恢復 200 | 兩筆觀察間隔 |
|---|---|---|---|---|
| 第一次 | 14:23:01 | 2 次 | 14:23:21 | 約 20 秒 |
| 第二次 | 14:29:41 | 3 次 | 14:30:11 | 約 30 秒 |

第一次最後一筆正常紀錄是 14:22:50。到 14:23:01，Checker 才第一次發現連不上。Web 可能在這兩次取樣之間的任何一刻停下來，恢復也有相同的時間差。所以表裡的 20 秒和 30 秒只能描述觀察間隔，不能直接拿來算實際停機時間。

## 下次再看到 localhost

我會先把游標移到指令最前面，看清楚是誰在執行 curl。

這次只差一段 `docker exec cxcxc-checker`，同一個網址就換了目的地。下次看到兩個容器都顯示 `Up`，我會先從真正發出請求的那個容器測一次，再決定要查 DNS、連接埠，還是網頁內容。

## 一分鐘圖解

<video controls playsinline preload="none" poster="https://eethanwuu11-byte.github.io/study-blog/static/minute/network.jpg" src="https://eethanwuu11-byte.github.io/study-blog/static/minute/network.mp4" aria-label="兩個容器都啟動，怎麼連不上？，一分鐘中文旁白與繁體中文字幕" style="width:100%;height:auto;aspect-ratio:16/9;display:block;background:#122e40;border-radius:10px"></video>

<a href="https://eethanwuu11-byte.github.io/study-blog/static/minute/network.mp4" target="_blank" rel="noopener">單獨播放影片</a>　01:00 · 中文旁白 · 繁中字幕
