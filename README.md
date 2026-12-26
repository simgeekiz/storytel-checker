# Storytel book checker

Find out which books are available as audiobooks on Storytel.

## How to use it

1. Open **https://simgeekiz.github.io/storytel-checker/**
2. Type a book and its author, for example `Katabasis - R.F. Kuang`.
3. Choose the audiobook language. It starts on English.
4. Click **Check** or press Enter.

You see whether the audiobook was found, with its language and a link to it. The first search can take about a minute if the site hasn't been used for a while.

You can write a book in any of these ways:

```
Katabasis - R.F. Kuang
Katabasis by R.F. Kuang
Katabasis, R.F. Kuang
Katabasis  R.F. Kuang
```

The last one has two spaces before the author. ` - ` is the most reliable, because a title can also contain a comma or "by". The author is optional, but gives better results.

### Check several books

Paste a list with one book per line, up to 50. Shift+Enter adds a line by hand. Each book takes about 2 seconds, or a little longer if it isn't found.

## Good to know

- Books that Storytel only has as an e-book count as not found.
- **Check the matched title and author.** A match can be a summary, another edition or, if you gave no author, a different book.
- **Not found in English?** The audiobook may exist in another language, so try **Any**.
- **Translated books** are only found if you search for the title used in that language.
- **Books with several authors** are only found if Storytel lists all of them. If a book is not found, try one author.
- The search uses the Dutch Storytel site. Other countries can have different books.
- This is a personal project, not connected to Storytel. It uses an undocumented search that can change or stop working.

## Development

The rest of this page is for running or changing the project yourself.

### Files

| Path                        | What it is                                                               |
| --------------------------- | ------------------------------------------------------------------------ |
| `frontend/index.html`       | The page: text box, language menu and results                            |
| `frontend/style.css`        | How the page looks                                                       |
| `frontend/script.js`        | Sends each book to the backend and shows the answers                     |
| `frontend/theme.js`         | Switches between light and dark, and remembers the choice                |
| `frontend/favicon.svg`      | The icon in the browser tab                                              |
| `backend/main.py`           | The FastAPI backend that the page asks                                   |
| `backend/storytel_check.py` | Searches Storytel and picks the best match                               |
| `backend/requirements.txt`  | The packages the backend needs                                           |
| `.github/workflows/pages.yml` | Publishes the page to GitHub Pages                                     |

The `local` branch has an older, simpler version that needs no extra packages and can check a CSV file.

### Requirements

- Python 3.10 or newer (check with `python --version`)
- An internet connection

No Storytel account is needed.

### Run the website on your computer

Set it up once, from the main folder:

```
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

On Windows, the second command is `.venv\Scripts\activate`.

Start the backend, with the venv active:

```
cd backend
uvicorn main:app --reload
```

In a second terminal, start the page from the main folder:

```
python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Then open http://localhost:5500. Use `localhost`, not `127.0.0.1`, because the backend only accepts that address. Press Ctrl+C in each terminal to stop.

To try the backend without the page, open http://localhost:8000/docs.

### How it is put online

| Part        | Where         | Updates when you push a change in | Setting                                                                    |
| ----------- | ------------- | --------------------------------- | -------------------------------------------------------------------------- |
| `backend/`  | Render        | `backend/`                        | `ALLOWED_ORIGINS`: the page's address, without a path or a `/` at the end |
| `frontend/` | GitHub Pages  | `frontend/`                       | `API_URL`, a repository secret: the backend's address                     |

On Render, the root directory is `backend` and the start command is:

```
uvicorn main:app --host 0.0.0.0 --port $PORT
```

To see whether the backend is running, open its address with `/health` at the end.

### How the code works

For the website, `script.js` splits the text into lines and each line into title and author. A comma or "by" can also be part of the title, so if such a book is not found, it tries the other ways to read the line. It sends one book at a time to `/check` in `main.py`, which calls `check()` and returns the result as JSON. Searches run one at a time, at least 2 seconds apart.

In `storytel_check.py`:

1. `search()` sends the title to the search address behind storytel.com and gets the results as JSON.
2. `check()` goes through the results and keeps the best match:
   - Results without an audiobook are ignored.
   - The chosen language, if any, must match the book's language.
   - `author_ok()` requires every part of the author's name to be present, ignoring initials.
   - `title_score()` compares titles, with and without the subtitle. A match needs at least 85% similarity.
3. `norm()` prepares text for comparison by removing capitals, accents and punctuation.

The search address is undocumented. Keep the 2-second pause, and check Storytel's terms before running large lists.

To make title matching stricter or looser, change `0.85` in `check()`.

### Troubleshooting

| Problem                                | What to do                                                                                                          |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Every book says `Check failed`         | Check that the backend is running, that you opened the page with `localhost`, and that you have internet. If all are fine, Storytel may have changed or blocked the search address |
| A book you know is there is not found  | Try it without the author and with the language on Any                                                              |
