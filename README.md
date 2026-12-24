# PTUT Library Management System — Python (Reflex + SQLModel)

A Python Reflex and SQLModel application for **Punjab Tianjin University of Technology (PTUT), Lahore**, with SQLite or PostgreSQL storage, bcrypt authentication, PDF reports, and Excel exports.

## Local Setup & Run

Windows PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:FRONTEND_PORT = "3001"
reflex run
```

Open `http://localhost:3001`. The Python app uses `ptut_library.db` by default. Keep the existing service on port 3000 untouched.

## Admin Accounts & Registration

- No default admin or student login accounts are seeded.
- Open the start page, switch to the **Sign Up** tab, and create an admin account with your full name, unique username, and password (8+ characters).
- After sign up succeeds, switch to the **Login** tab to enter the dashboard.

## Migrating Existing React App Data

1. In the existing React app, open **Settings → Download Migration Backup**. If your data is in the deployed site, the export button must first be included in that deployment; a backup from `localhost` only contains data stored for the `localhost` origin. Do not select **Reset Demo Data**.
2. Keep the React app available until you have imported and checked the backup. The Vercel React deployment is not switched by these local Python changes.
3. Set `DATABASE_URL` to the Reflex database. For PostgreSQL, use a PostgreSQL URL in the local `.env` file. Set `LEGACY_AUTH_DATABASE_URL` to the existing Neon URL if you want to migrate signup accounts stored there as well. The migration reads account hashes; it does not copy session tokens.
4. Install dependencies, then run the importer with the downloaded file:
   ```powershell
   python -m pip install -r requirements.txt
   python -m ptut_library.migrate_browser_backup .\ptut-library-backup-YYYY-MM-DD.json
   ```
   Local `.ptut_data\admins.json` accounts are included automatically when present. Imported scrypt passwords remain usable; new accounts use bcrypt.
5. Start Reflex with `SEED_SAMPLE_DATA=false` so the demo seeder does not add unrelated sample books:
   ```powershell
   $env:SEED_SAMPLE_DATA = "false"
   $env:FRONTEND_PORT = "3001"
   reflex run
   ```
6. Sign in again after migration. Existing sessions are intentionally not carried over.

The importer refuses to merge into a target database that already contains library records. It uses a transaction so a failed import does not leave a partial dataset. Keep the downloaded backup and a database backup until you have verified the imported counts.

## Switching from SQLite to PostgreSQL (or Supabase)

1. Set `DATABASE_URL` in `.env`:
   ```env
   DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/ptut_library
   ```
2. Restart the app — all SQLModel tables, foreign keys, `Numeric(10, 2)` amounts, and UTC timestamps work identically on PostgreSQL.

## Environment Variables

Copy `.env.example` to `.env`:
- `DATABASE_URL` — defaults to `sqlite:///./ptut_library.db`
- `LEGACY_AUTH_DATABASE_URL` — optional source Neon database URL used only by the migration command
- `SESSION_TTL_HOURS` — defaults to `24`
- `SEED_SAMPLE_DATA` — defaults to `true` (idempotent; skips if already seeded)
