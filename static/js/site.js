document.documentElement.classList.add("js");
const menu = document.querySelector(".menu");
if (menu) menu.addEventListener("click", () => {
  const open = document.getElementById("navigation").classList.toggle("open");
  menu.setAttribute("aria-expanded", String(open));
});
for (const form of document.querySelectorAll("[data-loading]")) {
  const button = form.querySelector("button[type=submit]");
  form.addEventListener("submit", event => {
    if (button.disabled) { event.preventDefault(); return; }
    button.disabled = true;
    button.textContent = "Saving…";
  });
  window.addEventListener("pageshow", () => {
    button.disabled = false;
    button.textContent = button.dataset.label;
  });
}
