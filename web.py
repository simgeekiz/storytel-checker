#!/usr/bin/env python3
"""Small local website for storytel_check.py. No packages needed.

Run:  python web.py      then open http://localhost:8000
      python web.py --port 9000   to use another port
      python web.py --network     to open it from your phone or another computer at home
"""

import argparse
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from storytel_check import DELAY, check

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Storytel audiobook checker</title>
<style>
  :root { color-scheme: light dark; }
  body { font: 16px/1.5 system-ui, sans-serif; max-width: 32rem; margin: 3rem auto; padding: 0 1rem; }
  h1 { font-size: 1.5rem; }
  label { display: block; margin-top: 1rem; }
  input, select, button { font: inherit; box-sizing: border-box; width: 100%; padding: .5rem; margin-top: .25rem; }
  button { margin-top: 1.5rem; cursor: pointer; }
  #result { margin-top: 1.5rem; overflow-wrap: anywhere; }
  #result strong { display: block; font-size: 1.15rem; }
  #result p { margin: .25rem 0; }
</style>
</head>
<body>
<h1>Is it an audiobook on Storytel?</h1>
<form id="form">
  <label>Book title <input name="title" required autofocus autocomplete="off"></label>
  <label>Author (recommended) <input name="author" autocomplete="off"></label>
  <label>Audiobook language
    <select name="lang">
      <option value="">Any</option>
      <option value="en">English</option>
      <option value="nl">Dutch</option>
      <option value="tr">Turkish</option>
      <option value="sv">Swedish</option>
    </select>
  </label>
  <button>Check</button>
</form>
<div id="result" role="status"></div>
<script>
const form = document.getElementById("form");
const result = document.getElementById("result");
const button = form.querySelector("button");

function show(heading, lines = [], url = "") {
  const strong = document.createElement("strong");
  strong.textContent = heading;
  result.replaceChildren(strong);
  for (const line of lines) {
    const p = document.createElement("p");
    p.textContent = line;
    result.append(p);
  }
  if (url.startsWith("https://")) {
    const a = document.createElement("a");
    a.href = url;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = "Open on Storytel";
    result.append(a);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = new URLSearchParams(new FormData(form));
  button.disabled = true;
  show("Checking…");
  try {
    const response = await fetch("/check?" + query);
    const book = await response.json();
    if (book.error) {
      show("The check failed", [book.error]);
    } else if (book.status === "found") {
      const lines = [`${book.found_title} by ${book.found_author}`, `Language: ${book.language}`];
      if (book.found_series) {
        lines.push(`Series: ${book.found_series} ${book.found_series_number}`);
      }
      show("✅ Yes, the audiobook is on Storytel", lines, book.url);
    } else {
      show("❌ No audiobook found", ["Check the spelling, or try without the author or language."]);
    }
  } catch {
    show("The check failed", ["Is web.py still running?"]);
  } finally {
    button.disabled = false;
  }
});
</script>
</body>
</html>
"""

lock = threading.Lock()
last_search = 0.0


def polite_check(title, author, locale, lang):
    # One search at a time, DELAY seconds apart, like the command-line script
    global last_search
    with lock:
        time.sleep(max(0, last_search + DELAY - time.monotonic()))
        try:
            return check(title, author, locale, lang)
        finally:
            last_search = time.monotonic()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            self.reply(200, "text/html", PAGE)
        elif url.path == "/check":
            query = {k: v[0].strip() for k, v in parse_qs(url.query).items()}
            self.reply(*self.run_check(query))
        else:
            self.reply(404, "text/plain", "Not found")

    def run_check(self, query):
        title = query.get("title", "")
        if not title:
            return 400, "application/json", json.dumps({"error": "Enter a title."})
        try:
            result = polite_check(
                title, query.get("author", ""), self.server.locale, query.get("lang")
            )
            return 200, "application/json", json.dumps(result)
        except Exception as e:  # a failed check is not the same as "not found"
            return 502, "application/json", json.dumps({"error": str(e)})

    def reply(self, code, content_type, text):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def network_address():
    # Connecting a UDP socket sends nothing; it only picks the network address
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]


def main():
    p = argparse.ArgumentParser(description="Local website for the Storytel checker")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--locale", default="nl", help="which Storytel site to search")
    p.add_argument(
        "--network", action="store_true", help="let devices on the same network open it"
    )
    a = p.parse_args()
    # 127.0.0.1: only this computer can open the site; 0.0.0.0: the network too
    host = "0.0.0.0" if a.network else "127.0.0.1"
    server = ThreadingHTTPServer((host, a.port), Handler)
    server.locale = a.locale
    print(f"Open http://localhost:{a.port} (Ctrl+C to stop)")
    if a.network:
        try:
            print(f"On other devices on your network: http://{network_address()}:{a.port}")
        except OSError:
            print("No network found. Connect to your network and start again.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
