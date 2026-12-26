// GitHub fills in __API_URL__ when it publishes the page (see pages.yml)
const API =
  location.hostname === "localhost"
    ? "http://localhost:8000"
    : "__API_URL__";
const MAX_BOOKS = 50;

const form = document.getElementById("form");
const statusText = document.getElementById("status");
const results = document.getElementById("results");
const rows = results.querySelector("tbody");
const button = form.querySelector("button");
const input = form.elements.books;

// The box starts as one line and grows when a list is pasted
input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight + 2}px`;
});

// Enter starts the check, Shift+Enter adds a line
input.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
  event.preventDefault();
  if (!button.disabled) form.requestSubmit();
});

// The ways to read a line as title and author, most likely first.
// " - " and a double space are clear separators. " by " and "," can also be
// part of a title ("Tempted by the Devil"), so those get more than one try.
function readings(line) {
  const clear =
    line.match(/^(.+)\s[-–—]\s+(.+)$/) || line.match(/^(.+?)(?:\t|\s{2,})(.+)$/);
  if (clear) return [{ title: clear[1].trim(), author: clear[2].trim() }];

  return [line.match(/^(.+)\sby\s+(.+)$/i), line.match(/^(.+),\s*(.+)$/)]
    .filter(Boolean)
    .map((match) => ({ title: match[1].trim(), author: match[2].trim() }))
    .sort((a, b) => b.title.length - a.title.length)
    .concat({ title: line, author: "" });
}

async function checkBook(book, lang) {
  const query = new URLSearchParams({ ...book, lang });
  const response = await fetch(`${API}/check?${query}`);
  if (response.status === 429) throw new Error("Too many searches");
  if (!response.ok) throw new Error("Check failed");
  return response.json();
}

async function checkLine(line, lang) {
  let result;
  for (const book of readings(line)) {
    result = await checkBook(book, lang);
    if (result.status === "found") break;
  }
  return result;
}

function addRow(line) {
  const row = rows.insertRow();
  row.insertCell().textContent = line;
  row.insertCell().textContent = "Checking…";
  row.insertCell();
  return row;
}

function showBadge(row, text, kind) {
  const badge = document.createElement("span");
  badge.className = `badge ${kind}`;
  badge.textContent = text;
  row.cells[1].replaceChildren(badge);
}

function showResult(row, result) {
  if (result.status !== "found") {
    showBadge(row, "Not found", "missing");
    return;
  }
  showBadge(row, "Found", "found");
  const match = row.cells[2];
  const text = `${result.found_title} by ${result.found_author}`;
  if (result.url.startsWith("https://")) {
    const link = document.createElement("a");
    link.href = result.url;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = text;
    match.append(link);
  } else {
    match.append(text);
  }
  match.append(` (${result.language})`);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const lines = input.value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length === 0) {
    statusText.textContent = "Enter a book.";
    return;
  }
  if (lines.length > MAX_BOOKS) {
    statusText.textContent = `That's ${lines.length} books. Check at most ${MAX_BOOKS} at a time.`;
    return;
  }

  const lang = form.elements.lang.value;
  let found = 0;
  let failed = 0;
  rows.replaceChildren();
  results.hidden = false;
  button.disabled = true;
  // One at a time: the backend waits 2 seconds between searches
  for (const [index, line] of lines.entries()) {
    statusText.textContent = `Checking ${index + 1} of ${lines.length}…`;
    const row = addRow(line);
    try {
      const result = await checkLine(line, lang);
      if (result.status === "found") found++;
      showResult(row, result);
    } catch (error) {
      failed++;
      const limited = error.message === "Too many searches";
      showBadge(row, limited ? "Too many searches" : "Check failed", "failed");
    }
  }
  statusText.textContent = `Done: ${found} of ${lines.length} found.`;
  if (failed) {
    statusText.textContent += ` ${failed} could not be checked, so try those again later.`;
  }
  button.disabled = false;
});
