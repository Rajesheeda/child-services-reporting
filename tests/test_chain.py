import json
import re
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from chain.ask import answer, detect_intent
from chain.llm import make_rewriter
from chain.model import OrgChart, Report, load_reports
from chain.questions import ask, update
from chain.rollup import rollup
from chain.visibility import visible_reports

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "synthetic"
IST = timezone(timedelta(hours=5, minutes=30))
START, END = date(2027, 1, 4), date(2027, 1, 9)

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:  # pragma: no cover
    Draft202012Validator = None


def schema(name):
    return Draft202012Validator(json.loads((ROOT / "schema" / f"{name}.schema.json").read_text(encoding="utf-8")),
                                format_checker=FormatChecker())


class ChainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chart = OrgChart.load(DATA / "org.json")
        cls.reports = load_reports(DATA / "reports.jsonl")
        cls.summaries = rollup(cls.chart, cls.reports, START, END)

    @unittest.skipIf(Draft202012Validator is None, "pip install jsonschema")
    def test_synthetic_reports_match_schema(self):
        v = schema("report")
        for line in (DATA / "reports.jsonl").read_text(encoding="utf-8").splitlines():
            errors = list(v.iter_errors(json.loads(line)))
            self.assertEqual(errors, [], line[:80])

    @unittest.skipIf(Draft202012Validator is None, "pip install jsonschema")
    def test_summaries_match_schema(self):
        v = schema("summary")
        for pid, s in self.summaries.items():
            self.assertEqual(list(v.iter_errors(s)), [], pid)

    def test_every_line_traces_to_reports_in_the_writers_team(self):
        by_id = {r.report_id: r for r in self.reports}
        for pid, s in self.summaries.items():
            team = self.chart.team(pid)
            for line in s["lines"]:
                self.assertTrue(line["source_report_ids"])
                for rid in line["source_report_ids"]:
                    self.assertIn(rid, by_id)
                    self.assertIn(by_id[rid].reporter_id, team, f"{pid} cites a report outside its team")

    def test_no_child_codes_above_supervisor_level(self):
        for pid in ("cdpo-01", "pd-01"):
            for line in self.summaries[pid]["lines"]:
                self.assertIsNone(re.search(r"\bC-\d+", line["text"]), line["text"])

    def test_district_summary_finds_the_planted_problems(self):
        text = " ".join(l["text"] for l in self.summaries["cdpo-01"]["lines"])
        self.assertIn("SAM (severe acute malnutrition) flags: 2 in 2 centres", text)
        self.assertIn("1 not yet referred", text)
        self.assertIn("Ration stock-outs: 3 in 3 centres", text)
        self.assertEqual(self.summaries["cdpo-01"]["lines"][0]["severity"], "risk")

    def test_visibility_is_team_only(self):
        mine = visible_reports(self.chart, "aww-05", self.reports)
        self.assertTrue(mine)
        self.assertTrue(all(r.reporter_id == "aww-05" for r in mine))
        sup2 = {r.reporter_id for r in visible_reports(self.chart, "sup-02", self.reports)}
        self.assertEqual(sup2, {"aww-05", "aww-06", "aww-07", "aww-08"})

    def test_cannot_ask_outside_own_team(self):
        with self.assertRaises(PermissionError):
            ask(self.chart, "q", "sup-01", "AWC-KR-10", "ration_stock", "?", datetime(2027, 1, 6, tzinfo=IST))

    def test_question_escalates_one_level_and_stops_below_the_asker(self):
        asked = datetime(2027, 1, 6, 18, 0, tzinfo=IST)
        q = ask(self.chart, "q", "cdpo-01", "AWC-KR-10", "ration_stock", "?", asked)
        self.assertEqual(q.asked_to, "aww-10")
        self.assertEqual(update(self.chart, q, self.reports, asked + timedelta(hours=24))["status"], "open")
        st = update(self.chart, q, self.reports, asked + timedelta(hours=50))
        self.assertEqual((st["status"], st["holder"], st["asker_alerted"]), ("overdue", "sup-03", False))
        st = update(self.chart, q, self.reports, asked + timedelta(hours=80))
        self.assertEqual((st["holder"], st["asker_alerted"]), ("sup-03", True))

    def test_a_new_report_answers_the_question(self):
        asked = datetime(2027, 1, 6, 18, 0, tzinfo=IST)
        q = ask(self.chart, "q", "cdpo-01", "AWC-KR-10", "ration_stock", "?", asked)
        reply = Report("rpt-reply", "ration_stock", asked + timedelta(hours=5), "aww-10", "AWC-KR-10", "info", "en",
                       "Supply arrived: 120 packets.", {"item": "take_home_ration", "stock_qty": 120, "unit": "packets", "days_of_cover": 15})
        st = update(self.chart, q, self.reports + [reply], asked + timedelta(hours=60))
        self.assertEqual((st["status"], st["answer_report_id"]), ("answered", "rpt-reply"))

    def test_officer_question_in_english_and_telugu(self):
        self.assertEqual(detect_intent("Which centres have ration stock-outs?"), "stock_out")
        self.assertEqual(detect_intent("ఏ కేంద్రాల్లో రేషన్ లేదు?"), "stock_out")
        res = answer(self.chart, "pd-01", self.reports, "Which centres have ration stock-outs this week?", START, END)
        centres = {f["centre"] for f in res["facts"]}
        self.assertEqual(centres, {"AWC-KR-02", "AWC-KR-03", "AWC-KR-09", "AWC-KR-10"})
        res = answer(self.chart, "sup-01", self.reports, "ration stock-outs?", START, END)
        self.assertEqual({f["centre"] for f in res["facts"]}, {"AWC-KR-02", "AWC-KR-03"})

    def test_llm_rewriter_falls_back_to_plain_lines(self):
        rewrite = make_rewriter("http://127.0.0.1:9", "none", timeout=1)
        self.assertEqual(rewrite(["a", "b"]), ["a", "b"])

    def test_rewriter_must_keep_line_count(self):
        with self.assertRaises(ValueError):
            rollup(self.chart, self.reports, START, END, rewriter=lambda lines: lines[:1])

    def test_org_chart_rejects_loops(self):
        rows = [{"person_id": "a", "role": "cdpo", "label": "x", "supervisor_id": None},
                {"person_id": "b", "role": "supervisor", "label": "x", "supervisor_id": "c"},
                {"person_id": "c", "role": "supervisor", "label": "x", "supervisor_id": "b"}]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "org.json"
            p.write_text(json.dumps(rows), encoding="utf-8")
            with self.assertRaises(ValueError):
                OrgChart.load(p)


if __name__ == "__main__":
    unittest.main()
