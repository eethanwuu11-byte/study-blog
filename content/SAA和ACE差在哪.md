---
title: "SAA 和 ACE 差在哪：我的讀後筆記"
date: 2026-12-16
tags: [雲端證照, AWS, GoogleCloud]
description: "比較 AWS SAA 與 Google Cloud ACE 的能力重點與學習順序。"
---

## 一、學了什麼

閱讀這篇文章後，我認為雲端證照真正的價值，不只是取得求職資格，而是建立一套完整的雲端架構思維。

AWS SAA 偏重解決方案的架構設計，需要考量安全性、可靠性、效能與成本之間的取捨。

Google Cloud ACE 則偏重實際部署、資源管理、監控與日常維運。

AWS AIF 著重 AI 應用、風險管理及治理，適合需要規劃或管理 AI 應用的人員。

三張證照雖然定位不同，但共同目標都是讓使用者能夠理解、管理及控制技術系統。

## 二、證照背後的核心能力

我將雲端工程理解為以下流程：

需求分析 → 架構設計 → 資源部署 → 安全控管 → 監控維運 → 持續改善。

真正的雲端工程師不應該只是記住服務名稱與操作指令，而是要理解：

- 為什麼需要這個服務？
- 服務之間如何連接？
- 系統發生故障時如何排查？
- 如何在成本、安全性與效能之間取得平衡？
- 部署失敗時如何安全復原？

能夠回答這些問題，才代表真正理解系統架構。

## 三、卡在哪／怎麼解決

我目前正在學習 Linux、Cisco 網路、AWS、Docker、Kubernetes 與 Git。

過去學習不同技術時，容易將它們視為獨立的工具。但透過這篇文章，我開始理解這些技術其實是同一套基礎架構的不同組成部分。

Linux 提供作業系統環境，網路負責服務之間的通訊，Docker 提供容器化能力，Kubernetes 負責容器編排，而 Git 與 CI/CD 則負責版本控制及自動化部署。

我的學習方式應該從整體架構出發，再逐步理解每個技術元件，而不是單純背誦指令。

## 四、AI 時代的工程師價值

隨著 AI Agent 能夠協助撰寫程式、設定基礎架構與執行部署，工程師的角色也會逐漸改變。

AI 可以協助執行任務，但人仍然必須具備判斷能力，包括權限是否合理、架構是否安全、成本是否可控，以及部署失敗後能否復原。

以我自己建立的學習部落格為例，我已經實作私人知識庫自動備份、GitHub Actions、Pull Request、人工發布核准及 GitHub Pages 部署。

這讓我理解，自動化並不代表完全放棄人工控制，而是將重複性工作交給系統，並在重要環節保留人的審查與決策權。

## 五、我的學習與職涯規劃

考量未來希望朝 Cloud Engineer、DevOps、SRE 與 Cloud Security 發展，我會優先建立 AWS SAA 所要求的架構設計能力。

接著透過實際專案，強化自動化部署、基礎架構管理、監控、故障排除與安全控管能力。

## 遠端版本控制實作心得

Git Push 將本機版本推送至 GitHub。
Git Fetch 取得遠端最新的版本資訊。
Git Pull 取得並整合遠端修改。

透過分散式版本控制，我可以在不同設備上
管理同一份學習筆記，並維持版本一致性。

## 一分鐘圖解

<video controls playsinline preload="none" poster="https://eethanwuu11-byte.github.io/study-blog/static/minute/cert.jpg" src="https://eethanwuu11-byte.github.io/study-blog/static/minute/cert.mp4" aria-label="SAA 和 ACE，先學哪一個？，一分鐘中文旁白與繁體中文字幕" style="width:100%;height:auto;aspect-ratio:16/9;display:block;background:#122e40;border-radius:10px"></video>

<a href="https://eethanwuu11-byte.github.io/study-blog/static/minute/cert.mp4" target="_blank" rel="noopener">單獨播放影片</a>　01:00 · 中文旁白 · 繁中字幕
