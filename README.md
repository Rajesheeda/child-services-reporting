# Child Services Reporting Chain

**Problems at an anganwadi centre should reach the officer who can fix them in hours, not weeks, without losing who said what.**

This is an open-source (MIT), working prototype for the reporting chain behind children's services in India: anganwadi worker → supervisor → CDPO → district office. Frontline workers report in their own language. Each level gets a short summary of its own team's reports, ranked by urgency. Every line of every summary links back to the original reports. Officers' questions travel down the chain with a due date and escalate when they go overdue.

It runs today on a synthetic week of data from one ICDS project in Krishna district, Andhra Pradesh. It has not yet been used in the field.

## Why it matters for children

In Andhra Pradesh, as across India, nutrition and early-childhood services run through long human chains. A child flagged for severe acute malnutrition (SAM), a take-home-ration stock-out, a broken weighing scale or a leaking roof is noticed first by an anganwadi worker, usually a woman who reports in Telugu or speaks it better than she types. Those reports travel up as registers, spreadsheets and chat forwards. They arrive late, merged and softened, and nobody can trace a figure back to the person who reported it. Questions sent down get lost.

When a SAM child is not referred, or a centre runs out of rations for weeks, the cost is paid by young children.

## What it does (working now)

| | |
|---|---|
| **Structured reports in Telugu, English or Hindi** | Four report types: growth-monitoring flags, ration stock, attendance and infrastructure. The worker's own words are kept with the structured data. |
| **Summaries for every level** | Supervisors see centre-level detail. The CDPO and district see totals by issue, and child codes are dropped above the supervisor level. Lines are ranked: risk, blocker, issue, info. |
| **Every line is traceable** | Each summary line lists the report IDs behind it, so an officer can open the original words, who sent them and when. |
| **Questions with due dates** | An officer asks about a centre in their own team; the question goes to that centre's worker with a 48-hour due date, then moves one level up per day overdue, and the officer is alerted. A new report from the centre answers it. |
| **Officer questions** | "Which centres have ration stock-outs this week, and why?" returns the centres, the facts and the sources. Works with English and Telugu keywords. |
| **Team-only visibility** | Everyone sees only reports from their own team. |
| **Optional open LLM** | Summary lines can be rewritten in plainer language by an open-weight model on the department's own server (any OpenAI-compatible endpoint, such as Ollama or vLLM). Nothing requires it, and if it fails the plain lines are kept. |

No proprietary service is needed. The code is standard-library Python 3.10+; `jsonschema` is only used by the validator and the tests.

## Try it (2 minutes)

```
git clone https://github.com/Rajesheeda/child-services-reporting
cd child-services-reporting
python -m chain demo          # writes out/summaries.json and out/sample_output.md
pip install jsonschema        # only for the tests and the validator
python -m unittest discover -s tests -t .
```

The output from the synthetic week is committed in [docs/sample_output.md](docs/sample_output.md). An extract of what the district office receives:

```
risk     SAM (severe acute malnutrition) flags: 2 in 2 centres (AWC-KR-03, AWC-KR-11); 1 not yet referred to a health facility
blocker  Infrastructure problems: 3 in 3 centres (AWC-KR-06, AWC-KR-08, AWC-KR-12)
blocker  Ration stock-outs: 3 in 3 centres (AWC-KR-02, AWC-KR-03, AWC-KR-10)
issue    Low attendance days: 4 in 4 centres (AWC-KR-05, AWC-KR-06, AWC-KR-07, AWC-KR-08)
info     Attendance 1725/2106 child-days (82%)
```

Behind the first line is a voice report in Telugu from the worker at AWC-KR-03, which the officer can open in one step.

## Data and privacy

- **No child names, Aadhaar numbers, photos or addresses** in any report. The schema rejects unknown fields, so they cannot be slipped in. Children are referred to by a centre-local code, and those codes never appear above the supervisor level.
- **Reporter IDs are pseudonymous.** The mapping to real people stays with the department.
- **Designed to run on the department's own server**, including the optional language model, so reports need not leave the government's systems.
- **The sample data is synthetic.** Every person, centre and child in `data/` and `examples/` is made up.

See [docs/PRIVACY_AND_SAFEGUARDING.md](docs/PRIVACY_AND_SAFEGUARDING.md).

## Repository

```
chain/                     the reference implementation (model, findings, roll-up, questions, officer Q&A, optional LLM)
schema/                    JSON Schemas for a report and for a level-up summary (v0.1)
data/generate_synthetic.py builds the synthetic ICDS week; data/synthetic/ holds its output
examples/                  one hand-written example per report type, plus a summary
tests/                     13 tests: schema validity, traceability, privacy above supervisor level, visibility, escalation
tools/validate.py          checks any report or summary file against the schemas
docs/                      sample output, roadmap, privacy and safeguarding
```

## Status and roadmap

| | |
|---|---|
| Working now | Report schema v0.1, roll-up with sources, questions and escalation, officer Q&A, team visibility, tests, synthetic data |
| Not done yet | Use with real workers; voice capture (reports are accepted as already-transcribed text today); a web or phone interface |
| Next | Field-test the formats with anganwadi workers and supervisors, add Telugu voice capture, then a pilot in one ICDS project, subject to government permission |

See [docs/ROADMAP.md](docs/ROADMAP.md). Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Who builds it

HierachAI Technologies Private Limited, Andhra Pradesh, India: a 100% women-owned, DPIIT-recognised startup founded by Eeda Nagamani and E Navya, who come from a farming family in Krishna district. HierachAI builds AI agents that follow an organisation's reporting chart. This module is a separate, standalone open-source project. It does not need any HierachAI product to run.

Contact: https://hierachai.com

## Licence

MIT. See [LICENSE](LICENSE).
