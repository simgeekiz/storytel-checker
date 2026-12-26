# Storytel book checker

Find out which books are available as audiobooks on Storytel.

## How to use it

1. Open the website. It isn't online yet, so for now [run it on your own computer](#run-the-website-on-your-computer).
2. Paste one book or a whole list, with one book per line:

   ```
   Katabasis - R.F. Kuang
   Once, Again, Always - Amanda Gayle
   Swordheart
   ```

3. Choose a language if you want, and click **Check**.

Put ` - ` between the title and the author. The author is optional, but gives better results. You can check up to 50 books at a time, and each takes about 2 seconds.

For every book you see whether the audiobook was found, with its language and a link to it.

## Good to know

- Books that Storytel only has as an e-book count as not found.
- **Check the matched title and author.** A match can be a summary, another edition or, if you gave no author, a different book.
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
| `backend/main.py`           | The FastAPI backend that the page asks                                   |
| `backend/storytel_check.py` | Searches Storytel and picks the best match                               |
| `backend/requirements.txt`  | The packages the backend needs                                           |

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

### How the code works

For the website, `script.js` splits the text into lines and each line into title and author at the last ` - `. It sends one book at a time to `/check` in `main.py`, which calls `check()` and returns the result as JSON. Searches run one at a time, at least 2 seconds apart.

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
