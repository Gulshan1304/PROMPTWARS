from datetime import date
from io import BytesIO
import csv
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
import openpyxl
import re
from sqlalchemy.orm import Session
from app.config import settings
from app.db.database import get_db
from app.db.models import Dataset, Complaint
from app.services.validation import clean_records
from app.services.classification import classify
from app.services.analytics import dashboard, recurrence_groups
from app.services.intelligence import hypotheses, recommendations

router = APIRouter(prefix="/api")
MAX_BYTES = settings.max_upload_mb * 1024 * 1024


def all_rows(db: Session, dataset_id: int):
    return db.query(Complaint).filter(Complaint.dataset_id == dataset_id).order_by(Complaint.date.desc().nullslast(), Complaint.id.desc()).all()


def dataset_or_404(db, dataset_id):
    dataset = db.get(Dataset, dataset_id)
    if not dataset: raise HTTPException(404, "Dataset not found")
    return dataset


def serialize(c):
    return {"id": c.id, "complaint_id": c.complaint_id, "complaint_text": c.complaint_text, "date": c.date.isoformat() if c.date else None, "location": c.location, "department": c.department, "category": c.category, "subcategory": c.subcategory, "status": c.status, "resolution_text": c.resolution_text, "priority": c.priority, "confidence": c.confidence, "synthetic": c.synthetic}


async def parse_file(file: UploadFile):
    name = file.filename or "upload.csv"
    if not name.lower().endswith((".csv", ".xlsx", ".xls")): raise HTTPException(415, "Upload a CSV or Excel file")
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES: raise HTTPException(413, f"File exceeds the {settings.max_upload_mb} MB limit")
    try:
        if name.lower().endswith(".xlsx"):
            workbook = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
            sheet = workbook.active
            values = sheet.iter_rows(values_only=True)
            headers = [str(x or "").strip() for x in next(values, ())]
            frame = [dict(zip(headers, row)) for row in values if any(value is not None for value in row)]
        elif name.lower().endswith(".xls"):
            import xlrd
            book = xlrd.open_workbook(file_contents=content)
            sheet = book.sheet_by_index(0)
            headers = [str(sheet.cell_value(0, col)).strip() for col in range(sheet.ncols)]
            frame = [dict(zip(headers, sheet.row_values(row))) for row in range(1, sheet.nrows)]
        else:
            text = content.decode("utf-8-sig")
            frame = list(csv.DictReader(text.splitlines()))
        if len(frame) > 20000: raise HTTPException(413, "Maximum 20,000 rows per upload")
        records, report = clean_records(frame)
        return name, records, report
    except HTTPException: raise
    except Exception as exc: raise HTTPException(400, f"Could not read this file: {exc}")


@router.get("/health")
def health(): return {"status": "ok", "product": "BOT"}


@router.get("/datasets")
def list_datasets(db: Session = Depends(get_db)):
    return [{"id": d.id, "name": d.name, "source": d.source, "created_at": d.created_at.isoformat(), "complaint_count": len(d.complaints)} for d in db.query(Dataset).order_by(Dataset.id).all()]


@router.post("/uploads/preview")
async def upload_preview(file: UploadFile = File(...)):
    name, records, report = await parse_file(file)
    return {"filename": name, "validation": report, "preview": records[:8]}


@router.post("/datasets/upload")
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    name, records, report = await parse_file(file)
    dataset = Dataset(name=name.rsplit(".", 1)[0][:180], source="upload")
    db.add(dataset); db.flush()
    for record in records:
        dt = date.fromisoformat(record["date"]) if record.get("date") else None
        row = Complaint(dataset_id=dataset.id, synthetic=False, date=dt, **{k: record.get(k) for k in ("complaint_id", "complaint_text", "location", "department", "category", "subcategory", "status", "resolution_text", "priority", "confidence")})
        if not row.category or not row.department or not row.priority:
            pred = classify(row.complaint_text, row.category)
            row.category = row.category or pred["category"]; row.department = row.department or pred["department"]; row.priority = row.priority or pred["priority"]; row.confidence = row.confidence or pred["confidence"]
        db.add(row)
    db.commit(); db.refresh(dataset)
    return {"dataset": {"id": dataset.id, "name": dataset.name, "source": dataset.source, "complaint_count": len(dataset.complaints)}, "validation": report}


@router.delete("/datasets/{dataset_id}")
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)):
    dataset = dataset_or_404(db, dataset_id); db.delete(dataset); db.commit(); return {"deleted": dataset_id}


@router.get("/datasets/{dataset_id}/summary")
def get_summary(dataset_id: int, db: Session = Depends(get_db)):
    dataset_or_404(db, dataset_id); return dashboard(all_rows(db, dataset_id))


