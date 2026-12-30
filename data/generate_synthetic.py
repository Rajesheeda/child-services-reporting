"""Generate the synthetic dataset in data/synthetic/.

Everything here is made up: one ICDS project with 12 anganwadi centres in Krishna
district, Andhra Pradesh, over one week (4-9 January 2027). Centre codes, people and
children are fictional. Re-running with the same seed gives the same files.
"""
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
OUT = Path(__file__).resolve().parent / "synthetic"
rng = random.Random(2027)

people = [
    {"person_id": "pd-01", "role": "district_officer", "label": "Project Director, Women Development & Child Welfare (synthetic district office)", "supervisor_id": None, "centre_code": None},
    {"person_id": "cdpo-01", "role": "cdpo", "label": "Child Development Project Officer, ICDS Project A (synthetic)", "supervisor_id": "pd-01", "centre_code": None},
]
centres = []
for s in range(1, 4):
    sid = f"sup-0{s}"
    people.append({"person_id": sid, "role": "supervisor", "label": f"ICDS Supervisor, Sector {s} (synthetic)", "supervisor_id": "cdpo-01", "centre_code": None})
    for c in range(1, 5):
        n = (s - 1) * 4 + c
        code = f"AWC-KR-{n:02d}"
        centres.append(code)
        people.append({"person_id": f"aww-{n:02d}", "role": "anganwadi_worker", "label": f"Anganwadi worker, centre {code} (synthetic)", "supervisor_id": sid, "centre_code": code})
worker = {p["centre_code"]: p for p in people if p["centre_code"]}

reports = []
counter = 0


def add(centre, when, rtype, sev, lang, text, data, mode="typed"):
    global counter
    counter += 1
    w = worker[centre]
    reports.append({
        "schema_version": "0.1",
        "report_id": f"rpt-{counter:05d}",
        "report_type": rtype,
        "reported_at": when.isoformat(),
        "reporter": {"reporter_id": w["person_id"], "role": "anganwadi_worker", "supervisor_id": w["supervisor_id"]},
        "location": {"centre_code": centre, "project": "ICDS Project A (synthetic)", "district": "Krishna", "state": "Andhra Pradesh"},
        "original_text": text,
        "language": lang,
        "input_mode": mode,
        "severity": sev,
        "data": data,
    })


days = [date(2027, 1, 4) + timedelta(days=i) for i in range(6)]  # Monday to Saturday
enrolled = {c: rng.randint(22, 38) for c in centres}
rain_day = days[2]
rain_centres = {"AWC-KR-05", "AWC-KR-06", "AWC-KR-07", "AWC-KR-08"}

# Daily attendance from every centre.
for d in days:
    for c in centres:
        e = enrolled[c]
        if d == rain_day and c in rain_centres:
            p = rng.randint(int(e * 0.3), int(e * 0.5))
            text = f"ఈరోజు {e} మందిలో {p} మంది పిల్లలు మాత్రమే వచ్చారు. వర్షం వల్ల రోడ్డు బురదగా ఉంది."
            add(c, datetime(d.year, d.month, d.day, 11, rng.randint(0, 59), tzinfo=IST), "attendance", "issue", "te",
                text, {"date": d.isoformat(), "enrolled": e, "present": p, "low_attendance_reason": "rain_or_flood"}, "voice")
        else:
            p = rng.randint(int(e * 0.72), e)
            text = f"ఈరోజు హాజరు: {e} మందిలో {p} మంది." if rng.random() < 0.7 else f"Attendance today: {p} of {e} children."
            add(c, datetime(d.year, d.month, d.day, 10, rng.randint(0, 59), tzinfo=IST), "attendance", "info",
                "te" if "హాజరు" in text else "en", text,
                {"date": d.isoformat(), "enrolled": e, "present": p, "low_attendance_reason": "none"})

