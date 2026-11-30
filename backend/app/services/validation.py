from datetime import date, datetime
import re

ALIASES = {
    "complaint_id": ["id", "case_id", "ticket_id", "reference", "reference_number"],
    "complaint_text": ["text", "description", "complaint", "details", "issue", "report"],
    "date": ["created_at", "reported_at", "submitted", "timestamp", "report_date"],
    "location": ["area", "address", "neighborhood", "ward", "site"],
    "department": ["team", "agency", "service_department"],
    "category": ["type", "issue_type", "classification"],
    "status": ["state", "resolution_status"],
    "resolution_text": ["resolution", "fix", "outcome", "close_notes"],
    "priority": ["severity", "urgency"],
}
FIELDS = list(ALIASES)


def _missing(value):
    if value is None: return True
    try:
        if value != value: return True
    except Exception: pass
    return str(value).strip().lower() in ("", "nan", "nat", "none")


def normalize_columns(frame):
    columns = list(frame.columns) if hasattr(frame, "columns") else list(frame[0].keys()) if frame else []
    lookup = {re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_"): c for c in columns}
    renames = {}
    for canonical, aliases in ALIASES.items():
        for candidate in [canonical, *aliases]:
            if candidate in lookup:
                renames[lookup[candidate]] = canonical
                break
    mapping = {field: field in set(renames.values()) for field in FIELDS}
    if hasattr(frame, "rename"):
        return frame.rename(columns=renames), mapping
    return [{renames.get(key, key): value for key, value in row.items()} for row in frame], mapping


def clean_records(frame):
    frame, mapping = normalize_columns(frame)
    columns = set(frame.columns) if hasattr(frame, "columns") else set(frame[0].keys()) if frame else set()
    if "complaint_text" not in columns:
        raise ValueError("A complaint text or description column is required.")
    cleaned, errors, seen = [], [], set()
    rows = frame.iterrows() if hasattr(frame, "iterrows") else enumerate(frame)
    for index, row in rows:
        raw_text = row.get("complaint_text")
        text = " ".join(str(raw_text).split()) if not _missing(raw_text) else ""
        if not text:
            errors.append({"row": int(index) + 2, "reason": "Missing complaint text"})
            continue
        raw_id = row.get("complaint_id")
        cid = "" if _missing(raw_id) else str(raw_id).strip()
        if not cid: cid = f"CASE-{int(index)+1:05d}"
        if cid in seen:
            errors.append({"row": int(index) + 2, "reason": f"Duplicate complaint ID {cid}"})
            continue
        seen.add(cid)
        raw_date = row.get("date")
        parsed_date = None
        if not _missing(raw_date):
            try:
                if isinstance(raw_date, (date, datetime)):
                    parsed_date = raw_date.date().isoformat() if isinstance(raw_date, datetime) else raw_date.isoformat()
                else:
                    parsed_date = date.fromisoformat(str(raw_date).strip()[:10]).isoformat()
            except ValueError:
                parsed_date = None
        rec = {field: (None if field not in columns or _missing(row.get(field)) else str(row.get(field)).strip()) for field in FIELDS if field not in ("date", "complaint_id", "complaint_text")}
        rec.update(complaint_id=cid, complaint_text=text, date=parsed_date)
        if not rec.get("category") or not rec.get("department") or not rec.get("priority"):
            from app.services.classification import classify
            pred = classify(text, rec.get("category"))
            for key in ("category", "department", "priority", "confidence"):
                rec[key] = rec.get(key) or pred.get(key)
        cleaned.append(rec)
    if not cleaned: raise ValueError("No valid complaint records found.")
    return cleaned, {"columns": mapping, "input_rows": len(frame), "valid_rows": len(cleaned), "rejected_rows": errors, "missing_fields": [f for f, found in mapping.items() if not found]}
