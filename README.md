# BOT — Government Service Intelligence

BOT helps municipal and public service teams understand why service reports repeat. It turns complaint and incident records into transparent recurrence analysis, evidence-linked root-cause hypotheses, and preventive actions for human review.

## MVP capabilities

- Import CSV or Excel service records with optional fields
- Preview validation results and rejected rows before import
- Categorize reports with transparent rule-based classification
- Detect recurring reports with text similarity and category signals
- Review recurrence patterns, locations, departments, and trends
- Explore root-cause hypotheses with supporting examples, alternatives, and missing evidence
- Review suggested investigations and preventive actions
- Ask questions grounded in the selected dataset
- Export analyzed records as CSV and print an executive summary to PDF

## Architecture

```text
React + TypeScript + Vite
  └── service operations dashboard → FastAPI
       ├── ingestion and validation (CSV/XLSX)
       ├── rule-based classification and recurrence analysis
       ├── evidence-linked cause hypotheses and recommendations
       └── SQLAlchemy → SQLite (default) / PostgreSQL
```

The initial release uses transparent rules and word/bigram TF-IDF cosine similarity with complete-link grouping. It does not download model weights or require an external AI provider. Root causes are explicitly hypotheses, not verified findings. All counts and answers come from the selected dataset.

## Windows local setup

Requirements: Python 3.11+ and Node.js 20+.

Backend PowerShell:

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second PowerShell window:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open http://localhost:5173. The API documentation is at http://localhost:8000/docs. The frontend reads `VITE_API_URL` from `frontend/.env`; its default is `http://127.0.0.1:8000/api`. The API seeds a clearly marked synthetic municipal dataset on first launch.

For PostgreSQL, set `DATABASE_URL` in `backend/.env` to a SQLAlchemy URL such as `postgresql+psycopg://user:password@localhost:5432/bot` and install `psycopg[binary]`.

## Importing service records

Upload CSV or Excel from the dashboard. The importer recognizes common column aliases and permits partial datasets. A report description is required; date, location, department, category, status, resolution, and priority are optional. Review the preview and validation summary before saving.

## Government deployment and data handling

This repository is a local development MVP, not a production government information system. It has no sign-in or authorization. Before a department uses operational or resident data, integrate the agency identity provider, enforce role-based access, enable encryption in transit and at rest, configure retention and deletion rules, add audit logging, and complete the jurisdiction’s security and privacy reviews. Use synthetic records for demonstrations.

## Project map

- `frontend/src/`: responsive service operations interface and typed API client
- `backend/app/api/`: REST routes
- `backend/app/services/`: validation, classification, recurrence, hypotheses, actions, and reporting
- `backend/app/db/`: SQLAlchemy models and database setup
- `backend/migrations/`: initial schema SQL
- `backend/data/demo_complaints.csv`: fictional synthetic city service data
- `backend/tests/`: service and API tests

## Build and test

```powershell
cd frontend
npm run build
cd ..\backend
pytest
```

