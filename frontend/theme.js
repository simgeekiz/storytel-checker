// Light or dark: the visitor's own choice, or else their device's setting.
// Loaded in <head> without defer, so the page never flashes the wrong colors.
const root = document.documentElement;
const deviceDark = matchMedia("(prefers-color-scheme: dark)");

// Browsers can block localStorage; the button then works without remembering
function savedTheme() {
  try {
    return localStorage.getItem("theme");
  } catch {
    return null;
  }
}

function saveTheme(theme) {
  try {
    localStorage.setItem("theme", theme);
  } catch {}
}

function applyTheme(theme) {
  root.dataset.theme = theme;
  const button = document.getElementById("theme");
  if (!button) return;
  const other = theme === "dark" ? "light" : "dark";
  button.textContent = other === "dark" ? "🌙" : "☀️";
  button.title = `Switch to ${other} mode`;
  button.setAttribute("aria-label", button.title);
}

function currentTheme() {
  return savedTheme() || (deviceDark.matches ? "dark" : "light");
}

applyTheme(currentTheme());
deviceDark.addEventListener("change", () => applyTheme(currentTheme()));

document.addEventListener("DOMContentLoaded", () => {
  applyTheme(root.dataset.theme);
  document.getElementById("theme").addEventListener("click", () => {
    const theme = root.dataset.theme === "dark" ? "light" : "dark";
    saveTheme(theme);
    applyTheme(theme);
  });
});
