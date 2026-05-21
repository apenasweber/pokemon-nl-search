"""
Standalone eval script for the Pokemon natural-language search extractor.
Runs against evals/cases.json and writes results to evals/last_run.txt.
Usage: /path/to/backend/.venv/bin/python evals/run_evals.py
"""

import sys
import os
import json
import io
from pathlib import Path

# ---------------------------------------------------------------------------
# Bootstrap: add backend/ to sys.path, then set up Django
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
EVALS_DIR = REPO_ROOT / "evals"

sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

import django
django.setup()

from search.extractor import extract_facets  # noqa: E402

# ---------------------------------------------------------------------------
# Capture all output so we can also write it to last_run.txt
# ---------------------------------------------------------------------------
_output_lines: list[str] = []


def emit(line: str = "") -> None:
    print(line)
    _output_lines.append(line)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def compare_field(field: str, expected_val, actual_val) -> tuple[bool, str]:
    """Return (ok, diff_description)."""
    if isinstance(expected_val, list):
        exp_set = set(expected_val)
        act_set = set(actual_val) if actual_val else set()
        ok = exp_set == act_set
        diff = f"expected {sorted(exp_set)} got {sorted(act_set)}" if not ok else ""
        return ok, diff
    else:
        ok = expected_val == actual_val
        diff = f"expected {expected_val!r} got {actual_val!r}" if not ok else ""
        return ok, diff


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run() -> None:
    cases_path = EVALS_DIR / "cases.json"
    with open(cases_path) as f:
        cases = json.load(f)

    total = len(cases)
    passed = 0
    field_hits: dict[str, int] = {}
    field_totals: dict[str, int] = {}

    emit(f"Running {total} eval cases...\n")
    emit(f"{'ID':<12} {'STATUS':<8}  DETAILS")
    emit("-" * 72)

    for case in cases:
        case_id: str = case["id"]
        query: str = case["query"]
        expected: dict = case["expected"]

        try:
            facets, _ = extract_facets(query)
        except Exception as exc:
            emit(f"{case_id:<12} {'ERROR':<8}  exception: {exc}")
            # Count all expected fields as failures
            for field in expected:
                field_totals[field] = field_totals.get(field, 0) + 1
                field_hits[field] = field_hits.get(field, 0)  # no hit
            continue

        facets_dict = facets.model_dump()
        case_ok = True
        diffs: list[str] = []

        for field, exp_val in expected.items():
            act_val = facets_dict.get(field)
            field_totals[field] = field_totals.get(field, 0) + 1
            ok, diff = compare_field(field, exp_val, act_val)
            if ok:
                field_hits[field] = field_hits.get(field, 0) + 1
            else:
                case_ok = False
                diffs.append(f"{field}: {diff}")
                field_hits.setdefault(field, 0)

        status = "PASS" if case_ok else "FAIL"
        if case_ok:
            passed += 1
            emit(f"{case_id:<12} {status:<8}")
        else:
            detail = " | ".join(diffs)
            emit(f"{case_id:<12} {status:<8}  {detail}")

    emit("")
    emit("=" * 72)
    emit(f"TOTAL: {passed}/{total} passed")
    emit(f"GLOBAL ACCURACY: {100 * passed / total:.1f}%")
    emit("")
    emit("PER-FIELD ACCURACY:")
    for field in sorted(field_totals):
        hits = field_hits.get(field, 0)
        tot = field_totals[field]
        emit(f"  {field:<28} {hits}/{tot}  ({100*hits/tot:.0f}%)")

    # Write to last_run.txt
    last_run_path = EVALS_DIR / "last_run.txt"
    with open(last_run_path, "w") as f:
        f.write("\n".join(_output_lines) + "\n")

    emit("")
    emit(f"Output written to {last_run_path}")


if __name__ == "__main__":
    run()
