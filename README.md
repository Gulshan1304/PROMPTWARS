# BOT

BOT turns service complaints into evidence-led recurrence analysis, root-cause hypotheses, and preventive actions.

## MVP architecture

```text
React + TypeScript + Vite
  ├── Dashboard, complaint explorer, recurring issues, hypotheses, actions, reports
  └── REST client → FastAPI
                       ├── ingestion and validation (CSV/XLSX)
                       ├── rule-based categorization and recurrence analysis
                       ├── evidence-linked cause hypotheses and recommendations
                       └── SQLAlchemy repository → SQLite (default) / PostgreSQL
```

The first release uses transparent rules and a word/bigram TF-IDF cosine baseline with complete-link grouping to avoid weak transitive matches. It runs without downloading model weights; pandas and scikit-learn are included for future analysis extensions. Cause statements are hypotheses, not verified findings. Analysis always comes from the selected dataset. The service boundaries leave room for a replaceable embedding or LLM provider later.

## Windows setup

Requirements: Python 3.11+ and Node.js 20+.

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

In another PowerShell window:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open http://localhost:5173. The frontend reads its backend base URL from `frontend/.env` (`VITE_API_URL`); the default is `http://127.0.0.1:8000/api`. The API docs are at http://localhost:8000/docs. The API seeds a clearly marked synthetic dataset on first launch. To use PostgreSQL, set `DATABASE_URL` in `backend/.env` to a SQLAlchemy URL such as `postgresql+psycopg://user:password@localhost:5432/bot` and install `psycopg[binary]`.

## Upload and analysis

Upload CSV or Excel from the dashboard. The importer accepts common aliases, infers available columns, and permits partial datasets; complaint text is the only required field. Review the parsed preview before saving. Records are analyzed in the selected dataset. CSV export is available from Reports and the complaint explorer.

## Security and scope

This local MVP has no production identity provider. API endpoints are open for local development; do not expose the service publicly without adding authentication, tenant isolation, RBAC, rate limits, TLS, and deployment-specific upload controls. File type and size are constrained at ingestion. Avoid uploading sensitive personal information to a demo deployment.

## Project map

- `frontend/src/`: responsive app, reusable views, typed API client
- `backend/app/api/`: REST routes
- `backend/app/services/`: validation, classification, recurrence, root-cause, action, and reporting logic
- `backend/app/db/`: SQLAlchemy models and repository setup
- `backend/migrations/`: initial schema SQL
- `backend/data/demo_complaints.csv`: fictional synthetic sample dataset
- `backend/tests/`: focused service and API tests

## Run checks

```powershell
cd backend; pytest
cd ..\frontend; npm run build
```


