const screens = document.querySelectorAll("[data-screen]");
const preview = document.getElementById("preview");
const caption = document.getElementById("caption");
const full = document.getElementById("full");

for (const screen of screens) {
  screen.addEventListener("click", (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey || event.button !== 0) return;
    event.preventDefault();
    for (const option of screens) option.removeAttribute("aria-current");
    screen.setAttribute("aria-current", "true");
    const title = screen.querySelector("strong").textContent;
    const detail = screen.querySelector("span").textContent;
    const dark = /\/(external|backup|uu-remote-dark)\.png$/.test(screen.href);
    preview.src = screen.href;
    preview.alt = title + "。" + detail;
    full.href = screen.href;
    caption.textContent = title + (dark ? " · 深色" : " · 浅色");
  });
}
