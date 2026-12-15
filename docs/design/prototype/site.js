document.querySelectorAll(".skill__toggle").forEach((button) => {
  button.addEventListener("click", () => {
    const open = button.getAttribute("aria-expanded") === "true";
    button.setAttribute("aria-expanded", String(!open));
    document.getElementById(button.getAttribute("aria-controls")).hidden = open;
  });
});
document.querySelectorAll('input[name="mode"]').forEach((input) => {
  input.addEventListener("change", () => {
    document.querySelectorAll("[data-mode]").forEach((panel) => {
      panel.hidden = panel.dataset.mode !== input.value;
    });
  });
});
