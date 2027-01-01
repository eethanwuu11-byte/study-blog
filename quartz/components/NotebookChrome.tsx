import { QuartzComponentProps } from "./types"
import { FullSlug, resolveRelative } from "../util/path"

// This is a curated public navigation, not a filesystem listing. Add new
// published articles here; unlisted or private notes must never appear.
const groups: { title: string; home?: string; notes: [string, string][] }[] = [
  { title: "Linux 系統管理", home: "01linux-系統管理", notes: [] },
  { title: "Network 網路工程", home: "02network-網路工程", notes: [
    ["aws-reviews-deployment", "混合雲與 VPN"],
    ["docker-localhost", "容器網路與 localhost"],
  ] },
  { title: "AWS 雲端架構", home: "03cloud-雲端架構", notes: [
    ["aws-a06-availability", "經典與高可用架構"],
    ["aws-reviews", "高併發評論網站"],
    ["aws-serverless", "Lambda 與 Fargate"],
    ["aws-reviews-deployment", "ECS、微服務、混合雲"],
    ["aws-rds-postgresql-optimization", "PostgreSQL 效能與權限"],
    ["saa和ace差在哪", "SAA 與 ACE"],
  ] },
  { title: "DevOps 部署與自動化", home: "04devops", notes: [
    ["git-merge-conflict", "Git 合併衝突"],
    ["ci-cd-build-test", "CI/CD 故障實驗"],
    ["docker-localhost", "Docker 容器網路"],
    ["docker-lifecycle", "Docker 容器生命週期"],
    ["github-docker-aws", "GitHub → Docker → AWS"],
    ["三站筆記", "版本推送與發布"],
    ["我的學習部落格會怎麼運作", "部落格發布流程"],
  ] },
  { title: "SRE 可靠性與資安", home: "05實作專案", notes: [
    ["aws-rds-pitr", "RDS 百萬筆資料復原"],
    ["luanti-defense-architecture", "Luanti 自動防守"],
    ["aws-cloudformation-audit", "CloudFormation 攻防稽核"],
  ] },
  { title: "關於我", notes: [["關於我", "學習方向與經歷"]] },
]

export function NotebookNav({ fileData, allFiles }: QuartzComponentProps) {
  const current = fileData.slug!
  const available = new Set((allFiles ?? []).map((file) => file.slug))
  const home = resolveRelative(current, "index" as FullSlug)
  const content = () => groups.map(({ title, home: anchor, notes }) => {
    const visible = notes.filter(([slug]) => available.has(slug as FullSlug))
    if (!visible.length) {
      return anchor ? <a class="notebook-nav-topic" href={home + "#" + anchor}>{title}</a> : null
    }
    return (
      <details class="notebook-nav-group" open={visible.some(([slug]) => slug === current)}>
        <summary>{title}</summary>
        <ul>
          {visible.map(([slug, label]) => (
            <li><a class="notebook-nav-link" aria-current={slug === current ? "page" : undefined}
              href={resolveRelative(current, slug as FullSlug)}>{label}</a></li>
          ))}
          {anchor && <li><a class="notebook-nav-link notebook-nav-overview" href={home + "#" + anchor}>章節總覽</a></li>}
        </ul>
      </details>
    )
  })
  return <>
    <nav class="notebook-nav notebook-nav-desktop" aria-label="技術分類">
      <h2>技術分類</h2>{content()}
    </nav>
    <details class="notebook-nav-mobile">
      <summary>技術分類</summary><nav aria-label="技術分類">{content()}</nav>
    </details>
  </>
}

export function NotebookSummary({ fileData }: QuartzComponentProps) {
  if (fileData.slug === "index" || !fileData.relativePath || fileData.slug?.startsWith("tags/")) return null
  const summary = fileData.frontmatter?.description
  return summary ? <aside class="notebook-summary" aria-label="一句話摘要"><span>核心概念</span><p>{summary}</p></aside> : null
}
