# Personal Finance Tracker & Spending Insights

Minimal Flask app that keeps personal transactions in SQL Server, surfaces dashboard analytics, budget alerts, CSV/PDF export, and role-aware auth.

## Setup
1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\Activate.ps1
   ```
2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Supply runtime configuration via environment variables or editing `config.py`:
   - `SECRET_KEY`: Flask secret.
   - `DATABASE_CONNECTION`: A SQL Server connection string (e.g., `DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=PersonalFinance;UID=sa;PWD=xxx;`).
   - `BUDGET_DEFAULT_LIMIT` (optional): Default limit for new users.

## Database
1. Run `setup.sql` in your SQL Server environment (e.g., use SQL Server Management Studio or `sqlcmd`).
2. Create the first admin user:
   ```bash
   python scripts/create_user.py admin StrongPassword123 --role admin --budget 5000
   ```
   Adjust password/budget as needed. Use the same `DATABASE_CONNECTION` as your app.

## Running
1. Start the Flask server:
   ```bash
   python run.py
   ```
2. Visit `http://localhost:5000/login` and log in with the admin credentials you created.

## Features
- User login/logout plus admin-only user invitations.
- Transaction CRUD (type, amount, category, date, description) limited to the owner.
- Dashboard with monthly income/expense totals, Chart.js trends, category breakdown, budget alert, and simple forecasting.
- Export transactions to CSV and PDF via dedicated endpoints.

## Notes
- Chart libs load from CDN; no additional bundler required.
- CSV export streams data, PDF uses ReportLab.
- Keep your SQL Server driver up to date (e.g., ODBC Driver 18+).
