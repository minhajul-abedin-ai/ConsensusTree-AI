"""Convert production benchmark output to paired structural preflight records.

No model execution, provider calls, accuracy scoring or content-hash verification.
"""
import argparse
import json
import os
import re
import tempfile
from pathlib import Path

HEX = re.compile(r"[0-9a-f]{64}\Z")


def convert(result):
    if not isinstance(result, dict) or result.get("benchmark_type") != "production_Council_vs_single_model":
        raise ValueError("Expected production_Council_vs_single_model result")
    cases = result.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Expected nonempty cases list")
    records = []
    seen = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise ValueError(f"case {index}: expected object")
        case_id, digest = case.get("id"), case.get("source_sha256")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in seen:
            raise ValueError(f"case {index}: missing or duplicate id")
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError(f"case {index}: invalid source_sha256")
        if any(
            arm not in case
            or not isinstance(case[arm], (str, list, dict))
            or (isinstance(case[arm], str) and not case[arm].strip())
            or (isinstance(case[arm], (list, dict)) and not case[arm])
            for arm in ("baseline", "council")
        ):
            raise ValueError(f"case {index}: missing baseline or council output")
        if case.get("completion") != "complete":
            raise ValueError(f"case {index}: council execution not complete")
        seen.add(case_id)
        for arm in ("baseline", "council"):
            records.append({"case_id": case_id, "arm": arm, "case_sha256": digest})
    return {"records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Production benchmark JSON output")
    parser.add_argument("output", type=Path, help="Preflight manifest path")
    args = parser.parse_args()
    try:
        converted = convert(json.loads(args.input.read_text(encoding="utf-8")))
        # Write beside the destination so os.replace is atomic on the same filesystem.
        # A failed conversion or interrupted write must not truncate an old manifest.
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=args.output.parent,
                prefix=f".{args.output.name}.", suffix=".tmp", delete=False,
            ) as handle:
                temporary = Path(handle.name)
                handle.write(json.dumps(converted, indent=2) + "\\n")
            os.replace(temporary, args.output)
            temporary = None
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        parser.exit(1, f"conversion failed: {exc}\n")
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
