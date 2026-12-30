"""Answer an officer's question from their own team's reports, with the sources.

This reference version matches a few common questions by keyword (English and Telugu).
The answer lists the centres, the facts and the report IDs behind each fact.
"""
from __future__ import annotations

from datetime import date

from .findings import extract
from .model import OrgChart, Report
from .visibility import visible_reports

INTENTS = {
    "stock_out": ["stock-out", "stockout", "stock out", "ration", "రేషన్", "నిల్వ"],
    "sam": ["sam", "malnutrition", "severe", "పోషకాహార లోపం", "muac"],
    "low_attendance": ["attendance", "absent", "హాజరు"],
    "infrastructure": ["building", "scale", "water", "toilet", "infrastructure", "భవనం", "తూకం"],
}


def detect_intent(question: str) -> str | None:
    q = question.lower()
    for intent, words in INTENTS.items():
        if any(w in q for w in words):
            return intent
    return None


def answer(chart: OrgChart, viewer_id: str, reports: list[Report], question: str,
           period_start: date, period_end: date) -> dict:
    intent = detect_intent(question)
    if intent is None:
        return {"question": question, "answer": "Not understood. Try asking about stock-outs, SAM flags, attendance or buildings.", "facts": []}
    mine = [r for r in visible_reports(chart, viewer_id, reports)
            if period_start <= r.reported_at.date() <= period_end]
    facts = [f for f in extract(mine) if f.kind == intent or (intent == "stock_out" and f.kind == "low_stock")]
    if not facts:
        return {"question": question, "answer": "No such reports from your team in this period.", "facts": []}
    rows = [{"centre": f.centre_code, "fact": f.detail, "severity": f.severity,
             "reported_by": next(r.reporter_id for r in mine if r.report_id == f.source_report_ids[0]),
             "source_report_ids": f.source_report_ids} for f in facts]
    rows.sort(key=lambda x: x["centre"])
    centres = sorted({x["centre"] for x in rows})
    return {"question": question,
            "answer": f"{len(rows)} matching report(s) from {len(centres)} centre(s): {', '.join(centres)}.",
            "facts": rows}
