#!/usr/bin/env python3
"""Check whether books are on Storytel as audiobooks. Python 3.9+, no packages needed.

One book:   python storytel_check.py "Atomic Habits" --author "James Clear"
Many books: python storytel_check.py --csv books.csv
            (books.csv needs a 'title' column; 'author' is optional)
            Results are added to books.csv as extra columns.
            Add --out results.csv to leave it alone and make a new file.
            Books that already have a result are skipped; --refresh
            checks them again.

Options:    --locale nl   which Storytel site to search (nl, sv, tr, ...)
            --lang en     only accept this book language

Uses the search endpoint behind storytel.com. It is undocumented, so it may
change or stop working without notice.
"""

import argparse
import csv
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from difflib import SequenceMatcher

URL = "https://www.storytel.com/api/search.action"
DELAY = 2  # seconds between requests, as storytel.com/robots.txt asks
RESULT_FIELDS = [
    "status",
    "found_title",
    "found_author",
    "found_series",
    "found_series_number",
    "language",
    "url",
]


def norm(text):
    text = unicodedata.normalize("NFKD", (text or "").casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("ı", "i")
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def title_score(wanted, found):
    # Also compare without the subtitle: "Title: Subtitle" / "Title - Subtitle"
    short = re.split(r"\s*:\s*|\s+[-–—]\s+", found or "")[0]
    return max(
        SequenceMatcher(None, norm(wanted), norm(t)).ratio() for t in (found, short)
    )


def author_ok(wanted, found):
    # Every word of the wanted author, ignoring initials, must be present
    words = [w for w in norm(wanted).split() if len(w) > 1]
    return set(words) <= set(norm(found).split())


def search(query, locale):
    params = urllib.parse.urlencode({"request_locale": locale, "q": query})
    req = urllib.request.Request(
        f"{URL}?{params}",
        headers={"User-Agent": "storytel-check/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)["books"]


def check(title, author="", locale="nl", lang=None):
    row = dict.fromkeys(RESULT_FIELDS, "")
    row["status"] = "not found"
    best = 0
    for item in search(title, locale):
        if not item.get("abook"):  # e-book only
            continue
        book = item.get("book") or {}
        language = (book.get("language") or {}).get("isoValue") or ""
        found_author = book.get("authorsAsString") or ""
        if lang and language != lang:
            continue
        if author and not author_ok(author, found_author):
            continue
        score = title_score(title, book.get("name"))
        if score >= 0.85 and score > best:
            best = score
            series = book.get("series") or []
            row.update(
                status="found",
                found_title=book.get("name"),
                found_author=found_author,
                language=language,
                found_series=series[0].get("name", "") if series else "",
                found_series_number=(book.get("seriesOrder") or "") if series else "",
                url=item.get("shareUrl") or "",
            )
    return row


def save(path, fields, rows):
    # Write a temporary file first, so a crash can't leave a half-written CSV
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fields)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(tmp, path)
    except PermissionError:
        if os.path.exists(tmp):
            os.remove(tmp)
        sys.exit(f"Can't write to {path}. Is it open in Excel? Close it and retry.")


def main():
    p = argparse.ArgumentParser(
        description="Check if books are on Storytel as audiobooks"
    )
    p.add_argument("title", nargs="?")
    p.add_argument("--author", default="")
    p.add_argument("--csv", help="CSV with title and optional author columns")
    p.add_argument("--out", help="save to a new file instead of updating --csv")
    p.add_argument("--locale", default="nl")
    p.add_argument("--lang")
    p.add_argument(
        "--refresh",
        action="store_true",
        help="check every book again, including finished ones",
    )
    a = p.parse_args()

    if not a.csv:
        if not a.title:
            p.error("give a title or --csv")
        for key, value in check(a.title, a.author, a.locale, a.lang).items():
            print(f"{key:20}{value}")
        return

    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        columns = list(reader.fieldnames or [])
    for number, row in enumerate(rows, 1):
        if None in row:
            sys.exit(
                f"Book row {number} has more values than the header. Put "
                "quotes around text with commas. Nothing was changed."
            )
    books = [b for b in rows if (b.get("title") or "").strip()]
    if not books:
        sys.exit("No rows with a 'title' column found.")

    total = len(books)
    if not a.refresh:
        books = [
            b
            for b in books
            if (b.get("status") or "").strip().lower() not in ("found", "not found")
        ]
    if len(books) < total:
        print(
            f"Skipping {total - len(books)} already checked "
            "(use --refresh to check them again)"
        )

    out = a.out or a.csv
    fields = columns + [c for c in RESULT_FIELDS if c not in columns]
    save(out, fields, rows)  # find out now, not later, if we can't write

    for i, b in enumerate(books):
        if i:
            time.sleep(DELAY)
        title, author = b["title"].strip(), (b.get("author") or "").strip()
        try:
            result = check(title, author, a.locale, a.lang)
        except Exception as e:  # keep going, but never report as "not found"
            result = dict.fromkeys(RESULT_FIELDS, "")
            result["status"] = f"error: {e}"
        b.update(result)
        save(out, fields, rows)
        print(f"[{i + 1}/{len(books)}] {title}: {b['status']}")
    print(f"Saved to {out}")


if __name__ == "__main__":
    main()
