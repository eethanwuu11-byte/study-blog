---
title: "Git 合併衝突｜存檔後，為什麼還要 git add？"
date: 2026-12-17
tags: [Git, GitHub, DevOps, 學習筆記]
description: "我和組員各自新增了同名的部落格名錄。從 AA 到 M，跟著 git status 看懂工作目錄、暫存區和兩次合併的方向。"
---

我把兩個人的名字都留在名錄裡，刪掉衝突符號，按下 Ctrl + S。打開 PowerShell 一看，Git 還是說這個檔案有衝突。

**檔案明明改好了，Git 還在等什麼？**

存檔會更新工作目錄裡的檔案。Git 在等我用 `git add team-blog.md` 指定「就用現在這份內容來合併」。這兩步之間的差別，用一行指令就能看見。

## 一份名錄，兩個分支

我和組員從同一個版本出發，當時專案裡只有 README。我們各自在自己的分支建立了 `team-blog.md`，各寫一筆資料。組員的 PR #1 先合進 `main`，接著我的 PR #2 就出現了衝突。

![組員先合入 main，我在自己的分支整合兩筆資料，再透過 PR 合回 main](./git-merge-history.svg)

先看圖上的 **C 和 D**。C 是我的版本，裡面只有我的名字。D 是團隊最新的版本，裡面只有組員的名字。共同起點 A 還沒有這個檔案，所以 Git 把這種情況稱為 `add/add`，雙方都新增了同一路徑。

## 先把 main 帶回我的分支

我先用 `git status` 確認沒有未提交的修改，再從團隊的主分支取得最新版本。以下用簡化的名錄重現操作，省略了網址。

```powershell
git switch main
git pull --ff-only origin main
git switch add-ethan
git merge main
```

切回 `add-ethan` 時，記事本裡又只剩我自己的名字。組員的資料還在 `main` 裡。最後一行才要求 Git 把它整合進我所在的分支。

```text
CONFLICT (add/add): Merge conflict in team-blog.md
```

我在 PowerShell 輸入 `notepad team-blog.md`，看到兩邊的內容出現在同一份檔案裡。

```text
<<<<<<< HEAD
ethan｜Cloud Infrastructure 與 DevOps
=======
組員｜雲端證照
>>>>>>> main
```

這次 `HEAD` 指向我的 `add-ethan`，所以上半段是我的內容，下半段來自 `main`。名錄要讓大家都找得到彼此的部落格，所以每人一行，兩筆都要留下。我把整段改成下面這樣，按 Ctrl + S。

```text
組員｜雲端證照
ethan｜Cloud Infrastructure 與 DevOps
```

## 存檔後，看 Git 怎麼回答

我用同一個指令，在 `git add` 前後各查一次。

```powershell
git status --short
```

```text
AA team-blog.md
```

`AA` 表示雙方都新增了這個檔案，暫存區還保留著兩邊的版本。我可以存檔很多次，Git 都會等我選定要提交的內容。

```powershell
git add team-blog.md
git status --short
```

```text
M  team-blog.md
```

現在第一欄是 `M`。暫存區已經有一份確定的整合結果。和我原本的提交 C 相比，名錄多了組員那一行。

| 剛做完的動作 | 工作目錄 | 暫存區 | 我的分支指向 |
|---|---|---|---|
| 合併遇到衝突 | 有衝突標記 | 兩邊版本待整合 | C |
| 記事本存檔 | 兩筆都保留 | 仍待確認 | C |
| git add | 兩筆都保留 | 已選定這兩筆 | C |
| git commit | 兩筆都保留 | 與新提交一致 | E |

這裡最容易漏掉一件事。就算我誤刪了組員那一行，`git add` 也會接受。所以提交前，我會再檢查一次。

```powershell
git diff --staged --check
git diff --staged
Get-Content .\team-blog.md -Encoding UTF8
```

第一行檢查這次新增的衝突標記與空白問題，第二行看準備提交的差異，最後一行讀完整名錄。我會逐筆核對兩個人的名字、網址和學習主題。如果發現漏字，修改後要再執行一次 `git add team-blog.md`。

## 我為什麼合併了兩次？

```powershell
git commit -m "解決名錄合併衝突，保留雙方部落格資料"
git push
```

**第一次，D → E。** 我在自己的分支完成合併。E 同時繼承 C 和 D，已經包含兩個人的資料。Push 後，原本的 PR #2 就會更新，組員可以直接檢查我的解法。

**第二次，E → F。** 組員重新核准後，我在 GitHub 合併 PR #2。這一步才讓團隊的 `main` 收到兩筆資料。

我最後回到自己的電腦，再拉一次主分支。

```powershell
git switch main
git pull --ff-only origin main
git log --oneline --graph --decorate -6
git status
```

第一次 Pull 拿到組員先合併的 D，第二次 Pull 拿到全組確認過的 F。這次本機顯示 `Fast-forward`，因為 D 已經是 F 的祖先，本機的 `main` 只要往前移就好。

我原本以為，兩個分支的檔案要改得一模一樣，衝突才會消失。後來看懂 E 才發現，當時 `main` 只有一筆，`add-ethan` 有兩筆，Git 已經可以合併了。**我需要確認的是，兩筆該留下的資料，有沒有一起進到下一個版本。**

## 一分鐘圖解

<video controls playsinline preload="none" poster="https://eethanwuu11-byte.github.io/study-blog/static/minute/git.jpg" src="https://eethanwuu11-byte.github.io/study-blog/static/minute/git.mp4" aria-label="解完衝突，為什麼還要 git add？，一分鐘中文旁白與繁體中文字幕" style="width:100%;height:auto;aspect-ratio:16/9;display:block;background:#122e40;border-radius:10px"></video>

<a href="https://eethanwuu11-byte.github.io/study-blog/static/minute/git.mp4" target="_blank" rel="noopener">單獨播放影片</a>　01:00 · 中文旁白 · 繁中字幕
