// Typeset \( \) and \[ \] in the reading column once KaTeX's auto-render has loaded.
document.addEventListener("DOMContentLoaded", function () {
  if (typeof renderMathInElement !== "function") return;
  renderMathInElement(document.getElementById("main"), {
    delimiters: [{ left: "\\[", right: "\\]", display: true }, { left: "\\(", right: "\\)", display: false }],
    throwOnError: false
  });
});
