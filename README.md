# PTUT Library Management System

A library management system for **Punjab Tianjin University of Technology (PTUT), Lahore**, written entirely in Python.

| Part | Python library |
|---|---|
| Web pages and buttons | Reflex |
| Database (SQLite, or PostgreSQL) | SQLModel / SQLAlchemy |
| Password protection | bcrypt |
| PDF receipts and reports | ReportLab |
| Excel reports | openpyxl |

## Install (once)

You need Python 3.13 and an internet connection. In PowerShell, inside this folder:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

## Run

```powershell
.\.venv\Scripts\Activate.ps1
reflex run --env prod
```

Open <http://localhost:3001>. Choose **Sign Up** to create an admin account, then **Login**.

- The first start downloads and builds the pages, which can take several minutes. Start it well before a presentation.
- Always activate the virtual environment first. Without it, pages open but buttons do not respond.
- While editing code, plain `reflex run` reloads your changes, but each page opens slowly the first time.

## Features

- Books and individual copies, with search and archiving
- Student directory, profiles, and archiving
- Issuing and returning books, with automatic late and damage fines
- Lost and recovered books
- Fine payments, waivers, and printable or PDF receipts
- Activity log, and PDF and Excel reports
- Editable library rules, and a button to restore the sample data

## How the code is organised

```text
rxconfig.py                 App settings (ports, database address)
ptut_library/
  ptut_library.py           Starting point: prepares the database and registers the pages
  models.py                 Database tables, written as Python classes
  database.py               Database connection
  services/                 Library rules: lending, fines, students, login, reports
  states/                   What happens when a user clicks or types
  pages/                    What each screen looks like
  components/               Parts shared between screens
  seed.py, roster_data.py   Sample data
tests/                      Automated tests
```

### Example: what happens when a book is issued

1. `pages/circulation.py` draws the Issue Book form.
2. The confirm button calls `confirm_issue_book` in `states/circulation_state.py`, which checks that the user is an admin.
3. That calls `issue_book` in `services/lending_service.py`, which checks the rules: the borrowing limit, overdue books, unpaid fines, and whether the copy is available.
4. The loan, the copy's new status, and an activity log entry are saved to the database together.

### Is it really all Python?

All the code in this project is Python. A web browser can only display HTML, CSS, and JavaScript, so Reflex generates those from the Python code when the app starts. They go into a `.web` folder that is created automatically and never edited by hand.

## Default library rules

| Rule | Default |
|---|---|
| Loan period | 14 days |
| Books per student | 3 |
| Late fine | Rs. 10 per day |
| Damaged / torn book | 25% / 50% of the price |
| Lost book | Price + Rs. 500 |

Overdue books and unpaid fines block new loans. All of this can be changed under **Settings**.

## Sign-up code

Every account is an admin, so an online copy must not let strangers sign up. Set `SIGNUP_CODE` to a long, random value (in `.env`, or in the hosting service's settings) and share it only with library staff. With PostgreSQL, sign-up stays closed until a code is set. On your own computer with SQLite, the code is optional.

## Putting it online

The `Dockerfile` builds the app for hosting services such as Railway. The service needs two settings:

| Setting | Value |
|---|---|
| `DATABASE_URL` | The connection address of a PostgreSQL database, such as Neon |
| `SIGNUP_CODE` | A long, random secret (see above) |

Use an empty database that no other project uses. A hosted app must not use the default SQLite file, because it is lost whenever the service restarts. Never commit either value to GitHub.

## Tests

```powershell
python -m pytest
```

## Importing data from the old website

In the old website, open **Settings → Download Migration Backup**. Then import the file into an empty database, before starting the app for the first time:

```powershell
python -m ptut_library.migrate_browser_backup .\ptut-library-backup-YYYY-MM-DD.json
```

Afterwards, set `SEED_SAMPLE_DATA="false"` in `.env` so sample books are not added. The importer refuses to write into a database that already has records.
