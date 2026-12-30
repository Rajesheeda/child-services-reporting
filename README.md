# Child Services Reporting Chain

An open data format and reference tools for reporting on children's services up a chain of command, from the frontline worker to the district, with every summary traceable to the person who reported it.

**Status: early draft (schema v0.1).** This repository holds the report formats, the data schema, example files and a validator. The reporting-chain software that uses them is being built on the HierachAI platform; the parts funded for this module will be released here under the MIT licence.

## The problem

Children's services in India run through long human chains:

- Anganwadi worker → supervisor → CDPO → district officer → state, for nutrition and early childhood care (ICDS).
- Teacher → headmaster → mandal education officer → district education officer, for schools.

Field problems such as a child flagged for severe acute malnutrition, a take-home-ration stock-out, a broken centre building or a teacher vacancy reach decision makers days late, softened, or not at all. Reports travel as paper registers, spreadsheets and chat forwards, and nobody can trace who reported what.

## What this module defines

One JSON format for a frontline report, with four report types:

| Type | What it records |
|---|---|
| `growth_flag` | A child's growth-monitoring result that needs attention (SAM, MAM, underweight, stunting risk) and the action taken |
| `ration_stock` | Stock of take-home ration and hot-cooked-meal supplies, days of cover left, and any stock-out |
| `attendance` | Enrolled vs. present children for a day, with the reason for low attendance |
| `infrastructure` | A problem with the centre or school building, water, toilet, electricity or equipment |

Every report carries:

- **who** reported it (a role and a pseudonymous ID, never a child's name);
- **where** it sits in the chain (the reporter's supervisor ID), so summaries can roll up level by level;
- **the original words**, in the language they were given (Telugu, Hindi or English, typed or transcribed from voice);
- **a severity** (`info`, `issue`, `blocker`, `risk`), so urgent items rise first.

Summaries written for the next level up keep `source_report_ids`, so a district officer can always open the original report behind any line.

## Privacy by design

- No child names, Aadhaar numbers, photos or addresses. Children are referred to by a centre-local code only.
- Reporter IDs are pseudonymous; the mapping to real people stays with the department.
- Each person sees only their own team's reports.

## Files

```
schema/report.schema.json     JSON Schema (draft 2020-12) for one report
schema/summary.schema.json    JSON Schema for a level-up summary
examples/                     Fictional example reports and a summary
tools/validate.py             Checks files against the schemas
docs/ROADMAP.md               What is planned and when
```

Validate the examples:

```
pip install jsonschema
python tools/validate.py examples/*.json
```

## Roadmap (short)

1. Report formats and schema (this draft).
2. Voice reporting in Telugu, tested with frontline workers.
3. A pilot in one ICDS project, subject to government permission.
4. Published results and a deployment guide for states and NGOs.

See [docs/ROADMAP.md](docs/ROADMAP.md).

## About

Built by HierachAI Technologies Private Limited, Andhra Pradesh, India (a 100% women-owned, DPIIT-recognised startup). HierachAI gives every role in an organisation its own AI agent, placed in the reporting chart, so questions travel down the chain and sourced answers come back up. Indian patent application 202541123659 is published (pending).

Contact: https://hierachai.com

## Licence

MIT. See [LICENSE](LICENSE).
