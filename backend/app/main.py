from pathlib import Path
import csv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db.database import Base, SessionLocal, engine
from app.db.models import Dataset, Complaint
from app.api.routes import router
from app.services.validation import clean_records
from app.services.classification import classify

app = FastAPI(title="BOT Government Service Intelligence API", version="0.1.0", description="Evidence-led analysis of recurring government and municipal service reports")
app.add_middleware(CORSMiddleware, allow_origins=[s.strip() for s in settings.api_cors_origins.split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)


@app.on_event("startup")
def initialize():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Dataset).count() == 0:
            sample = Path(__file__).resolve().parents[1] / "data" / "demo_complaints.csv"
            if sample.exists():
                with sample.open(encoding="utf-8", newline="") as handle:
                    records, _ = clean_records(list(csv.DictReader(handle)))
                dataset = Dataset(name="City services · synthetic demo", source="synthetic")
                db.add(dataset); db.flush()
                for r in records:
                    pred = classify(r["complaint_text"], r.get("category"))
                    from datetime import date
                    db.add(Complaint(dataset_id=dataset.id, synthetic=True, date=date.fromisoformat(r["date"]) if r.get("date") else None, **{k: r.get(k) for k in ("complaint_id", "complaint_text", "location", "department", "category", "subcategory", "status", "resolution_text", "priority", "confidence")}))
                db.commit()
    finally: db.close()

