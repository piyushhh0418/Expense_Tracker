# Flask Expense Tracker (SQLite)

## Quick start (local)

1. Create virtualenv:
   python -m venv venv
   source venv/bin/activate   # Linux/Mac
   venv\Scripts\activate    # Windows PowerShell

2. Install deps:
   pip install -r requirements.txt

3. Initialize DB (first run):
   python app.py
   # in browser visit http://127.0.0.1:5000/init-db to create DB, or run python and do:
   # >>> from app import db; db.create_all()

4. Run app:
   python app.py
   Open http://127.0.0.1:5000/

## Notes
- Uses SQLite (file: expenses.db) so no DB setup required.
- Chart data available at /chart-data route and rendered with Chart.js on /pie-chart (link in navbar).
