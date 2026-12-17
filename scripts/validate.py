#!/usr/bin/env python3
"""
Check the hub before it is published. Exits with 1 if anything is wrong.

  * every faculty.json has the expected fields and allowed values
  * emails are well formed and are not personal webmail addresses
  * every file in pipeline/fields/ can be used as a research field
  * no file that Git would publish contains something shaped like an API key

Usage (from the repository root):
    python scripts/validate.py
"""
from __future__ import annotations

import json
import subprocess

from hublib import COUNTRIES, EMAIL_RE, PROFESSORS, ROOT, SECRET_RE, WEBMAIL_RE, prompts

ALLOWED = {
    "email_status": {"listed", "double-check", "withheld", "missing"},
    "phd_openings": {"signal", "not-taking", "unknown"},
    "activity": {"active", "related field", "earlier work", None},
    "venue_tier": {"A", "B", "C", "A/B", "B/C", "A/C", None},
}
TEXT = ("department", "research_focus", "email_source_url", "website", "google_scholar", "dblp_or_semantic_scholar",
        "phd_openings_note", "lab_or_projects", "funding", "notes")
URLS = ("email_source_url", "website", "google_scholar", "dblp_or_semantic_scholar")


def check_professor(p: dict) -> list[str]:
    errors = []
    if not isinstance(p.get("name"), str) or not p["name"].strip():
        errors.append("name is empty")
    for key in (*TEXT, "email", "sample_publications", "sources", *ALLOWED):
        if key not in p:
            errors.append(f"missing field: {key}")
    if errors:
        return errors
    errors += [f"{key} has an unexpected value: {p[key]!r}" for key, allowed in ALLOWED.items() if p[key] not in allowed]
    errors += [f"{key} must be text or null" for key in TEXT if not isinstance(p[key], (str, type(None)))]
    errors += [f"{key} must be a list of text" for key in ("sample_publications", "sources")
               if not isinstance(p[key], list) or not all(isinstance(x, str) for x in p[key])]
    errors += [f"{key} is not a web address" for key in URLS if isinstance(p[key], str) and not p[key].startswith(("http://", "https://"))]
    email = p["email"]
    if email is None:
        if p["email_status"] not in ("withheld", "missing"):
            errors.append("email is null, so email_status must be withheld or missing")
    elif not EMAIL_RE.fullmatch(str(email)):
        errors.append("email is not a valid address")
    elif WEBMAIL_RE.search(email):
        errors.append("email is a personal webmail address")
    return errors


def main() -> int:
    errors, people = [], 0
    for path in sorted(PROFESSORS.glob("*/*/faculty.json")):
        where = path.relative_to(ROOT)
        if path.parts[-3] not in COUNTRIES:
            errors.append(f"{where}: add this country to COUNTRIES in scripts/hublib.py")
        try:
            uni = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{where}: not valid JSON ({e})")
            continue
        missing = [k for k in ("university", "short_name", "country", "domain", "collected", "professors") if k not in uni]
        if missing:
            errors.append(f"{where}: missing {', '.join(missing)}")
            continue
        for p in uni["professors"]:
            people += 1
            errors += [f"{where}: {p.get('name')}: {e}" for e in check_professor(p)]

    for name in prompts.available_fields():
        try:
            prompts.load_field(name)
        except ValueError as e:
            errors.append(str(e))

    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    files = [f for f in listed.split("\0") if f and (ROOT / f).is_file()]
    for name in files:
        if SECRET_RE.search((ROOT / name).read_text(encoding="utf-8", errors="ignore")):
            errors.append(f"{name}: contains something that looks like an API key")

    for e in errors:
        print(f"ERROR {e}")
    print(f"Checked {people:,} professors and {len(files):,} files: {len(errors)} problem(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
