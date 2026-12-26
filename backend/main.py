import threading
import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from storytel_check import DELAY, check

app = FastAPI(title="Storytel checker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_methods=["GET"],
)

lock = threading.Lock()
last_search = 0.0


@app.get("/check")
def check_book(title: str, author: str = "", lang: str = "", locale: str = "nl"):
    global last_search
    with lock:  # one search at a time, 2 seconds apart
        time.sleep(max(0, last_search + DELAY - time.monotonic()))
        try:
            return check(title, author, locale, lang)
        except Exception:
            raise HTTPException(502, "The Storytel search failed")
        finally:
            last_search = time.monotonic()