@router.get("/datasets/{dataset_id}/complaints")
def list_complaints(dataset_id: int, q: str = "", category: str = "", status: str = "", department: str = "", limit: int = 500, offset: int = 0, db: Session = Depends(get_db)):
    dataset_or_404(db, dataset_id); query = db.query(Complaint).filter(Complaint.dataset_id == dataset_id)
    if q: query = query.filter(Complaint.complaint_text.ilike(f"%{q}%") | Complaint.complaint_id.ilike(f"%{q}%") | Complaint.location.ilike(f"%{q}%"))
    if category: query = query.filter(Complaint.category == category)
    if status: query = query.filter(Complaint.status == status)
    if department: query = query.filter(Complaint.department == department)
    rows = query.order_by(Complaint.date.desc().nullslast(), Complaint.id.desc()).offset(offset).limit(min(limit, 1000)).all()
    return {"items": [serialize(c) for c in rows], "total": query.count()}


@router.get("/datasets/{dataset_id}/recurring")
def list_recurring(dataset_id: int, db: Session = Depends(get_db)):
    dataset_or_404(db, dataset_id); groups = recurrence_groups(all_rows(db, dataset_id))
    return [{**{k: v for k, v in g.items() if k != "complaints"}, "examples": [serialize(c) for c in g["complaints"][:4]], "hypotheses": hypotheses(g), "actions": recommendations(g)} for g in groups]


@router.get("/datasets/{dataset_id}/actions")
def list_actions(dataset_id: int, db: Session = Depends(get_db)):
    dataset_or_404(db, dataset_id); result = []
    for group in recurrence_groups(all_rows(db, dataset_id)):
        result.extend(recommendations(group))
    return result


@router.get("/datasets/{dataset_id}/export.csv")
def export_csv(dataset_id: int, db: Session = Depends(get_db)):
    dataset_or_404(db, dataset_id); rows = [serialize(c) for c in all_rows(db, dataset_id)]
    if not rows: return StreamingResponse(iter(["complaint_id,complaint_text\n"]), media_type="text/csv")
    output = BytesIO(); import io; text = io.StringIO(); writer = csv.DictWriter(text, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    return StreamingResponse(iter([text.getvalue()]), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=bot-dataset-{dataset_id}.csv"})


@router.get("/datasets/{dataset_id}/report")
def report(dataset_id: int, db: Session = Depends(get_db)):
    dataset_or_404(db, dataset_id); rows = all_rows(db, dataset_id); summary = dashboard(rows); groups = recurrence_groups(rows)
    return {"title": "BOT recurring issue report", "dataset_id": dataset_id, "generated_at": date.today().isoformat(), "summary": summary, "issues": [{"title": g["title"], "count": g["count"], "category": g["category"], "hypothesis": hypotheses(g)[0], "action": recommendations(g)[0]} for g in groups]}


@router.post("/datasets/{dataset_id}/assistant")
def assistant(dataset_id: int, body: dict, db: Session = Depends(get_db)):
    dataset_or_404(db, dataset_id)
    rows = all_rows(db, dataset_id); summary = dashboard(rows); groups = recurrence_groups(rows)
    question = str(body.get("question", "")).strip().lower()
    if not question: raise HTTPException(400, "Enter a question")
    if any(word in question for word in ("department", "team")):
        ranked = sorted(summary["departments"], key=lambda x: x["value"], reverse=True)[:3]
        answer = "Complaint volume by department: " + "; ".join(f"{x['name']} ({x['value']})" for x in ranked) + "."
    elif any(word in question for word in ("cause", "why", "root")) and groups:
        g = groups[0]; h = hypotheses(g)[0]
        answer = f"For {g['title']} ({g['count']} similar reports), one hypothesis is: {h['title']}. {h['explanation']} This is unverified; {h['investigation']}"
    elif any(word in question for word in ("action", "priorit", "recommend")) and groups:
        g = groups[0]; a = recommendations(g)[0]
        answer = f"Start with {a['title']} for {g['title']}. Priority: {a['priority']}. Why: {a['reason']}"
    elif any(word in question for word in ("trend", "increase", "month", "spike")):
        trend = summary["trend"][-4:]
        answer = "Recent monthly complaint counts: " + (", ".join(f"{x['month']}: {x['count']}" for x in trend) or "No dated complaints available") + ". This describes report volume, not a causal explanation."
    else:
        answer = f"This dataset contains {summary['total']} complaints; {summary['recurring']} are in detected similarity groups across {len(groups)} recurring issues. The largest group is {groups[0]['title']} with {groups[0]['count']} complaints." if groups else f"This dataset contains {summary['total']} complaints and no recurring groups meet the similarity threshold."
    return {"answer": answer, "basis": {"dataset_id": dataset_id, "complaints_count": summary["total"], "groups_count": len(groups)}, "disclaimer": "Generated from the selected dataset using transparent baseline analytics. Root causes are hypotheses, not verified facts."}
