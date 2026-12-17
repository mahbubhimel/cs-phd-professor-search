#!/usr/bin/env python3
"""
Report faculty whose official email is still missing, grouped by university.

Checks two places and cross-checks them:
  1. output/<region>/All_faculty_combined.json       (the combined file)
  2. output/<region>/<University>/faculty.json       (per-university files)

Usage (from the repository root):
    python pipeline/check_missing_emails.py --region usa
    python pipeline/check_missing_emails.py --root /path/to/results
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from prompts import DEFAULT_FIELD, field_folder, load_field

MISSING_VALUES = ("", "not found", "n/a", "none", "null", "unknown", "tbd")


def is_missing(email) -> bool:
    e = str(email or "").strip().lower()
    return e in MISSING_VALUES or "@" not in e


def check_combined(path: Path) -> dict[str, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    faculty = data["faculty"] if isinstance(data, dict) else data
    missing = defaultdict(list)
    for f in faculty:
        if is_missing(f.get("official_email")):
            missing[f.get("university", "<unknown>")].append(f.get("full_name", "<unnamed>"))
    print(f"[combined] {path.name}: {len(faculty)} faculty, "
          f"{sum(len(v) for v in missing.values())} missing email")
    return missing


def check_per_university(root: Path) -> dict[str, list[str]]:
    missing = defaultdict(list)
    total = 0
    files = sorted(root.glob("*/faculty.json"))
    for fj in files:
        data = json.loads(fj.read_text(encoding="utf-8"))
        university = data.get("university", fj.parent.name)
        for f in data.get("faculty", []):
            total += 1
            if is_missing(f.get("official_email")):
                missing[university].append(f.get("full_name", "<unnamed>"))
    print(f"[per-uni ] {len(files)} faculty.json files: {total} faculty, "
          f"{sum(len(v) for v in missing.values())} missing email")
    return missing


def report(title: str, missing: dict[str, list[str]]) -> None:
    print(f"\n--- {title} ---")
    if not missing:
        print("No missing emails. All faculty have an email address.")
        return
    for university in sorted(missing):
        names = missing[university]
        print(f"{university} — {len(names)} missing")
        for name in names:
            print(f"  - {name}")


def main() -> int:
    output_root = Path(__file__).resolve().parent.parent / "output"
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", default="usa", help="Region folder under output/ (default: usa).")
    ap.add_argument("--field", default=DEFAULT_FIELD, help="The --field you used for the search (default: %(default)s).")
    ap.add_argument("--root", type=Path, default=None,
                    help="Directory holding All_faculty_combined.json and per-university folders.")
    args = ap.parse_args()
    try:
        args.root = args.root or output_root / field_folder(args.region, load_field(args.field))
    except ValueError as e:
        ap.error(str(e))
    if not (args.root / "All_faculty_combined.json").exists():
        ap.error(f"No results in {args.root}. Run faculty_deep_research.py first, or pass --root.")

    combined_missing = check_combined(args.root / "All_faculty_combined.json")
    per_uni_missing = check_per_university(args.root)

    report("Missing in All_faculty_combined.json", combined_missing)
    report("Missing in per-university faculty.json files", per_uni_missing)

    if combined_missing != per_uni_missing:
        print("\nWARNING: combined file and per-university files disagree — "
              "one of them is out of date.")
        only_combined = {u: sorted(set(combined_missing.get(u, [])) - set(per_uni_missing.get(u, [])))
                         for u in combined_missing}
        only_per_uni = {u: sorted(set(per_uni_missing.get(u, [])) - set(combined_missing.get(u, [])))
                        for u in per_uni_missing}
        for u, names in only_combined.items():
            for n in names:
                print(f"  missing only in combined:      {u} — {n}")
        for u, names in only_per_uni.items():
            for n in names:
                print(f"  missing only in per-university: {u} — {n}")
    else:
        print("\nCombined file and per-university files agree.")

    return 1 if (combined_missing or per_uni_missing) else 0


if __name__ == "__main__":
    raise SystemExit(main())
