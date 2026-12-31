---
title: "從 GitHub 到 AWS 的 Docker 部署"
date: 2026-12-31
description: "GitHub 管程式碼，Docker Hub 管映像檔，EC2 負責執行，AWS 負責提供網路、儲存、資料庫與監控。"
tags: [DevOps, Docker, GitHub-Actions, AWS]
---

GitHub 管程式碼，Docker Hub 管映像檔，EC2 負責執行，AWS 負責提供網路、儲存、資料庫與監控。

![網站部署架構圖。GitHub Actions 測試並建置映像檔，推送至 Docker Hub，再由 EC2 拉取並啟動容器。圖中也標示瀏覽器、S3、RDS 與監控服務的連線。](./github-docker-aws-flow.png)
