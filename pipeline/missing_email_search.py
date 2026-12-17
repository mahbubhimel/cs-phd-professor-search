#!/usr/bin/env python3
"""
Second pass: find only the emails that are still missing
========================================================

Scans output/<region>/<university>/faculty.json for people whose `official_email` is
"Not found", asks the Deep Research agent for just those addresses, and writes what it
finds back into the same faculty.json.

Found addresses are tagged email_source="deep_research_recovery" together with the page
they came from. Check them before you write to anyone.

Usage (from the repository root)
--------------------------------
  python pipeline/missing_email_search.py --region usa --dry-run       # plan only, free
  python pipeline/missing_email_search.py --region usa --limit 1       # one test call
  python pipeline/missing_email_search.py --region usa                 # one call per university
  python pipeline/missing_email_search.py --region usa --per-faculty   # one call per person

Universities already searched are skipped unless you pass --overwrite. Prompts, raw
reports and results are kept in output/<region>-missing-emails/.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import faculty_deep_research as fdr

# Region settings (affiliated email domains, extra prompt rules). main() replaces this
# with the chosen region.
REGION: dict = fdr.load_region(fdr.DEFAULT_REGION)


def affiliate_domains(domain: str) -> set[str]:
    """Other domains that are legitimate for this university's staff."""
    return set(REGION.get("affiliate_domains", {}).get((domain or "").lower(), []))


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

# response_schema for the JSON-repair fallback (when the agent's text won't parse).
EMAIL_RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "university": {"type": "string"},
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "full_name": {"type": "string"},
                    "official_email": {"type": "string"},
                    "source_url": {"type": "string"},
                    "basis": {"type": "string"},
                },
                "required": ["full_name", "official_email"],
            },
        },
    },
    "required": ["results"],
}


# ── small helpers ──────────────────────────────────────────────────────────────

def is_missing(e) -> bool:
    return str(e or "").strip().lower() in ("", "not found", "n/a", "none")


def valid_email(s: str | None):
    m = EMAIL_RE.search(s or "")
    return m.group(0).strip().rstrip(".") if m else None


