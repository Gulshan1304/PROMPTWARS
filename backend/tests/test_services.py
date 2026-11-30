from datetime import date
from types import SimpleNamespace
import pytest
from app.services.validation import clean_records
from app.services.classification import classify
from app.services.analytics import recurrence_groups
from app.services.intelligence import hypotheses, recommendations


def test_partial_dataset_fields_are_accepted_and_missing_text_rejected():
    records, report = clean_records([{"description": "Water pressure is low", "ward": "North"}, {"description": "  ", "ward": "South"}])
    assert len(records) == 1
    assert records[0]["location"] == "North"
    assert records[0]["category"] == "Water supply"
    assert report["valid_rows"] == 1
    assert report["missing_fields"]
    assert report["rejected_rows"][0]["reason"] == "Missing complaint text"


def test_classification_uses_transparent_keywords():
    result = classify("Street light is sparking and street is dark")
    assert result["category"] == "Street lighting"
    assert result["department"] == "Electrical Services"
    assert result["priority"] == "High"
    assert 0 < result["confidence"] <= 1


def test_similarity_groups_repeated_reports_and_links_cautious_hypothesis():
    rows = [SimpleNamespace(id=i, complaint_id=f"X-{i}", complaint_text=text, date=date(2026, 1, i), location="Oak Street", department="Water Services", category="Water supply") for i, text in enumerate([
        "Water pressure is low again on Oak Street in the morning",
        "Low water pressure continues on Oak Street every morning",
        "Low water pressure on Oak Street is still recurring",
    ], start=1)]
    groups = recurrence_groups(rows)
    assert len(groups) == 1
    assert groups[0]["count"] >= 2
    cause = hypotheses(groups[0])[0]
    assert "hypothesis" in cause["label"].lower()
    assert cause["evidence"]
    action = recommendations(groups[0])[0]
    assert action["issue_id"] == groups[0]["id"]
    assert action["reason"]
    assert len(recommendations(groups[0])) == 3
    assert {a["kind"] for a in recommendations(groups[0])} == {"Investigation", "Corrective action", "Preventive action"}


def test_generic_terms_do_not_form_a_recurrence_group():
    rows = [SimpleNamespace(id=i, complaint_id=str(i), complaint_text=f"Please check the service issue request {word}", date=None, location=None, department=None, category=None) for i, word in enumerate(["alpha", "bravo", "charlie"], start=1)]
    assert recurrence_groups(rows) == []
