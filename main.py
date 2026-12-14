"""Compare supplied test evidence with the current review context."""
import argparse
import json
import sys

FIELDS = ("base", "hunk", "fixture")
RESULTS = ("current_pass", "current_fail", "stale", "missing")


def token(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("IDs must be nonempty trimmed strings")
    return value


def reject_duplicates(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"duplicate JSON key: {key}")
        data[key] = value
    return data


def context(row):
    if not isinstance(row, dict) or set(row) != set(FIELDS):
        raise ValueError("context must have exactly base, hunk, fixture")
    return {k: token(row[k]) for k in FIELDS}


def receipt(data):
    if not isinstance(data, dict) or set(data) != {"checks", "evidence"}:
        raise ValueError("expected checks and evidence")
    checks, evidence = data["checks"], data["evidence"]
    if not isinstance(checks, dict) or not checks or not isinstance(evidence, dict):
        raise ValueError("provide nonempty checks and an evidence object")
    if set(evidence) - set(checks):
        raise ValueError("evidence names an unknown check")
    rows = []
    counts = dict.fromkeys(RESULTS, 0)
    for key in sorted(checks):
        token(key)
        target = context(checks[key])
        changed = []
        if key not in evidence:
            status = "missing"
        else:
            proof = evidence[key]
            if not isinstance(proof, dict) or set(proof) != {"context", "result"}:
                raise ValueError("evidence must have context and result")
            if proof["result"] not in ("pass", "fail"):
                raise ValueError("result must be pass or fail")
            recorded = context(proof["context"])
            changed = [field for field in FIELDS if recorded[field] != target[field]]
            status = "stale" if changed else "current_" + proof["result"]
        counts[status] += 1
        rows.append({"check": key, "status": status, "changed": changed})
    return {"decision": "READY" if counts["current_pass"] == len(rows) else "HOLD",
            "counts": counts, "checks": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture")
    args = p.parse_args()
    try:
        with open(args.fixture, encoding="utf-8") as inp:
            result = receipt(json.load(inp, object_pairs_hook=reject_duplicates))
    except (OSError, ValueError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(result["decision"] == "HOLD")


if __name__ == "__main__":
    sys.exit(main())
