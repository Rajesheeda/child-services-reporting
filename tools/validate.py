"""Validate example or real report files against the schemas.

Usage: python tools/validate.py FILE [FILE ...]
Files with a "summary_id" are checked against summary.schema.json, others against report.schema.json.
"""
import json
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    sys.exit("Install the checker first: pip install jsonschema")

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schema"
VALIDATORS = {
    name: Draft202012Validator(json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text(encoding="utf-8")), format_checker=FormatChecker())
    for name in ("report", "summary")
}


def main(paths):
    failed = 0
    for path in paths:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        kind = "summary" if "summary_id" in doc else "report"
        errors = sorted(VALIDATORS[kind].iter_errors(doc), key=lambda e: list(e.path))
        if kind == "report" and doc.get("report_type") == "attendance":
            data = doc.get("data", {})
            if data.get("present", 0) > data.get("enrolled", 0):
                errors.append("present is larger than enrolled")
        if errors:
            failed += 1
            print(f"FAIL {path} ({kind})")
            for err in errors:
                print("   ", getattr(err, "message", err))
        else:
            print(f"ok   {path} ({kind})")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
