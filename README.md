# finance-dashboard

A personal finance tracker with a FastAPI backend, Flask frontend, and n8n automation for importing transactions from Revolut CSV exports.

## What it does

You add transactions manually through the web UI, or drop a Revolut CSV into a connected Google Drive folder and n8n will handle it automatically. The dashboard shows a summary of income vs expenses, a transaction history with filtering and search, and a CSV upload page if you prefer to do it by hand.

## Tech stack

- Python 3.11
- FastAPI (REST API + CSV import endpoint)
- Flask (frontend web app)
- SQLite via SQLAlchemy
- n8n (workflow automation for CSV imports)
- Docker + Docker Compose

## Running locally

**Without Docker:**

```bash
# create and activate a virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# install dependencies
pip install -r requirements.txt

# terminal 1 — start the API
cd backend
uvicorn main:app --reload

# terminal 2 — start the frontend
cd frontend
python app.py
```

Frontend: http://localhost:5001
API docs: http://localhost:8000/docs

**With Docker:**

```bash
docker compose up --build
```

Same URLs apply.

## n8n CSV import

The project includes two n8n workflow files in the `n8n/` folder. The workflow (`FinanceDashboard_n8n.json`) watches a selected Google Drive folder for new `.csv` files, parses the rows in a Code node (mapping date, description, amount, and auto-assigning a category), then posts each transaction to `POST /transactions`.

You can also skip n8n entirely and upload a CSV directly through the web UI at `/upload`, or call `POST /import/csv` from the API.

For setting up n8n, see the [n8n documentation](https://docs.n8n.io/getting-started/installation/).
