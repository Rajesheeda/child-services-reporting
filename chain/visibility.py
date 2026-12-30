"""Team-only visibility: a person sees reports from their own team and nobody else's."""
from __future__ import annotations

from .model import OrgChart, Report


def visible_reports(chart: OrgChart, viewer_id: str, reports: list[Report]) -> list[Report]:
    team = chart.team(viewer_id)
    return [r for r in reports if r.reporter_id in team]
