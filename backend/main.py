import os
import threading
import time
from collections import Counter
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from storytel_check import DELAY, check

# Websites that may read the answers, separated by commas
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5500").split(",")

MAX_PER_HOUR = 200  # searches per visitor
MAX_WAITING = 10  # searches at once, including the running one

# Text with a maximum length
Text = Annotated[str, Query(max_length=200)]
Code = Annotated[str, Query(max_length=10)]

app = FastAPI(title="Storytel checker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET"],
)

lock = threading.Lock()
last_search = 0.0

limit_lock = threading.Lock()
counts = Counter()  # searches per visitor, cleared every hour
hour_start = time.monotonic()
waiting = 0


def enter_queue(visitor):
    global hour_start, waiting
    with limit_lock:
        if time.monotonic() - hour_start > 3600:
            counts.clear()
            hour_start = time.monotonic()
        if visitor and counts[visitor] >= MAX_PER_HOUR:
            raise HTTPException(429, "Too many searches, try again in an hour")
        if waiting >= MAX_WAITING:
            raise HTTPException(503, "The checker is busy, try again soon")
        if visitor:
            counts[visitor] += 1
        waiting += 1


def leave_queue():
    global waiting
    with limit_lock:
        waiting -= 1


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/check")
def check_book(
    request: Request, title: Text, author: Text = "", lang: Code = "", locale: Code = "nl"
):
    global last_search
    # Render is behind Cloudflare, which puts the visitor's address in this header
    visitor = request.headers.get("cf-connecting-ip")
    if not visitor:
        print("No visitor address, so no limit per visitor", flush=True)
    enter_queue(visitor)
    try:
        with lock:  # one search at a time, 2 seconds apart
            time.sleep(max(0, last_search + DELAY - time.monotonic()))
            try:
                return check(title, author, locale, lang)
            except Exception:
                raise HTTPException(502, "The Storytel search failed")
            finally:
                last_search = time.monotonic()
    finally:
        leave_queue()
