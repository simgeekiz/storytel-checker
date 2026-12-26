// GitHub fills in __API_URL__ when it publishes the page (see pages.yml)
const API =
  location.hostname === "localhost"
    ? "http://localhost:8000"
    : "__API_URL__";
const MAX_BOOKS = 50;

const form = document.getElementById("form");
const statusText = document.getElementById("status");
const table = document.getElementById("results");
const rows = table.querySelector("tbody");
const button = form.querySelector("button");

// "Title - Author" -> { title, author }. The last " - " is the separator,
// so a title may contain one too. Without " - " the whole line is the title.
function parseLine(line) {
  const match = line.match(/^(.+)\s[-–—]\s+(.+)$/);
  return match
    ? { title: match[1].trim(), author: match[2].trim() }
    : { title: line, author: "" };
}

async function checkBook(book, lang) {
  const query = new URLSearchParams({ ...book, lang });
  const response = await fetch(`${API}/check?${query}`);
  if (!response.ok) throw new Error("The check failed");
  return response.json();
}

function addRow(line) {
  const row = rows.insertRow();
  row.insertCell().textContent = line;
  row.insertCell().textContent = "Checking…";
  row.insertCell();
  return row;
}

function showResult(row, result) {
  const [, answer, match] = row.cells;
  if (result.status !== "found") {
    answer.textContent = "❌ Not found";
    return;
  }
  answer.textContent = "✅ Found";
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
  const lines = form.elements.books.value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length === 0) {
    statusText.textContent = "Enter at least one book.";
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
  table.hidden = false;
  button.disabled = true;
  // One at a time: the backend waits 2 seconds between searches
  for (const [index, line] of lines.entries()) {
    statusText.textContent = `Checking ${index + 1} of ${lines.length}…`;
    const row = addRow(line);
    try {
      const result = await checkBook(parseLine(line), lang);
      if (result.status === "found") found++;
      showResult(row, result);
    } catch {
      failed++;
      row.cells[1].textContent = "⚠️ Check failed";
    }
  }
  statusText.textContent = `Done: ${found} of ${lines.length} found.`;
  if (failed) {
    statusText.textContent += ` ${failed} could not be checked, so try those again later.`;
  }
  button.disabled = false;
});
