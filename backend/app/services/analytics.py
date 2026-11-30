from collections import Counter, defaultdict
import re
import math


def recurrence_groups(complaints, threshold=0.35):
    if len(complaints) < 2: return []
    texts = [c.complaint_text.lower() for c in complaints]
    # Transparent word and bigram TF-IDF cosine baseline; needs no model downloads.
    stop = {"the", "and", "for", "with", "near", "this", "that", "again", "there", "have", "from", "after", "along", "into", "please", "check", "service", "issue", "request", "report", "reported", "complaint", "customer", "resident", "water", "supply", "road", "roads", "street", "light", "lights", "drain", "drainage", "waste", "collection", "garbage", "pothole", "lamp", "lamps"}
    token_rows = []
    for text in texts:
        words = re.findall(r"[a-z0-9]{3,}", text)
        tokens = words + [f"{a}_{b}" for a, b in zip(words, words[1:])]
        token_rows.append(Counter(t for t in tokens if not any(w in stop for w in t.split("_"))))
    docfreq = Counter(t for row in token_rows for t in row)
    vectors = [{t: count * (1 + math.log((1 + len(texts)) / (1 + docfreq[t]))) for t, count in row.items()} for row in token_rows]
    sims = [[0.0] * len(vectors) for _ in vectors]
    norms = [sum(v * v for v in row.values()) ** .5 for row in vectors]
    for i in range(len(vectors)):
        for j in range(i, len(vectors)):
            dot = sum(value * vectors[j].get(term, 0) for term, value in vectors[i].items())
            score = dot / (norms[i] * norms[j]) if norms[i] and norms[j] else 0
            sims[i][j] = sims[j][i] = score
    # Complete-link grouping prevents a chain of weak pair matches from joining
    # distinct problems just because each neighboring pair shares generic language.
    clusters, assigned = [], set()
    for i, complaint in enumerate(complaints):
        if i in assigned: continue
        cat_i = (complaint.category or "").strip().lower()
        cluster = [i]
        for j in range(i + 1, len(complaints)):
            if j in assigned: continue
            cat_j = (complaints[j].category or "").strip().lower()
            category_ok = bool(cat_i and cat_j and cat_i == cat_j)
            if not category_ok and cat_i != cat_j: continue
            required = threshold if category_ok else max(threshold, 0.58)
            if all(float(sims[k][j]) >= required for k in cluster):
                cluster.append(j)
        assigned.update(cluster)
        if len(cluster) > 1: clusters.append(cluster)
    buckets = [[complaints[i] for i in cluster] for cluster in clusters]
    groups = []
    for rows in buckets:
        by_cat = Counter(c.category or "Unclassified" for c in rows)
        cat = by_cat.most_common(1)[0][0]
        groups.append({"id": f"issue-{min(c.id for c in rows)}", "title": f"{cat}: {common_theme(rows)}", "category": cat, "count": len(rows), "first_reported": min((c.date for c in rows if c.date), default=None), "last_reported": max((c.date for c in rows if c.date), default=None), "locations": sorted({c.location for c in rows if c.location}), "departments": sorted({c.department for c in rows if c.department}), "complaints": rows, "trend": monthly_counts(rows)})
    return sorted(groups, key=lambda g: g["count"], reverse=True)


def common_theme(rows):
    from collections import Counter
    import re
    stops = {"water", "street", "road", "service", "complaint", "issue", "reported", "area", "near", "still", "again", "since", "please", "customer", "resident", "request"}
    words = Counter(w for c in rows for w in re.findall(r"[a-z]{4,}", c.complaint_text.lower()) if w not in stops)
    return " ".join(w for w, _ in words.most_common(2)) or "repeated reports"


def monthly_counts(rows):
    counts = Counter(c.date.strftime("%Y-%m") for c in rows if c.date)
    return [{"month": k, "count": v} for k, v in sorted(counts.items())]


def dashboard(complaints):
    n = len(complaints); resolved = [c for c in complaints if (c.status or "").lower() in ("resolved", "closed", "complete")]
    groups = recurrence_groups(complaints); recurring = set(c.id for g in groups for c in g["complaints"])
    cat = Counter(c.category or "Unclassified" for c in complaints)
    dept = Counter(c.department or "Unassigned" for c in complaints)
    trend = Counter(c.date.strftime("%Y-%m") for c in complaints if c.date)
    locs = Counter(c.location for c in complaints if c.location)
    # Reliable resolution duration needs a resolved_at timestamp; the MVP schema does not include one.
    avg = None
    return {"total": n, "resolved": len(resolved), "open": n - len(resolved), "recurring": len(recurring), "recurrence_rate": round(100 * len(recurring) / n, 1) if n else 0, "avg_resolution_days": avg, "high_risk": sum(1 for g in groups if g["count"] >= 4), "trend": [{"month": k, "count": v} for k, v in sorted(trend.items())], "categories": [{"name": k, "value": v} for k, v in cat.most_common()], "departments": [{"name": k, "value": v} for k, v in dept.most_common()], "hotspots": [{"name": k, "value": v} for k, v in locs.most_common(6)], "top_issues": [{k: v for k, v in g.items() if k != "complaints"} for g in groups[:6]]}
