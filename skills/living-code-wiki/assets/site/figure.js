// Fit each embedded Archify figure to its drawing. The builder sizes the frame from the figure's
// viewBox; when the page and figure share an origin, this refines it to the exact content height.
// Over file:// the browser hides the frame's document, and the builder's size stays.
for (const frame of document.querySelectorAll(".figure iframe")) {
  const fit = () => {
    try {
      const page = frame.contentDocument && frame.contentDocument.documentElement;
      if (page && page.scrollHeight > page.clientHeight + 1) frame.style.height = `${page.scrollHeight + 2}px`;
    } catch (error) { /* cross-origin: keep the builder size */ }
  };
  frame.addEventListener("load", () => { fit(); setTimeout(fit, 400); });
}
