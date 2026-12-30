"""Level-by-level summaries. Each person gets one summary of their own team's reports,
written for their supervisor. Lower levels see centre-level detail; higher levels see
totals, and child codes are dropped above the supervisor level. Every line keeps the IDs
of the reports behind it, so anyone can open the original words."""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Callable

from .findings import SEVERITY_RANK, Finding, attendance_rate, extract
from .model import OrgChart, Person, Report
from .visibility import visible_reports

KIND_LABEL = {
    "sam": "SAM (severe acute malnutrition) flags",
    "mam": "MAM (moderate acute malnutrition) flags",
    "underweight": "underweight flags",
    "stunting_risk": "stunting-risk flags",
    "stock_out": "ration stock-outs",
    "low_stock": "low ration stock",
    "low_attendance": "low attendance days",
    "infrastructure": "infrastructure problems",
}
CHILD_KINDS = {"sam", "mam", "underweight", "stunting_risk"}

# A rewriter can turn the plain lines into friendlier wording (for example an open LLM).
# It must return the same number of lines; sources and severities are kept from the input.
Rewriter = Callable[[list[str]], list[str]]


def _line(text: str, severity: str, sources: list[str]) -> dict:
    return {"text": text, "severity": severity, "source_report_ids": sorted(set(sources))}


def summarise_for(chart: OrgChart, person: Person, reports: list[Report]) -> list[dict]:
    mine = visible_reports(chart, person.person_id, reports)
    findings = extract(mine)
    detailed = person.role in ("anganwadi_worker", "teacher", "supervisor", "headmaster")
    lines: list[dict] = []
    by_kind: dict[str, list[Finding]] = defaultdict(list)
    for f in findings:
        by_kind[f.kind].append(f)
    for kind, group in by_kind.items():
        sev = min((f.severity for f in group), key=SEVERITY_RANK.get)
        sources = [s for f in group for s in f.source_report_ids]
        if detailed:
            for f in group:
                lines.append(_line(f"{f.centre_code}: {f.detail}", f.severity, f.source_report_ids))
            continue
        centres = sorted({f.centre_code for f in group})
        label = KIND_LABEL.get(kind, kind)
        n, k = len(group), len(centres)
        text = f"{label[0].upper() + label[1:]}: {n} in {k} centre{'s' if k != 1 else ''} ({', '.join(centres)})"
        if kind == "sam":
            not_referred = sum(1 for f in group if not f.extra.get("referred"))
            if not_referred:
                text += f"; {not_referred} not yet referred to a health facility"
        lines.append(_line(text, sev, sources))
    present, enrolled, ids = attendance_rate(mine)
    if enrolled:
        lines.append(_line(f"Attendance {present}/{enrolled} child-days ({100 * present / enrolled:.0f}%)", "info", ids))
    lines.sort(key=lambda l: (SEVERITY_RANK[l["severity"]], l["text"]))
    return lines


def rollup(chart: OrgChart, reports: list[Report], period_start: date, period_end: date,
           rewriter: Rewriter | None = None) -> dict[str, dict]:
    """Return one summary per person (keyed by person_id), in bottom-up order."""
    in_period = [r for r in reports if period_start <= r.reported_at.date() <= period_end]
    out: dict[str, dict] = {}
    for person in chart.level_order_bottom_up():
        lines = summarise_for(chart, person, in_period)
        if not lines:
            continue
        if rewriter is not None:
            new_texts = rewriter([l["text"] for l in lines])
            if len(new_texts) != len(lines):
                raise ValueError("rewriter must return one line per input line")
            for l, t in zip(lines, new_texts):
                l["text"] = t
        out[person.person_id] = {
            "schema_version": "0.1",
            "summary_id": f"sum-{person.person_id}-{period_end.isoformat()}",
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "written_by": person.person_id,
            "written_for": person.supervisor_id or person.person_id,
            "lines": lines,
        }
    return out
