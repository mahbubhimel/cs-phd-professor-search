#!/usr/bin/env python3
"""
Build a compact contact list (JSON + CSV) from the combined faculty data.

Each record has exactly three fields:
    1. university   - full university name
    2. last_name    - faculty last name only
    3. email        - official email address

Source : output/<region>/All_faculty_combined.json   (override with --source)
Outputs: output/<region>/contacts.json and contacts.csv   (override with --outdir)

Usage (from the repository root):
    python pipeline/build_contacts.py --region usa
    python pipeline/build_contacts.py --region usa --include-missing   # keep rows without an email
"""
import argparse
import csv
import json
import re
from pathlib import Path

from prompts import DEFAULT_FIELD, field_folder, load_field

SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def is_missing(email) -> bool:
    return str(email or "").strip().lower() in ("", "not found", "n/a", "none")


def last_name(full_name: str) -> str:
    """Best-effort extraction of the last name from a full name string.

    Handles parentheticals  -> "Hao-Shu (Haoshu) Fang"        -> "Fang"
             quoted nicknames-> 'Zhangyang "Atlas" Wang'       -> "Wang"
             middle initials -> "Michael I. Jordan"            -> "Jordan"
             name suffixes   -> "Leo C. Ureel II"              -> "Ureel"
    Hyphenated surnames (Boyd-Graber) are preserved.
    """
    s = str(full_name or "")
    s = re.sub(r"\(.*?\)", " ", s)      # drop "(...)" segments
    s = re.sub(r'"[^"]*"', " ", s)      # drop "..." nicknames
    s = s.replace(".", " ")             # split off initials like "I."
    tokens = [t.strip(",") for t in s.split() if t.strip(",")]
    while tokens and tokens[-1].lower() in SUFFIXES:
        tokens.pop()
    return tokens[-1] if tokens else str(full_name or "").strip()


def load_faculty(source: Path) -> list[dict]:
    data = json.loads(source.read_text(encoding="utf-8"))
    faculty = data["faculty"] if isinstance(data, dict) else data
    return [f for f in faculty if isinstance(f, dict)]


def build_records(faculty: list[dict], include_missing: bool) -> list[dict]:
    records = []
    for f in faculty:
        email = str(f.get("official_email", "")).strip()
        if is_missing(email) and not include_missing:
            continue
        records.append({
            "university": str(f.get("university", "")).strip(),
            "last_name": last_name(f.get("full_name", "")),
            "email": email,
        })
    return records


def main() -> int:
    output_root = Path(__file__).resolve().parent.parent / "output"
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", default="usa", help="Region folder under output/ (default: usa).")
    ap.add_argument("--field", default=DEFAULT_FIELD, help="The --field you used for the search (default: %(default)s).")
    ap.add_argument("--source", type=Path, default=None, help="Combined faculty JSON to read from.")
    ap.add_argument("--outdir", type=Path, default=None, help="Where to write contacts.json / contacts.csv.")
    ap.add_argument("--include-missing", action="store_true",
                    help="Also include faculty whose email is 'Not found' (default: skip them).")
    args = ap.parse_args()
    try:
        results = output_root / field_folder(args.region, load_field(args.field))
    except ValueError as e:
        ap.error(str(e))
    args.source = args.source or results / "All_faculty_combined.json"
    args.outdir = args.outdir or results
    if not args.source.exists():
        ap.error(f"{args.source} not found. Run faculty_deep_research.py first, or pass --source.")

    faculty = load_faculty(args.source)
    records = build_records(faculty, args.include_missing)

    args.outdir.mkdir(parents=True, exist_ok=True)
    json_path = args.outdir / "contacts.json"
    csv_path = args.outdir / "contacts.csv"

    json_path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["university", "last_name", "email"])
        writer.writeheader()
        writer.writerows(records)

    skipped = len(faculty) - len(records)
    print(f"Read {len(faculty)} faculty from {args.source.name}")
    print(f"Wrote {len(records)} contacts ({skipped} skipped for missing email)")
    print(f"  JSON -> {json_path}")
    print(f"  CSV  -> {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
