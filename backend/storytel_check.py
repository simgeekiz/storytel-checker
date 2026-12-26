"""Search Storytel for an audiobook and pick the best match.

Uses the search endpoint behind storytel.com. It is undocumented, so it may
change or stop working without notice.
"""

import json
import re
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