def norm_name(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def domain_ok(email_domain: str, uni_domain: str) -> bool:
    email_domain = (email_domain or "").lower().strip()
    uni_domain = (uni_domain or "").lower().strip()
    if not uni_domain:
        return False
    allowed = {uni_domain} | affiliate_domains(uni_domain)
    return any(email_domain == d or email_domain.endswith("." + d) for d in allowed)


def append_note(existing: str, note: str) -> str:
    existing = (existing or "").strip()
    return f"{existing} | {note}" if existing else note


def infer_domain(data: dict) -> str:
    """Most common registrable domain among the university's KNOWN emails."""
    regs = []
    for f in data.get("faculty", []):
        e = str(f.get("official_email", "")) if isinstance(f, dict) else ""
        if "@" in e and not is_missing(e):
            host = e.split("@")[-1].lower().strip().rstrip(".")
            if "." in host:
                regs.append(".".join(host.split(".")[-2:]))
    return Counter(regs).most_common(1)[0][0] if regs else ""


# ── discovery ───────────────────────────────────────────────────────────────────

def find_missing(out_dir: Path) -> list[dict]:
    """Scan every <folder>/faculty.json; return one record per university that still
    has ≥1 missing email."""
    records: list[dict] = []
    if not out_dir.is_dir():
        return records
    for d in sorted(out_dir.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir():
            continue
        jp = d / "faculty.json"
        if not jp.exists():
            continue
        data = fdr._try_load_json(jp.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        fac = data.get("faculty", [])
        missing = [
            (i, str(f.get("full_name", "?")))
            for i, f in enumerate(fac)
            if isinstance(f, dict) and is_missing(f.get("official_email", ""))
        ]
        if not missing:
            continue
        domain = (data.get("domain") or "").strip() or infer_domain(data)
        records.append({
            "slug": d.name,
            "path": jp,
            "data": data,
            "university": data.get("university") or d.name,
            "domain": domain,
            "missing": missing,   # list of (faculty_index, name)
        })
    return records


# ── prompt ──────────────────────────────────────────────────────────────────────

def build_email_prompt(university: str, domain: str, names: list[str]) -> str:
    affiliates = affiliate_domains(domain)
    aff = ""
    if affiliates:
        aff = (f" Faculty here may legitimately use an affiliated domain "
               f"({', '.join(sorted(affiliates))}) in addition to {domain}.")
    name_lines = "\n".join(f"  - {n}" for n in names)
    dom = domain or "the university's official domain"

    def fill(text: str) -> str:
        return text.replace("{dom}", dom).replace("{university}", university)

    pattern_note = fill(REGION.get("email_pattern_note", ""))
    pattern_note = f" {pattern_note}" if pattern_note else ""
    extra_rules = "".join(f"\n- {fill(r)}" for r in REGION.get("email_extra_rules", []))
    return f"""You are a meticulous academic-contact researcher with strong web-search and \
web-page-reading ability. Today is {time.strftime('%Y-%m-%d')}.

YOUR ONLY TASK: find the current, OFFICIAL university email address for EACH faculty \
member listed below at {university} (primary email domain: {dom}).{aff}
Do not research anything else — only these people's email addresses.

For EVERY person, follow these steps IN ORDER:
1. Use web search to locate the person's OFFICIAL faculty/staff profile page on \
{dom} (or an official departmental subdomain such as cs.{dom}).
2. OPEN and READ that page with the URL-reading tool. Read the email directly off \
the page — do NOT rely on the search-result snippet.
3. If the address is obfuscated (e.g., "jdoe [at] {dom}", "jdoe (at) cs.{dom}", \
spelled out, shown as an image, or assembled by JavaScript), carefully de-obfuscate \
it into a normal address and say so in the basis.
4. If the official profile page has no email, then — and only then — check, in this \
order: the department's faculty directory, the person's research-group/lab page, \
their personal homepage, and the contact/corresponding-author footnote of a recent \
paper they authored.
5. PREFER the official {dom} address. Accept a departmental-subdomain or affiliated \
address only if that is the one actually shown on an authoritative page.

ABSOLUTE RULES (do not break these):
- NEVER guess, infer, or CONSTRUCT an email from a name pattern (e.g., \
first.last@{dom}).{pattern_note} Report ONLY an address you ACTUALLY SAW on an \
authoritative page.{extra_rules}
- Always record the exact SOURCE URL of the page where you saw the address.
- If, after all the steps above, you cannot find a real address for someone, return \
"Not found" for that person — do NOT invent one.
- Return EXACTLY one result object per name below, using the name EXACTLY as given.

FACULTY TO FIND ({len(names)}):
{name_lines}

OUTPUT — return ONLY a single valid JSON object, with NO text, explanation, or \
markdown code fences before or after it:
{{
  "university": "{university}",
  "results": [
    {{"full_name": "<exact name as given above>", "official_email": "<the email, or 'Not found'>", "source_url": "<the exact URL where you saw it, or 'Not found'>", "basis": "<short note, e.g. 'CS dept profile' or 'de-obfuscated from lab page'>"}}
  ]
}}

JSON rules: double-quoted keys and string values; no trailing commas; no comments; \
escape any embedded double-quote as \\"; one object per faculty name listed above."""


# ── result parsing + write-back ──────────────────────────────────────────────────

def _results_from(data) -> list[dict] | None:
    if isinstance(data, dict):
        r = data.get("results")
        if isinstance(r, list):
            return [x for x in r if isinstance(x, dict)]
        # tolerate the first list-of-objects under any key
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return [x for x in v if isinstance(x, dict)]
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    return None


def parse_results(report_text: str, rotator: fdr.ApiKeyRotator, repair_model: str) -> list[dict]:
    results = _results_from(fdr.extract_json(report_text))
    if results is None:
        fdr.logger.warning("  Agent output did not parse as JSON; running repair pass...")
        instr = (
            "Extract the email-lookup results from the report below into a single JSON "
            "object matching the schema. Copy names, emails, and URLs VERBATIM; use "
            "'Not found' where the report could not find one. Output only the JSON.\n\n"
            "=== REPORT ===\n"
        )
        raw = fdr.generate_json(instr + report_text, rotator, repair_model, EMAIL_RESULT_SCHEMA)
        results = _results_from(fdr._try_load_json(raw))
    return results or []


def apply_results(rec: dict, missing_subset: list[tuple[int, str]], results: list[dict]) -> tuple[int, int]:
    """Write found emails for `missing_subset` into rec['data'] in place.
    Returns (filled, off_domain)."""
    by_name = {norm_name(r.get("full_name", "")): r for r in results}
    fac_list = rec["data"].get("faculty", [])
    filled = off_domain = 0
    for idx, name in missing_subset:
        r = by_name.get(norm_name(name))
        if not r:
            continue
        email = valid_email(r.get("official_email", ""))
        if not email or is_missing(r.get("official_email", "")):
            continue
        if not (0 <= idx < len(fac_list)) or not isinstance(fac_list[idx], dict):
            continue
        src = str(r.get("source_url", "") or "").strip()
        dom_ok = domain_ok(email.split("@")[-1], rec["domain"])
        fac = fac_list[idx]
        fac["official_email"] = email
        fac["email_source"] = "deep_research_recovery"
        fac["email_source_url"] = src or "Not found"
        note = "email recovered via deep research; verify"
        if not dom_ok:
            note += " (off-domain)"
            off_domain += 1
        if src:
            note += f" — {src}"
        fac["notes_flags"] = append_note(fac.get("notes_flags", ""), note)
        filled += 1
    return filled, off_domain


def write_missing_summary(out_dir: Path, search_dir: Path) -> Path:
    """
    Write summary.txt in the search folder: totals + a per-university breakdown of
    emails RECOVERED via this tool (name + address) and those STILL missing (names).
    Reads faculty.json straight from disk, so it works standalone (no API).
    """
    out_path = search_dir / "summary.txt"
    recovered: dict[str, list[tuple[str, str, bool]]] = {}   # uni -> [(name, email, off_domain)]
    still: dict[str, list[str]] = {}                          # uni -> [name]
    total_fac = total_rec = total_still = 0

    for d in sorted(out_dir.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir():
            continue
        jp = d / "faculty.json"
        if not jp.exists():
            continue
        data = fdr._try_load_json(jp.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        uni = data.get("university") or d.name
        dom = (data.get("domain") or "").strip() or infer_domain(data)
        for f in data.get("faculty", []):
            if not isinstance(f, dict):
                continue
            total_fac += 1
            email = str(f.get("official_email", ""))
            if is_missing(email):
                still.setdefault(uni, []).append(str(f.get("full_name", "?")))
                total_still += 1
            elif f.get("email_source") == "deep_research_recovery":
                off = bool("@" in email and not domain_ok(email.split("@")[-1], dom))
                recovered.setdefault(uni, []).append((str(f.get("full_name", "?")), email, off))
                total_rec += 1

    lines = [
        "=" * 70, "MISSING-EMAIL SEARCH SUMMARY",
        f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}", "=" * 70, "",
        f"Total faculty:                 {total_fac}",
        f"Recovered via deep research:   {total_rec}",
        f"Still missing:                 {total_still}",
        "",
        "-" * 70, "RECOVERED (email_source = deep_research_recovery)", "-" * 70,
    ]
    if recovered:
        for uni in sorted(recovered):
            lines.append("")
            lines.append(f"{uni} — {len(recovered[uni])} recovered")
            for name, email, off in recovered[uni]:
                lines.append(f"  - {name}: {email}" + ("   [off-domain — verify]" if off else ""))
    else:
        lines += ["", "(none yet — run the search to recover emails)"]

    lines += ["", "-" * 70, "STILL MISSING (official_email = 'Not found')", "-" * 70]
    if still:
        for uni in sorted(still):
            lines.append("")
            lines.append(f"{uni} — {len(still[uni])} still missing")
            lines += [f"  - {n}" for n in still[uni]]
    else:
        lines += ["", "(none — every faculty member has an email!)"]
    lines += ["", "=" * 70]

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    fdr.logger.info(f"Wrote {out_path}  (recovered {total_rec}, still missing {total_still})")
    return out_path


# ── main ─────────────────────────────────────────────────────────────────────────

def build_tasks(records: list[dict], per_faculty: bool, search_dir: Path) -> list[dict]:
    """Expand universities into Deep Research tasks (one task = one Deep Research call).
    - per-university (default): one task per university (all its missing names batched).
    - per-faculty: one task per missing faculty member (max focus, ~2.7x more calls).
    """
    tasks: list[dict] = []
    for rec in records:
        if per_faculty:
            for idx, name in rec["missing"]:
                d = search_dir / rec["slug"] / "by_faculty"
                fac_slug = fdr.slugify(name) or f"faculty_{idx}"
                tasks.append({
                    "rec": rec, "subset": [(idx, name)], "names": [name],
                    "label": f"{rec['university']} — {name}",
                    "results_path": d / f"{fac_slug}.json",
                    "report_path": d / f"{fac_slug}.report.md",
                    "prompt_path": d / f"{fac_slug}.prompt.txt",
                })
        else:
            d = search_dir / rec["slug"]
            tasks.append({
                "rec": rec, "subset": rec["missing"], "names": [n for _, n in rec["missing"]],
                "label": f"{rec['university']} ({len(rec['missing'])} missing)",
                "results_path": d / "emails.json",
                "report_path": d / "report.md",
                "prompt_path": d / "prompt.txt",
            })
    return tasks


def parse_args(argv):
    ap = argparse.ArgumentParser(
        description="Find only the still-missing faculty emails using Deep Research.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("--region", default=fdr.DEFAULT_REGION, choices=fdr.available_regions(),
                    help="Which folder under regions/ to use.")
    ap.add_argument("--field", default=fdr.DEFAULT_FIELD,
                    help="The --field you used for the search, so the right results are read.")
    ap.add_argument("--output-dir", default=None, help="Folder with the per-university faculty.json files (default: output/<region>/).")
    ap.add_argument("--search-dir", default=None, help="Folder for the search audit trail (default: output/<region>-missing-emails/).")
    ap.add_argument("--api-keys-file", default=None, help=f"API keys file (default: {fdr.API_KEYS_FILE} or env vars).")
    ap.add_argument("--model", default=fdr.DEEP_RESEARCH_MODEL, help="Deep research model id.")
    ap.add_argument("--json-repair-model", default=fdr.JSON_REPAIR_MODEL, help="Model for the JSON-repair fallback.")
    ap.add_argument("--per-faculty", action="store_true",
                    help="One Deep Research call PER faculty member (max focus, ~2.7x calls) instead of per university.")
    ap.add_argument("--only", action="append", default=[],
                    help="Only universities matching this term (name / domain / folder). Repeatable.")
    ap.add_argument("--limit", type=int, default=0, help="Run at most N Deep Research calls (0 = no limit). Good for a test run.")
    ap.add_argument("--poll-interval", type=int, default=fdr.POLL_INTERVAL, help="Seconds between status polls.")
    ap.add_argument("--poll-timeout", type=int, default=fdr.POLL_TIMEOUT, help="Max seconds to wait per call.")
    ap.add_argument("--overwrite", action="store_true", help="Re-search even if a task's result file already exists.")
    ap.add_argument("--summary-only", action="store_true",
                    help="Just (re)write summary.txt in the search folder from current data, then exit. No API.")
    ap.add_argument("--dry-run", action="store_true", help="Show the plan (who/how many); make NO API calls.")
    ap.add_argument("--verbose", action="store_true", help="Debug-level logging.")
    args = ap.parse_args(argv)
    try:
        args.field_cfg = fdr.load_field(args.field)
    except ValueError as e:
        ap.error(str(e))
    return args


def _match_only(rec: dict, only: list[str]) -> bool:
    if not only:
        return True
    hay = f"{rec['university']} {rec['domain']} {rec['slug']}".lower()
    return any(t.lower() in hay for t in only)


def main(argv=None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    fdr.setup_logging(args.verbose)

    global REGION
    REGION = fdr.load_region(args.region, args.field_cfg)
    out_dir = Path(args.output_dir or REGION["output_dir"])
    search_dir = Path(args.search_dir or f"{REGION['output_dir']}-missing-emails")
    if not out_dir.is_dir():
        fdr.logger.error(f"No results in {out_dir}. Run faculty_deep_research.py first.")
        return 2
    search_dir.mkdir(parents=True, exist_ok=True)

    if args.summary_only:
        write_missing_summary(out_dir, search_dir)
        return 0

    records = [r for r in find_missing(out_dir) if _match_only(r, args.only)]
    tasks = build_tasks(records, args.per_faculty, search_dir)
    if args.limit and args.limit > 0:
        tasks = tasks[:args.limit]

    mode = "per-faculty" if args.per_faculty else "per-university"
    total_missing = sum(len(r["missing"]) for r in records)
    fdr.logger.info("=" * 70)
    fdr.logger.info(f"Missing emails: {total_missing} faculty across {len(records)} universit(y/ies)")
    fdr.logger.info(f"Mode: {mode}  |  Deep Research calls to run: {len(tasks)}  |  model: {args.model}")
    fdr.logger.info("=" * 70)

    if not tasks:
        fdr.logger.info("Nothing to do — no missing emails found.")
        return 0

    if args.dry_run:
        for t in tasks:
            fdr.logger.info(f"  call: {t['label']}")
        fdr.logger.info(f"Dry run — {len(tasks)} call(s) planned, no API was used.")
        return 0

    try:
        rotator = fdr.ApiKeyRotator(keys_file=args.api_keys_file)
    except ValueError as e:
        fdr.logger.error(str(e))
        return 2

    searched = recovered = off_domain_total = skipped = 0
    bar = fdr.tqdm(total=len(tasks), desc="Missing-email search", unit="call")
    try:
        for i, t in enumerate(tasks, 1):
            rec = t["rec"]
            bar.set_postfix_str(f"→ {t['label'][:34]}")
            fdr.logger.info("=" * 70)
            fdr.logger.info(f"[{i}/{len(tasks)}] {t['label']}  ({rec['domain'] or 'domain?'})")

            # Resume: skip a task whose result file already exists, unless --overwrite.
            if t["results_path"].exists() and not args.overwrite:
                fdr.logger.info(f"  [skip] already searched ({t['results_path']}); use --overwrite to redo.")
                skipped += 1
                bar.update(1)
                continue

            t["results_path"].parent.mkdir(parents=True, exist_ok=True)
            prompt = build_email_prompt(rec["university"], rec["domain"], t["names"])
            t["prompt_path"].write_text(prompt, encoding="utf-8")

            report = fdr.run_deep_research(prompt, rotator, args.model, args.poll_interval, args.poll_timeout)
            if not report:
                fdr.logger.error(f"  No Deep Research report for: {t['label']}")
                bar.update(1)
                continue
            t["report_path"].write_text(report, encoding="utf-8")

            results = parse_results(report, rotator, args.json_repair_model)
            t["results_path"].write_text(json.dumps(
                {"university": rec["university"], "domain": rec["domain"], "results": results},
                indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

            filled, off_dom = apply_results(rec, t["subset"], results)
            if filled:
                rec["path"].write_text(json.dumps(rec["data"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            searched += 1
            recovered += filled
            off_domain_total += off_dom
            fdr.logger.info(
                f"  [done] recovered {filled}/{len(t['subset'])} "
                f"({off_dom} off-domain flagged) -> {rec['path']}"
            )
            bar.update(1)
            bar.set_postfix_str(f"{len(tasks) - i} remaining")
    finally:
        bar.close()

    # Refresh the global combined JSON + summary.txt so they reflect the new emails.
    fdr.rebuild_global_files(out_dir, args.model)
    write_missing_summary(out_dir, search_dir)   # detailed recovered/still-missing summary
    rotator.save_key_status_report(out_dir / "api_key_status.txt")

    # Search-run summary in the search folder.
    summary = [
        "=" * 70, "MISSING-EMAIL SEARCH SUMMARY",
        f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}", "=" * 70, "",
        f"Mode:                    {mode}",
        f"Deep Research calls run: {searched}",
        f"Calls skipped (resume):  {skipped}  (result file already existed; use --overwrite)",
        f"Emails recovered:        {recovered}",
        f"  of which off-domain:   {off_domain_total}  (flagged 'verify' in notes_flags)",
        "",
        "Recovered emails are tagged email_source='deep_research_recovery' — spot-check before outreach.",
        "=" * 70,
    ]
    (search_dir / "_search_summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")

    fdr.logger.info("=" * 70)
    fdr.logger.info(f"DONE. calls={searched} skipped={skipped} emails_recovered={recovered} (off-domain={off_domain_total})")
    fdr.logger.info(f"Audit trail: {search_dir.resolve()}")
    fdr.logger.info("=" * 70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
