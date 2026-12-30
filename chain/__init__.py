"""Child services reporting chain: a small, fully open reference implementation.

Frontline reports go in at the bottom of a reporting chart. Each level gets a short
summary of its own team's reports, and every summary line keeps the IDs of the reports
it came from. Questions travel down the chart with a due date and escalate one level up
when they go overdue. Everyone sees only their own team.
"""

__version__ = "0.2.0"
