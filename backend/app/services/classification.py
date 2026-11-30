import re

CATEGORY_RULES = {
    "Water supply": ["water", "pipe", "supply", "pressure", "leak", "valve", "tap"],
    "Roads": ["road", "pothole", "pavement", "asphalt", "street damage", "surface"],
    "Street lighting": ["light", "lamp", "streetlight", "street light", "bulb", "dark", "pole"],
    "Waste collection": ["waste", "garbage", "bin", "collection", "trash", "rubbish", "missed pickup"],
    "Drainage": ["drain", "flood", "sewer", "blocked", "stormwater", "waterlogging", "manhole"],
}
DEPARTMENTS = {"Water supply": "Water Services", "Roads": "Public Works", "Street lighting": "Electrical Services", "Waste collection": "Sanitation", "Drainage": "Stormwater Management"}


def classify(text: str, existing_category: str | None = None):
    body = (text or "").lower()
    ranked = sorted(((sum(len(re.findall(r"\b" + re.escape(term) + r"\b", body)) for term in terms), name) for name, terms in CATEGORY_RULES.items()), reverse=True)
    score, category = ranked[0]
    if score == 0:
        category, confidence = (existing_category or "Other"), 0.35
    else:
        confidence = min(0.94, 0.55 + score * 0.09)
    urgent_terms = ("unsafe", "electrical hazard", "burst", "flooded home", "medical", "sparking", "collapse")
    priority = "High" if any(term in body for term in urgent_terms) else ("Medium" if score else "Low")
    keywords = [term for term in CATEGORY_RULES.get(category, []) if term in body][:4]
    return {"category": category, "department": DEPARTMENTS.get(category), "priority": priority, "confidence": round(confidence, 2), "keywords": keywords}
