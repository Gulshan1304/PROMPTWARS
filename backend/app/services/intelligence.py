from collections import Counter

CAUSES = {
    "Water supply": ("Localized pressure loss or recurring distribution-network fault", "Repeated low-pressure or outage reports may indicate a persistent network or valve issue. Complaint text alone cannot identify the asset.", "Inspect pressure logs, valve operations, and repair history for the reported locations."),
    "Roads": ("Underlying pavement or drainage failure", "Repeated road-surface damage can recur when the base or nearby drainage issue remains unresolved.", "Compare repair locations with drainage condition and prior work orders."),
    "Street lighting": ("Shared circuit, control, or fixture reliability problem", "Multiple lighting failures in a location can be consistent with a shared electrical or control fault.", "Check circuit boundaries, outage logs, and fixture maintenance records."),
    "Waste collection": ("Route capacity, access, or schedule mismatch", "Repeated missed or delayed collection reports may reflect a route-level scheduling or access constraint.", "Compare missed stops with route completion and vehicle dispatch records."),
    "Drainage": ("Recurring blockage or insufficient stormwater capacity", "Repeated drainage incidents may point to an unresolved obstruction or a location capacity constraint.", "Inspect inlet condition and compare incidents with rainfall and maintenance history."),
}


def hypotheses(group):
    cause, explanation, investigation = CAUSES.get(group["category"], ("A recurring local service or asset condition", "The reports share similar language or metadata; the available dataset does not isolate a cause.", "Review site inspections, work orders, and operational logs."))
    examples = group["complaints"][:3]
    return [{"title": cause, "explanation": explanation, "confidence": round(min(.82, .38 + .07 * (group["count"] - 1) + .04 * bool(group["locations"])), 2), "confidence_note": "Rule-based evidence coverage indicator: it increases with group size and reported locations; it is not a calibrated probability.", "evidence": [f"{group['count']} similar complaints grouped by text similarity and category", *(f"Reports at {loc}" for loc in group["locations"][:2]), *(f"{c.complaint_id}: {c.complaint_text[:130]}" for c in examples)], "alternatives": ["Several unrelated incidents may have been grouped because descriptions use similar terms.", "An isolated event or external condition may explain the reports."], "missing_data": ["Asset or work-order identifiers", "Inspection and repair history", "Exact incident coordinates and timestamps"], "investigation": investigation, "label": "AI-generated hypothesis · requires human verification"}]


def recommendations(group):
    cause = hypotheses(group)[0]
    department = (group["departments"] or ["Operations"])[0]
    priority = "High" if group["count"] >= 5 else "Medium"
    basis = f"Generated from {group['count']} similar complaints in {group['category']} with evidence from the selected dataset."
    return [
        {"title": cause["investigation"], "kind": "Investigation", "department": department, "priority": priority, "expected_impact": f"Clarify whether a shared cause explains {group['count']} repeated reports", "deadline": "Within 14 days", "verification": "Record inspection findings and compare new complaints for this issue over the following 30 days", "reason": basis, "issue_id": group["id"], "status": "Suggested"},
        {"title": "Correct the condition confirmed during inspection", "kind": "Corrective action", "department": department, "priority": priority, "expected_impact": "Resolve the verified fault associated with the repeated reports", "deadline": "After investigation", "verification": "Attach the completed work order and confirm the reported service condition has cleared", "reason": f"This step follows the investigation recommendation; the underlying cause is not yet verified. {basis}", "issue_id": group["id"], "status": "Suggested"},
        {"title": "Add this issue to a recurrence watch and preventive review", "kind": "Preventive action", "department": department, "priority": "Medium", "expected_impact": "Detect recurrence early and prompt review of relevant locations or assets", "deadline": "Within 30 days", "verification": "Review new complaints for this issue monthly and compare the next 30-day count with the prior period", "reason": f"The group contains {group['count']} similar reports across the available reporting period. {basis}", "issue_id": group["id"], "status": "Suggested"},
    ]
