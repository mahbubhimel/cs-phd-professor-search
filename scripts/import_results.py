#!/usr/bin/env python3
"""
Publish pipeline results into the hub.

Reads the pipeline's raw output (output/<region>/<University>/faculty.json), cleans it,
and writes professors/<region>/<university>/faculty.json. Then run build_hub.py.

Cleaning:
  * removes citation markers and markdown left over from the research agent
  * keeps one institutional email per person; personal webmail addresses are never published
  * marks emails that came from the second search pass, or that sit on another domain, as
    "double-check"
  * turns "Not found" into null and drops anything that is not a real URL

Usage (from the repository root):
    python scripts/import_results.py --region usa
    python scripts/import_results.py --region usa --input /path/to/results
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from hublib import COUNTRIES, EMAIL_RE, PROFESSORS, REGIONS, ROOT, WEBMAIL_RE, slugify

CITE_RE = re.compile(r"\s*\[(?:cite:\s*)?\d+(?:\s*,\s*\d+)*\]|\s*\[cite:[^\]]*\]", re.I)
RECOVERY_NOTE_RE = re.compile(r"\s*\|?\s*email recovered via deep research; verify(?: \(off-domain\))?(?:\s*—\s*\S+)?", re.I)
TITLE_RE = re.compile(r"^(?:(?:emeritus|associate|assistant|adjunct)\s+)?(?:professor|prof\.?|dr\.?)\s+", re.I)
URL_RE = re.compile(r"https?://[^\s<>\"'|]+")
BARE_URL_RE = re.compile(r"^(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s<>\"'|]*)?(?=$|[\s;,(])", re.I)   # jda.mit.edu
NOT_TAKING_RE = re.compile(
    r"no longer (?:taking|accepting)|not (?:currently |actively )?(?:taking|accepting|recruiting|looking)|no open(?:ings for)? phd"
    r"|not recruiting|no openings for phd|^no\s*[—-]|positions marked as filled", re.I)
OPENING_RE = re.compile(r"^(?:yes|likely|looking for|explicitly recruiting)", re.I)


def clean(value) -> str | None:
    text = CITE_RE.sub("", str(value or "")).replace("**", "")
    text = re.sub(r"\s+", " ", text).strip(" |")
    return None if text.lower() in ("", "not found", "n/a", "none", "null") else text


def first_url(value) -> str | None:
    text = clean(value) or ""
    if BARE_URL_RE.match(text):
        text = "https://" + text
    match = URL_RE.search(text)
    url = match.group(0).rstrip(").,;]") if match else None
    return None if url and "vertexaisearch.cloud.google.com" in url else url


def registrable(host: str) -> str:
    """cs.example.edu -> example.edu; cs.example.ac.nz -> example.ac.nz"""
    parts = host.lower().split(".")
    return ".".join(parts[-3 if re.search(r"\.(ac|edu|com|org)\.[a-z]{2}$", host.lower()) else -2:])


def accepted_domains(raw: dict, affiliates: list[str]) -> list[str]:
    """The listed domain, known affiliates, and any domain a third of the staff use
    (Indiana University, for example, publishes addresses on iu.edu)."""
    hosts = Counter(registrable(e.split("@")[1]) for f in raw["faculty"] for e in EMAIL_RE.findall(str(f.get("official_email") or ""))[:1])
    common = [host for host, n in hosts.items() if n >= 3 and n >= len(raw["faculty"]) / 3]
    return list(dict.fromkeys([registrable(raw["domain"]), *affiliates, *common]))


def pick_email(raw, domains: list[str], second_pass: bool) -> tuple[str | None, str]:
    """Returns (email, status); status is listed | double-check | withheld | missing."""
    found = [e.rstrip(".") for e in EMAIL_RE.findall(str(raw or ""))]
    if not found:
        return None, "missing"
    institutional = [e for e in found if not WEBMAIL_RE.search(e)]
    if not institutional:
        return None, "withheld"

    def on_domain(email: str) -> bool:
        host = email.split("@")[1].lower()
        return any(host == d or host.endswith("." + d) for d in domains)

    institutional.sort(key=lambda e: not on_domain(e))
    email = institutional[0]
    return email, "double-check" if second_pass or not on_domain(email) else "listed"


def tier(value) -> str | None:
    match = re.search(r"tier\s*([ABC](?:\s*/\s*[ABC])?)\b", str(value or ""), re.I)
    return "/".join(sorted(match.group(1).replace(" ", "").upper().split("/"))) if match else None


def activity(value) -> str | None:
    text = (clean(value) or "").lower()
    return next((label for key, label in (("legacy", "earlier work"), ("borderline", "related field"), ("active", "active")) if key in text), None)


def openings(value, notes: str | None) -> tuple[str, str | None]:
    """Returns (status, note); status is signal | not-taking | unknown."""
    note = clean(value)
    if NOT_TAKING_RE.search(note or "") or re.search(r"no longer taking|not (?:currently )?(?:taking|accepting|recruiting)", notes or "", re.I):
        return "not-taking", note
    if note and OPENING_RE.search(note):
        return "signal", note
    if note and re.match(r"no active openings found\.?$|not verified", note, re.I):
        note = None
    return "unknown", note


def convert(raw: dict, domains: list[str]) -> dict:
    notes = clean(RECOVERY_NOTE_RE.sub("", str(raw.get("notes_flags") or "")))
    email, status = pick_email(raw.get("official_email"), domains, raw.get("email_source") == "deep_research_recovery")
    if re.search(r"email inferred", notes or "", re.I) and email:
        status = "double-check"
    phd, phd_note = openings(raw.get("phd_recruiting"), notes)
    sources = [first_url(s) for s in raw.get("verification_sources") or []]
    professor = {
        "name": TITLE_RE.sub("", clean(raw.get("full_name")) or "").strip(),
        "department": clean(raw.get("department")),
        "research_focus": clean(raw.get("research_focus")),
        "email": email,
        "email_status": status,
        "email_source_url": first_url(raw.get("email_source_url")),
        "website": first_url(raw.get("personal_or_lab_url")),
        "google_scholar": first_url(raw.get("google_scholar_url")),
        "dblp_or_semantic_scholar": first_url(raw.get("dblp_or_semantic_scholar_url")),
        "phd_openings": phd,
        "phd_openings_note": phd_note,
        "lab_or_projects": clean(raw.get("active_projects_lab")),
        "funding": clean(raw.get("funding")),
        "sample_publications": [p for p in map(clean, raw.get("sample_publications") or []) if p],
        "venue_tier": tier(raw.get("publication_strength")),
        "activity": activity(raw.get("activity_level")),
        "notes": notes,
        "sources": list(dict.fromkeys(s for s in sources if s)),
    }
    # Personal webmail addresses can also hide inside free text.
    for key, value in professor.items():
        if isinstance(value, str) and key != "email":
            professor[key] = EMAIL_RE.sub(lambda m: "[personal email removed]" if WEBMAIL_RE.search(m.group(0)) else m.group(0), value)
    return professor


def short_names(region: str) -> dict[str, str]:
    names = {}
    for line in (REGIONS / region / "universities.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and len(cells) >= 4 and "." in cells[2]:
            names[cells[0]] = cells[3]
    return names


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", required=True, choices=sorted(COUNTRIES))
    ap.add_argument("--input", type=Path, default=None, help="Pipeline output folder (default: output/<region>/).")
    args = ap.parse_args()
    source = args.input or ROOT / "output" / args.region

    affiliates = json.loads((REGIONS / args.region / "region.json").read_text(encoding="utf-8")).get("affiliate_domains", {})
    shorts = short_names(args.region)
    rank_file = REGIONS / args.region / "cs_rank.csv"
    ranks = {}
    if rank_file.exists():
        with rank_file.open(encoding="utf-8", newline="") as fh:
            ranks = {r["university"]: int(r["us_news_cs_rank"]) for r in csv.DictReader(fh)}

    files = sorted(source.glob("*/faculty.json"))
    if not files:
        ap.error(f"No */faculty.json files in {source}")
    people = 0
    for path in files:
        raw = json.loads(path.read_text(encoding="utf-8"))
        name, domain = raw["university"], raw["domain"]
        domains = accepted_domains(raw, affiliates.get(domain.lower(), []))
        display = re.sub(r"\s*--\s*", ", ", name)
        uni = {
            "university": display,
            "short_name": shorts.get(name),
            "country": COUNTRIES[args.region][0],
            "domain": domain,
            "us_news_cs_rank": ranks.get(name),
            "collected": raw.get("generated_date"),
            "professor_count": len(raw["faculty"]),
            "professors": [convert(f, domains) for f in raw["faculty"]],
        }
        if uni["us_news_cs_rank"] is None:
            del uni["us_news_cs_rank"]
        folder = PROFESSORS / args.region / slugify(display)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "faculty.json").write_text(json.dumps(uni, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        people += len(uni["professors"])
    print(f"{args.region}: {len(files)} universities, {people} professors. Now run: python scripts/build_hub.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
