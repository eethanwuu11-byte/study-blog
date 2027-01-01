---
title: Ethan's Engineering Notebook
date: 2026-12-17
---

<section class="pixel-hero" aria-label="工程冒險手冊">
<div class="pixel-hero-copy"><p class="notebook-eyebrow" id="cloud-infrastructure--devops">ENGINEERING QUEST LOG</p><strong class="pixel-hero-title">雲端工程冒險手冊</strong><p>從網路、Linux 到 AWS、DevOps 與 SRE。紀錄實作、架構圖、故障排除和驗收成果。</p><span class="pixel-hero-status">◆　SELECT YOUR QUEST</span></div>
<img class="pixel-hero-art" alt="原創像素風的伺服器、終端機與資料傳輸路徑" src="./static/notebook-pixel/hero.svg">
</section>

<div class="pixel-world-menu" aria-label="技術地圖">
<a href="#01linux-系統管理"><span>01</span>Linux</a>
<a href="#02network-網路工程"><span>02</span>Network</a>
<a href="#03cloud-雲端架構"><span>03</span>AWS</a>
<a href="#04devops"><span>04</span>DevOps</a>
<a href="#05實作專案"><span>05</span>SRE</a>
</div>

## 精選實作

<div class="project-grid">
<a class="project-card" href="./aws-rds-pitr"><span class="project-icon pixel-db" aria-hidden="true"></span><span class="project-kicker">QUEST 01 · DATABASE / SRE</span><strong>RDS 百萬筆資料復原</strong><span class="project-stat">1,000,003 筆</span><span>模擬刪表、PITR 還原、資料驗收。</span><span class="project-action">查看實作 →</span></a>
<a class="project-card" href="./luanti-defense-architecture"><span class="project-icon pixel-shield" aria-hidden="true"></span><span class="project-kicker">QUEST 02 · RESILIENCE</span><strong>Luanti 自動防守</strong><span class="project-stat">2 秒回補</span><span>防火牆回補、備份還原與跨組驗收；不等同服務已恢復。</span><span class="project-action">查看實作 →</span></a>
<a class="project-card" href="./github-docker-aws"><span class="project-icon pixel-terminal" aria-hidden="true"></span><span class="project-kicker">QUEST 03 · DEVOPS / CI-CD</span><strong>Docker 部署流程</strong><span class="project-stat">GitHub → AWS</span><span>程式碼、映像檔、EC2 與監控的部署架構。</span><span class="project-action">查看架構 →</span></a>
</div>

## 技術學習路線

---

## 01｜Linux 系統管理

- Linux 基礎操作
- 使用者與權限管理
- Shell Script
- 系統故障排除

## 02｜Network 網路工程

- TCP/IP
- VLAN
- Routing
- OSPF
- VPN
- Cisco Packet Tracer

## 03｜Cloud 雲端架構

- AWS
- Google Cloud
- [[SAA和ACE差在哪|SAA 和 ACE 差在哪]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/cert.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，SAA 和 ACE，先學哪一個？">1 分鐘影片</a>

- [[aws-rds-pitr|AWS RDS 災難復原：救回 1,000,003 筆評論]]
- [[aws-a06-availability|AWS A06 課程網站：從 CloudFormation 到高可用設計]]
- [[aws-rds-postgresql-optimization|PostgreSQL 百萬筆評論：最小權限、索引與鎖定排查]]
- [[aws-reviews|高併發評論網站｜看照片、看評論、按愛心分別怎麼走？]]
- [[aws-serverless|Serverless 評論網站｜Lambda 和 Fargate 怎麼選？]]
- [[aws-reviews-deployment|評論網站實戰｜ECS 部署、微服務分流與混合雲斷線處理]]

## 04｜DevOps

- [[git-merge-conflict|Git 合併衝突｜存檔後，為什麼還要 git add？]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/git.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，解完衝突，為什麼還要 git add？">1 分鐘影片</a>
- [[ci-cd-build-test|GitHub Actions 兩次紅燈：少一個引號，和少一行 title，差在哪裡？]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/ci.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，兩次紅燈，先查哪裡？">1 分鐘影片</a>
- [[docker-localhost|Docker 兩個容器都在運作，為什麼網站卻連不上？]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/network.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，兩個容器都啟動，怎麼連不上？">1 分鐘影片</a>
- [[docker-lifecycle|Docker 容器停掉再啟動，還是同一個嗎？]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/life.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，重啟後，還是原來的容器嗎？">1 分鐘影片</a>
- [[github-docker-aws|從 GitHub 到 AWS 的 Docker 部署]]
- Kubernetes
- Terraform

## 05｜實作專案

<a class="village-banner" href="https://eethanwuu11-byte.github.io/study-blog/static/luanti-lab.html" target="_blank" rel="noopener" aria-label="直接玩方塊村守備隊，另開分頁"><span class="village-view" aria-hidden="true"></span><span class="village-bar"><span class="village-copy"><strong>方塊村守備隊</strong><span>同時調度 R1～R6，挑戰十分鐘生存或線上雙人對戰。</span></span><span class="village-go">直接開玩　→</span></span></a>

- [[luanti-defense-architecture|Luanti 防守架構｜防火牆 2 秒補回，玩家就能繼續玩嗎？]] <a class="minute-badge village-link" href="https://eethanwuu11-byte.github.io/study-blog/static/luanti-lab.html" target="_blank" rel="noopener">互動遊戲</a>
- [[aws-cloudformation-audit|用 CloudFormation 做攻防稽核，12 筆 P2 代表斷線 12 次嗎？]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/audit.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，12 筆 P2，斷線 12 次？">1 分鐘影片</a>
- [[我的學習部落格會怎麼運作]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/notes.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，一篇私人筆記，怎麼變成公開文章？">1 分鐘影片</a>
- [[三站筆記]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/pipeline.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，按下推送之後，網站怎麼更新？">1 分鐘影片</a>

---

## About Me

[[關於我]] <a class="minute-badge" href="https://eethanwuu11-byte.github.io/study-blog/static/minute/about.mp4" target="_blank" rel="noopener" aria-label="播放一分鐘影片，我怎麼學雲端工程？">1 分鐘影片</a>
