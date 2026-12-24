# PTUT Library Management System — Python (Reflex + SQLModel)

A complete, pure-Python Library Management System for **Punjab Tianjin University of Technology (PTUT), Lahore**, built strictly with **Reflex**, **SQLModel**, **SQLite** (ready for **PostgreSQL**), **bcrypt**, **ReportLab**, and **openpyxl**.

## Local Setup & Run

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
reflex init
reflex run
```

Open `http://localhost:3000` in your browser. The database (`ptut_library.db`) is created and populated with sample books, copies, and student roster records automatically on first startup.

## Admin Accounts & Registration

- No default admin or student login accounts are seeded.
- Open the start page, switch to the **Sign Up** tab, and create an admin account with your full name, unique username, and password (8+ characters).
- After sign up succeeds, switch to the **Login** tab to enter the dashboard.

## Vercel Authentication Setup

- Install the **Neon Postgres** integration from the Vercel Marketplace and connect it to this project. The integration provides `DATABASE_URL`; the API also accepts `POSTGRES_URL`.
- Nitro routes under `server/api/auth/` create their account and session tables automatically on first use. Keep the database URL in Vercel environment variables; do not commit it.
- If Vercel shows its own sign-in page or API requests return `401` before reaching the app, review **Project Settings → Deployment Protection** and use an unprotected production URL for public access.
- There are no demo credentials. Create the first admin through **Sign Up** after connecting the database.
- Local `npm run dev` continues to use `.ptut_data/admins.json`; Vercel uses the connected Postgres database.

## Switching from SQLite to PostgreSQL (or Supabase)

1. Uncomment and install `psycopg[binary]` in `requirements.txt`.
2. Set `DATABASE_URL` in `.env`:
   ```env
   DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/ptut_library
   ```
3. Restart the app — all SQLModel tables, foreign keys, `Numeric(10, 2)` amounts, and UTC timestamps work identically on PostgreSQL.

## Environment Variables

Copy `.env.example` to `.env`:
- `DATABASE_URL` — defaults to `sqlite:///./ptut_library.db`
- `SESSION_TTL_HOURS` — defaults to `24`
- `SEED_SAMPLE_DATA` — defaults to `true` (idempotent; skips if already seeded)
