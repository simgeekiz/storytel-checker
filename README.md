# Storytel book checker

Checks whether books are available as audiobooks on Storytel, one at a time or from a CSV list.
For each book it reports whether the audiobook was found, its series, the language and the link. Books that Storytel only has as an e-book count as `not found`.

## Files

| File                | What it is                                                       |
| ------------------- | ---------------------------------------------------------------- |
| `storytel_check.py` | The script                                                       |
| `web.py`            | A small local website for checking one book                      |
| `books.csv`         | Your list of books. The results are added to it as extra columns |

## Requirements

- Python 3.9 or newer (check with `python --version`)
- An internet connection

No extra packages and no Storytel account are needed.

## How to run

Put `storytel_check.py` and `books.csv` in the same folder, then open a terminal in that folder.
If `python` is not recognised, use `python3` (Mac/Linux) or `py` (Windows).

### Check one book

```
python storytel_check.py "Katabasis" --author "R.F. Kuang"
```

### Use the website

```
python web.py
```

Then open http://localhost:8000, type a title and author, and click Check. Press Ctrl+C in the terminal to stop it.
Only your own computer can open the page. To open it from your phone or another computer, run `python web.py --network` and open the address it prints. The other device must be on the same home network, by Wi-Fi or cable. Anyone on that network can then open the page, so use it only at home.

Use `--port 9000` for another port, or `--locale sv` for another Storytel site.

### Check the whole list

```
python storytel_check.py --csv books.csv
```

This updates `books.csv` itself: your own columns stay and the result columns are added at the end.

### Run it again

A normal run skips books whose `status` is already `found` or `not found`. It checks only new books and ones with an `error`.

To check every book again and replace the old results, add `--refresh`:

```
python storytel_check.py --csv books.csv --refresh
```

Use `--refresh` after changing `--locale` or `--lang`, or now and then to catch books Storytel has added or removed.
To recheck a single book, for example after correcting its title or author, clear its `status` cell and do a normal run.

### Save to a new file

To leave `books.csv` unchanged and create a new file instead, add `--out`:

```
python storytel_check.py --csv books.csv --out results.csv
```

Progress is printed as it runs. There is a 2-second pause between books, so 50 books take about 2 minutes.
Results are saved after every book. Close the CSV in Excel before running. If the `--out` file already exists, it is overwritten.

### Options

| Option            | Meaning                                                   | Default                  |
| ----------------- | --------------------------------------------------------- | ------------------------ |
| `--author "Name"` | Author, when checking one book                            | none                     |
| `--csv FILE`      | Check every book in this CSV                              | none                     |
| `--out FILE`      | Save to a new file instead of updating the `--csv` file   | updates the `--csv` file |
| `--refresh`       | Check every book again, including finished ones           | off                      |
| `--locale CODE`   | Which Storytel site to search, such as `nl`, `sv` or `tr` | `nl`                     |
| `--lang CODE`     | Only accept books in this language, such as `en`          | any language             |

Example: English editions only, on the Dutch site:

```
python storytel_check.py --csv books.csv --locale nl --lang en
```

## Input: `books.csv`

The columns in `books.csv` are `title`, `author`, `series`, `series_number`, `standalone` (`yes`, `no`, or empty if unknown), `read` (`yes` or `no`) and `notes`. Only `title` is required. `author` is optional but strongly recommended. Other columns are kept as they are, unless they have the same name as a result column below.

```
title,author,series,series_number,standalone,read,notes
Swordheart,T. Kingfisher,Swordheart,1,no,no,
"Once, Again, Always",Amanda Gayle,,,,no,
```

Give each book in a series its own row. `series`, `series_number` and `standalone` are your own columns; the script never changes them.

Put quotes around any title or author that contains a comma. Save the file as UTF-8 CSV with commas, not semicolons. Excel with Dutch regional settings may save semicolons.

## Result columns

| Column                                | Meaning                                                                                          |
| ------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `status`                              | Empty until the book is checked, then `found` (audiobook available), `not found` or `error: ...` |
| `found_title`, `found_author`         | What was matched on Storytel                                                                     |
| `found_series`, `found_series_number` | Series information from Storytel. Often missing, so empty does not mean standalone               |
| `language`                            | Language code of the match                                                                       |
| `url`                                 | Link to the book                                                                                 |

`error` means the check failed, not that the book is missing. The next normal run tries those books again.

## How the code works

1. `main()` reads the command and, for a list, goes through the CSV row by row.
2. `search()` sends the title to the search address behind storytel.com and gets the results as JSON.
3. `check()` goes through the results and keeps the best match:
   - Results without an audiobook are ignored.
   - `--lang`, if given, must match the book's language.
   - `author_ok()` requires every part of the author's name to be present, ignoring initials.
   - `title_score()` compares titles, with and without the subtitle. A match needs at least 85% similarity.
4. `norm()` prepares text for comparison by removing capitals, accents and punctuation.

To make title matching stricter or looser, change `0.85` in `check()`.

## Limits

- **Check `found_title`.** A match can be a summary or a shortened edition.
- **Books without an author** are matched on title alone, so the result may be a different book.
- **Translated titles** are only found if you search for the title used in that language.
- **Books with several authors** are only matched if Storytel lists all of them. Try one author if a book is not found.
- **The search address is undocumented.** Storytel can change or block it at any time. Keep the 2-second pause, and check Storytel's terms before running large lists.

## Troubleshooting

| Problem                                        | What to do                                                                                               |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `No rows with a 'title' column found.`         | Check that the first line has `title` and that the file uses commas, not semicolons                      |
| `Can't write to ...`                           | Close the file in Excel and run again                                                                    |
| `Book row ... has more values than the header` | Put quotes around titles or authors that contain a comma                                                 |
| Every book gives an `error`                    | Check your internet connection. If that is fine, Storytel may have changed or blocked the search address |
| A book you know is there is `not found`        | Search it on its own without `--author` or `--lang`, or try another `--locale`                           |
