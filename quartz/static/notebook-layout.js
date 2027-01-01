// Event delegation keeps the graph toggle working after Quartz SPA navigation.
if (!window.ethanNotebookLayoutReady) {
  window.ethanNotebookLayoutReady = true
  document.addEventListener("click", (event) => {
    const button = event.target.closest?.(".notebook-graph-toggle")
    if (!button) return
    const content = document.getElementById(button.getAttribute("aria-controls"))
    if (!content) return
    const open = button.getAttribute("aria-expanded") === "true"
    button.setAttribute("aria-expanded", String(!open))
    content.setAttribute("aria-hidden", String(open))
    content.inert = open
  })
}
