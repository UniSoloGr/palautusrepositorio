document.addEventListener("DOMContentLoaded", () => {
  const arena = document.querySelector("[data-vs-arena]");
  if (!arena) {
    return;
  }

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reducedMotion) {
    return;
  }

  arena.classList.remove("is-clashing");
  void arena.offsetWidth;
  arena.classList.add("is-clashing");
});