# Weekly take-home-ration stock from every centre (Monday), three stock-outs and one low.
for c in centres:
    when = datetime(2027, 1, 4, 15, rng.randint(0, 59), tzinfo=IST)
    if c in ("AWC-KR-02", "AWC-KR-03", "AWC-KR-10"):
        add(c, when, "ration_stock", "blocker", "te",
            "టేక్ హోమ్ రేషన్ ప్యాకెట్లు అయిపోయాయి. చివరి సరఫరా డిసెంబర్ 14న వచ్చింది. తల్లులు అడుగుతున్నారు.",
            {"item": "take_home_ration", "stock_qty": 0, "unit": "packets", "days_of_cover": 0, "stock_out": True, "last_supply_date": "2026-12-14"}, "voice")
    elif c == "AWC-KR-09":
        add(c, when, "ration_stock", "issue", "en", "Only 12 THR packets left, enough for about 2 days.",
            {"item": "take_home_ration", "stock_qty": 12, "unit": "packets", "days_of_cover": 2, "stock_out": False, "last_supply_date": "2026-12-20"})
    else:
        q = rng.randint(60, 140)
        add(c, when, "ration_stock", "info", "en", f"THR stock {q} packets.",
            {"item": "take_home_ration", "stock_qty": q, "unit": "packets", "days_of_cover": rng.randint(8, 20), "stock_out": False, "last_supply_date": "2026-12-28"})

# Growth monitoring flags (child codes are centre-local; no names).
add("AWC-KR-03", datetime(2027, 1, 5, 12, 10, tzinfo=IST), "growth_flag", "risk", "te",
    "C-07 బిడ్డ MUAC 111 mm, ఎరుపు రంగు. తల్లికి చెప్పాను, రేపు PHC కి పంపుతున్నాను.",
    {"child_code": "C-07", "age_months": 18, "sex": "f", "weight_kg": 7.1, "muac_mm": 111, "status": "sam", "action_taken": "referred_phc"}, "voice")
add("AWC-KR-11", datetime(2027, 1, 6, 12, 40, tzinfo=IST), "growth_flag", "risk", "te",
    "C-15 బాబు MUAC 113 mm. బరువు తక్కువగా ఉంది. ఇంకా ఎక్కడికీ పంపలేదు.",
    {"child_code": "C-15", "age_months": 26, "sex": "m", "weight_kg": 8.9, "muac_mm": 113, "status": "sam", "action_taken": "none_yet"}, "voice")
add("AWC-KR-06", datetime(2027, 1, 7, 11, 30, tzinfo=IST), "growth_flag", "issue", "en",
    "C-04 MUAC 121 mm (yellow). Counselled the mother on feeding.",
    {"child_code": "C-04", "age_months": 30, "sex": "f", "weight_kg": 10.2, "muac_mm": 121, "status": "mam", "action_taken": "counselled_parent"})

# Infrastructure.
add("AWC-KR-06", datetime(2027, 1, 4, 16, 5, tzinfo=IST), "infrastructure", "blocker", "te",
    "బరువు తూచే యంత్రం డిసెంబర్ 29 నుండి పనిచేయడం లేదు. పిల్లల బరువు చూడలేకపోతున్నాం.",
    {"category": "weighing_scale", "since_date": "2026-12-29", "usable": True, "reported_to_department": False}, "voice")
add("AWC-KR-08", datetime(2027, 1, 6, 17, 20, tzinfo=IST), "infrastructure", "blocker", "en",
    "Roof is leaking badly after the rain; children were moved to the veranda.",
    {"category": "roof_leak", "since_date": "2027-01-06", "usable": False, "reported_to_department": False})
add("AWC-KR-12", datetime(2027, 1, 8, 9, 50, tzinfo=IST), "infrastructure", "issue", "te",
    "తాగునీటి కుళాయి మూడు రోజులుగా రావడం లేదు. పక్కింటి నుండి నీళ్లు తెస్తున్నాం.",
    {"category": "drinking_water", "since_date": "2027-01-05", "usable": True, "reported_to_department": False}, "voice")

OUT.mkdir(exist_ok=True)
(OUT / "org.json").write_text(json.dumps(people, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
reports.sort(key=lambda r: r["reported_at"])
(OUT / "reports.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in reports), encoding="utf-8")
print(f"{len(people)} people, {len(reports)} reports written to {OUT}")
