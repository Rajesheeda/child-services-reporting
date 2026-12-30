"""Data model: people in a reporting chart, frontline reports, and questions."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class Person:
    person_id: str
    role: str
    label: str  # job title and place, never a real name in shared data
    supervisor_id: str | None
    centre_code: str | None = None


@dataclass(frozen=True)
class Report:
    report_id: str
    report_type: str
    reported_at: datetime
    reporter_id: str
    centre_code: str
    severity: str
    language: str
    original_text: str
    data: dict

    @staticmethod
    def from_json(doc: dict) -> "Report":
        return Report(
            report_id=doc["report_id"],
            report_type=doc["report_type"],
            reported_at=datetime.fromisoformat(doc["reported_at"]),
            reporter_id=doc["reporter"]["reporter_id"],
            centre_code=doc["location"]["centre_code"],
            severity=doc["severity"],
            language=doc["language"],
            original_text=doc["original_text"],
            data=doc["data"],
        )


@dataclass
class OrgChart:
    people: dict[str, Person] = field(default_factory=dict)

    @staticmethod
    def load(path: str | Path) -> "OrgChart":
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
        chart = OrgChart()
        for row in rows:
            chart.people[row["person_id"]] = Person(**row)
        chart._check()
        return chart

    def _check(self) -> None:
        roots = [p for p in self.people.values() if p.supervisor_id is None]
        if len(roots) != 1:
            raise ValueError(f"the chart needs exactly one top person, found {len(roots)}")
        for p in self.people.values():
            if p.supervisor_id is not None and p.supervisor_id not in self.people:
                raise ValueError(f"{p.person_id} reports to unknown {p.supervisor_id}")
            seen, cur = set(), p
            while cur.supervisor_id is not None:
                if cur.person_id in seen:
                    raise ValueError(f"loop in the chart at {cur.person_id}")
                seen.add(cur.person_id)
                cur = self.people[cur.supervisor_id]

    @property
    def top(self) -> Person:
        return next(p for p in self.people.values() if p.supervisor_id is None)

    def direct_reports(self, person_id: str) -> list[Person]:
        return sorted((p for p in self.people.values() if p.supervisor_id == person_id), key=lambda p: p.person_id)

    def team(self, person_id: str) -> set[str]:
        """The person and everyone below them."""
        out, stack = set(), [person_id]
        while stack:
            pid = stack.pop()
            out.add(pid)
            stack.extend(p.person_id for p in self.direct_reports(pid))
        return out

    def worker_for_centre(self, centre_code: str) -> Person:
        for p in self.people.values():
            if p.centre_code == centre_code and p.role in ("anganwadi_worker", "teacher"):
                return p
        raise KeyError(f"no frontline worker for centre {centre_code}")

    def level_order_bottom_up(self) -> list[Person]:
        depth = {}
        for pid in self.people:
            d, cur = 0, self.people[pid]
            while cur.supervisor_id is not None:
                d, cur = d + 1, self.people[cur.supervisor_id]
            depth[pid] = d
        return sorted(self.people.values(), key=lambda p: (-depth[p.person_id], p.person_id))


def load_reports(path: str | Path) -> list[Report]:
    reports = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            reports.append(Report.from_json(json.loads(line)))
    return reports
