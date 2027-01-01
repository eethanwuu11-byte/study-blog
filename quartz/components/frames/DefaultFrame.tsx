import { PageFrame, PageFrameProps } from "./types"
import HeaderConstructor from "../Header"
import { NotebookNav, NotebookSummary } from "../NotebookChrome"

const Header = HeaderConstructor()

/**
 * The default page frame — three-column layout with left sidebar, center
 * content (header + body + afterBody), and right sidebar, followed by a footer.
 *
 * This is the original Quartz layout, extracted from renderPage.tsx.
 */
export const DefaultFrame: PageFrame = {
  name: "default",
  render({
    componentData,
    header,
    beforeBody,
    pageBody: Content,
    afterBody,
    left,
    right,
    footer,
    sidebars,
  }: PageFrameProps) {
    const notebook = componentData.cfg?.pageTitle === "Ethan｜Engineering Notebook"
    return (
      <>
        <aside class="left sidebar" data-sidebar-mode={sidebars?.left ?? "fit"}>
          {left.map((BodyComponent) => (
            <BodyComponent {...componentData} />
          ))}
          {notebook && left.length > 0 && <NotebookNav {...componentData} />}
        </aside>
        <main class="center">
          <div class="page-header">
            <Header {...componentData}>
              {header.map((HeaderComponent) => (
                <HeaderComponent {...componentData} />
              ))}
            </Header>
            <div class="popover-hint">
              {beforeBody.map((BodyComponent) => (
                <BodyComponent {...componentData} />
              ))}
              {notebook && <NotebookSummary {...componentData} />}
            </div>
          </div>
          <Content {...componentData} />
          <hr />
          <div class="page-footer">
            {afterBody.map((BodyComponent) => (
              <BodyComponent {...componentData} />
            ))}
          </div>
        </main>
        <aside class="right sidebar" data-sidebar-mode={sidebars?.right ?? "fit"}>
          {right.map((BodyComponent) => (
            notebook && (BodyComponent.name === "Graph" || BodyComponent.displayName === "Graph") ? (
              <div class="notebook-graph-fold">
                <button type="button" class="notebook-graph-toggle" aria-expanded="false" aria-controls="notebook-graph-content">
                  知識關聯圖 <span aria-hidden="true">▸</span>
                </button>
                <div id="notebook-graph-content" class="notebook-graph-content" inert aria-hidden="true">
                  <BodyComponent {...componentData} />
                </div>
              </div>
            ) : <BodyComponent {...componentData} />
          ))}
        </aside>
        {footer.map((FooterComponent) => (
          <FooterComponent {...componentData} />
        ))}
      </>
    )
  },
}
