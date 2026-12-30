"""Questions that travel down the chain with a due date, and escalate when overdue.

A person may ask about any centre inside their own team. The question goes to the
frontline worker for that centre. If it is not answered by the due date, it moves to
that worker's supervisor, then one more level up for every further day overdue. It never
moves past the person who asked: when it would reach them, they are alerted instead.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .model import OrgChart, Report

DUE_HOURS = 48
ESCALATE_EVERY_HOURS = 24


@dataclass
class Question:
    question_id: str
    asked_by: str
    asked_to: str
    centre_code: str
    report_type: str  # the kind of report that would answer it
    text: str
    asked_at: datetime
    due_at: datetime
    answered_by_report: str | None = None
    escalation_path: list[str] = field(default_factory=list)


def ask(chart: OrgChart, qid: str, asked_by: str, centre_code: str, report_type: str, text: str,
        asked_at: datetime) -> Question:
    worker = chart.worker_for_centre(centre_code)
    if worker.person_id not in chart.team(asked_by):
        raise PermissionError(f"{asked_by} can only ask about centres in their own team")
    return Question(qid, asked_by, worker.person_id, centre_code, report_type, text,
                    asked_at, asked_at + timedelta(hours=DUE_HOURS))


def update(chart: OrgChart, q: Question, reports: list[Report], now: datetime) -> dict:
    """Check for an answer, then work out who is responsible for chasing it now."""
    if q.answered_by_report is None:
        for r in sorted(reports, key=lambda r: r.reported_at):
            if (r.centre_code == q.centre_code and r.report_type == q.report_type
                    and q.asked_at <= r.reported_at <= now):
                q.answered_by_report = r.report_id
                break
    if q.answered_by_report:
        return {"status": "answered", "answer_report_id": q.answered_by_report, "holder": q.asked_by}
    if now <= q.due_at:
        return {"status": "open", "holder": q.asked_to, "due_at": q.due_at.isoformat()}
    hours_over = (now - q.due_at).total_seconds() / 3600
    steps = 1 + int(hours_over // ESCALATE_EVERY_HOURS)
    holder = chart.people[q.asked_to]
    path = []
    asker_alerted = False
    for _ in range(steps):
        nxt = holder.supervisor_id
        if nxt is None or nxt == q.asked_by:
            asker_alerted = True
            break
        holder = chart.people[nxt]
        path.append(holder.person_id)
    q.escalation_path = path
    return {"status": "overdue", "holder": holder.person_id, "escalated_to": path,
            "asker_alerted": asker_alerted, "hours_overdue": round(hours_over, 1)}
