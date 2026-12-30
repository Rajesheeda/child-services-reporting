"""Turn raw reports into findings: the facts a supervisor or officer needs to act on."""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import Report

SEVERITY_RANK = {"risk": 0, "blocker": 1, "issue": 2, "info": 3}
LOW_ATTENDANCE = 0.6  # below 60% present is flagged
LOW_STOCK_DAYS = 3
ACTION_LABEL = {
    "none_yet": "none yet",
    "counselled_parent": "parent counselled",
    "referred_phc": "referred to PHC",
    "referred_nrc": "referred to NRC (nutrition rehabilitation centre)",
    "supplementary_food_started": "supplementary food started",
}


@dataclass
class Finding:
    kind: str  # e.g. "sam", "stock_out", "low_attendance"
    severity: str
    centre_code: str
    detail: str
    source_report_ids: list[str] = field(default_factory=list)
    extra: dict = field(default_factory=dict)


def extract(reports: list[Report]) -> list[Finding]:
    out: list[Finding] = []
    latest_stock: dict[tuple[str, str], Report] = {}
    for r in sorted(reports, key=lambda r: r.reported_at):
        d = r.data
        if r.report_type == "growth_flag":
            status = d["status"]
            if status in ("sam", "mam", "underweight", "stunting_risk"):
                sev = "risk" if status == "sam" else "issue"
                referred = d["action_taken"] in ("referred_phc", "referred_nrc")
                out.append(Finding(status, sev, r.centre_code,
                                   f"child {d['child_code']} ({d['age_months']} months) flagged {status.upper()}"
                                   + (f", MUAC {d['muac_mm']:g} mm" if "muac_mm" in d else "")
                                   + f"; action: {ACTION_LABEL.get(d['action_taken'], d['action_taken'])}",
                                   [r.report_id], {"referred": referred}))
        elif r.report_type == "ration_stock":
            latest_stock[(r.centre_code, d["item"])] = r
        elif r.report_type == "attendance":
            rate = d["present"] / d["enrolled"] if d["enrolled"] else 1.0
            if rate < LOW_ATTENDANCE:
                reason = d.get("low_attendance_reason", "other").replace("_", " ")
                out.append(Finding("low_attendance", "issue", r.centre_code,
                                   f"{d['present']}/{d['enrolled']} children present on {d['date']} ({reason})",
                                   [r.report_id], {"rate": rate}))
        elif r.report_type == "infrastructure":
            stops_growth = d["category"] in ("weighing_scale", "growth_chart")
            sev = "blocker" if (not d["usable"] or stops_growth) else "issue"
            what = d["category"].replace("_", " ")
            note = " - growth monitoring stopped" if stops_growth else ""
            out.append(Finding("infrastructure", sev, r.centre_code,
                               f"{what} problem since {d['since_date']}{note}",
                               [r.report_id], {"category": d["category"]}))
    for (centre, item), r in latest_stock.items():
        d = r.data
        name = d["item"].replace("_", " ")
        if d.get("stock_out") or d["days_of_cover"] == 0:
            out.append(Finding("stock_out", "blocker", centre,
                               f"{name} stock-out (last supply {d.get('last_supply_date', 'unknown')})",
                               [r.report_id], {"item": item}))
        elif d["days_of_cover"] <= LOW_STOCK_DAYS:
            out.append(Finding("low_stock", "issue", centre,
                               f"{name}: {d['days_of_cover']:g} days of stock left", [r.report_id], {"item": item}))
    return out


def attendance_rate(reports: list[Report]) -> tuple[int, int, list[str]]:
    present = enrolled = 0
    ids = []
    for r in reports:
        if r.report_type == "attendance":
            present += r.data["present"]
            enrolled += r.data["enrolled"]
            ids.append(r.report_id)
    return present, enrolled, ids
