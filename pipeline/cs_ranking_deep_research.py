#!/usr/bin/env python3
"""
CS Ranking Deep Research Pipeline (Gemini Deep Research API)
============================================================

Runs Gemini's **Deep Research** agent over a region's `universities.md`
to collect exact, up-to-date CS rankings for each one:

  * US News Best Graduate Schools — Computer Science (latest edition)
  * THE World University Rankings — Computer Science subject (latest edition)
  * CSRankings.org — AI subfield rank and NLP subfield rank (US institutions)

Why Deep Research instead of a plain generate_content call: ranking values must
be READ from the live ranking pages (url_context) and cross-checked, not
recalled from model memory — the same rationale as faculty_deep_research.py,
whose infrastructure (ApiKeyRotator, polling, JSON-repair) this script imports
and reuses verbatim.

Run design
----------
Rankings are global tables, so unlike the per-university faculty search this
script processes universities in BATCHES (default 30 per batch → 6 deep-research
runs for the full list). Each batch is resume-safe: a batch whose rankings.json
already exists is skipped unless --overwrite is given.

Usage
-----
  # Inspect the exact batch prompts without spending any API quota:
  python pipeline/cs_ranking_deep_research.py --region usa --dry-run

  # Cheap live test (one small batch — also verifies the preview model is live):
  python pipeline/cs_ranking_deep_research.py --region usa --only umd.edu --only cmu.edu --only mit.edu

  # Full run over the region's list (resume-safe across batches):
  python pipeline/cs_ranking_deep_research.py --region usa

  # Rebuild the global outputs from existing batch folders (no API):
  python pipeline/cs_ranking_deep_research.py --region usa --rebuild

Outputs (under output/<region>-cs-rankings/ by default)
  batch_NN/rankings.json        — normalized ranking records for that batch
  batch_NN/report.md            — the full raw agent report
  batch_NN/prompt.txt           — the exact prompt sent (for auditing)
  All_rankings_combined.json    — every university merged, flat (global)
  cs_rankings.csv               — spreadsheet-friendly table (global)
  cs_rankings.md                — markdown table sorted by US News rank (global)
  summary.txt                   — missing/unverified values per source (global)
  api_key_status.txt            — per-key usage report (global)
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from pathlib import Path

# Reuse the faculty pipeline's infrastructure verbatim (same directory).
from faculty_deep_research import (
    DEFAULT_REGION,
    ApiKeyRotator,
    DEEP_RESEARCH_MODEL,
    DEEP_RESEARCH_MODEL_FAST,
    JSON_REPAIR_MODEL,
    POLL_INTERVAL,
    POLL_TIMEOUT,
    _try_load_json,
    available_regions,
    extract_json,
    filter_unis,
    generate_json,
    load_region,
    logger,
    parse_uni_list,
    run_deep_research,
    setup_logging,
)

# ════════════════════════════════════════════════════════════════════════════════
# Configuration
# ════════════════════════════════════════════════════════════════════════════════

BATCH_SIZE = 30

COMBINED_JSON_NAME = "All_rankings_combined.json"
CSV_NAME = "cs_rankings.csv"
MD_NAME = "cs_rankings.md"

# Values meaning "no usable rank" for sorting / summary purposes.
MISSING_VALUES = {"", "not found", "n/a", "none", "unranked"}

RANK_FIELDS = [
    ("us_news_cs_rank", "US News CS"),
    ("the_cs_rank", "THE CS"),
    ("csrankings_ai_rank", "CSRankings AI"),
    ("csrankings_nlp_rank", "CSRankings NLP"),
]

# response_schema for the JSON-repair fallback pass (OpenAPI-style dict, same
# mechanism as FACULTY_RESPONSE_SCHEMA in faculty_deep_research.py).
RANKINGS_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "universities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "university": {"type": "string"},
                    "domain": {"type": "string"},
                    "us_news_cs_rank": {"type": "string"},
                    "us_news_edition": {"type": "string"},
                    "the_cs_rank": {"type": "string"},
                    "the_edition": {"type": "string"},
                    "csrankings_ai_rank": {"type": "string"},
                    "csrankings_nlp_rank": {"type": "string"},
                    "csrankings_window": {"type": "string"},
                    "verification_sources": {"type": "array", "items": {"type": "string"}},
                    "notes": {"type": "string"},
                },
                "required": ["university", "domain"],
            },
        },
        "editions_summary": {"type": "string"},
        "methodology_notes": {"type": "string"},
    },
    "required": ["universities"],
}


# ════════════════════════════════════════════════════════════════════════════════
# Prompt building
# ════════════════════════════════════════════════════════════════════════════════

def build_batch_prompt(batch: list[dict], batch_no: int, total_batches: int) -> str:
    """Build the deep-research prompt for one batch of universities."""
    today = time.strftime("%Y-%m-%d")

    table = ["| # | University | Domain | Short name |", "|---|---|---|---|"]
    for i, u in enumerate(batch, 1):
        table.append(f"| {i} | {u['university']} | {u['domain']} | {u['short']} |")
    uni_table = "\n".join(table)

    return f"""\
You are a meticulous data researcher. Today's date is {today}. This is batch
{batch_no} of {total_batches}.

TASK
====
For EVERY university in the table below (all {len(batch)} of them, no exceptions),
find its EXACT, CURRENT position in these rankings:

  1. **US News Best Graduate Schools — Computer Science** (usnews.com). Use the
     most recent edition published as of {today}. Record which edition it is
     (e.g. "2025 edition") in `us_news_edition`.
  2. **Times Higher Education (THE) World University Rankings — Computer Science
     subject** (timeshighereducation.com). Use the most recent edition as of
     {today}. Record the edition (e.g. "2026") in `the_edition`.
  3. **CSRankings.org — AI subfield rank** and **NLP subfield rank**, counting
     rank among US institutions. CSRankings has no editions; instead record the
     publication window and area selection you used (e.g. "2015-{today[:4]},
     AI area / NLP area") in `csrankings_window`.

TARGET UNIVERSITIES (batch {batch_no}/{total_batches})
{uni_table}

METHOD — MANDATORY
==================
* OPEN the actual ranking pages with url_context and copy each rank VERBATIM
  from the page. NEVER answer from memory or general knowledge — rankings
  change between editions and your memory may be stale.
* usnews.com and timeshighereducation.com pages are paginated/searchable; use
  google_search with site: queries to reach the specific school's ranking page
  (e.g. `site:usnews.com best graduate schools computer science <university>`)
  and verify on the page itself.
* csrankings.org renders its table with client-side JavaScript, so the page
  text may not load via url_context. If so, fall back to: (a) the CSRankings
  data published on GitHub (github.com/emeryberger/CSrankings), (b) cached or
  mirrored listings found via google_search, or (c) reputable pages that quote
  current CSRankings positions. State in `notes` which fallback you used.
* Cross-check every value with at least one additional source when possible,
  and list every URL you actually used in `verification_sources`.
* Use code_execution to assemble and validate the final JSON so the output for
  all {len(batch)} universities is complete and well-formed.

VALUE RULES
===========
* All rank values are STRINGS, copied exactly as published:
  - Preserve ties: US News publishes ties like "5" shared by several schools —
    if the site shows "=5" or "5 (tie)", write "5 (tie)".
  - Preserve bands: THE lists individual ranks near the top and BANDS further
    down (e.g. "201-250"). Copy the band exactly as shown.
  - CSRankings ranks are plain integers as shown for the US region.
* "Unranked" means: you CHECKED the source and this university is genuinely
  not listed in it. "Not found" means: you could not verify the value (page
  unreachable, ambiguous match, etc.). These are DIFFERENT — never conflate
  them, and explain any "Not found" in `notes`.
* Echo each university's `domain` EXACTLY as given in the table above — it is
  the join key used to merge your answer back into our dataset.
* Do not drop, merge, or add universities. Exactly {len(batch)} records.
* Beware of similarly named institutions (e.g. multiple campuses of a state
  system). Match on the campus given in the table, using the domain to
  disambiguate.

OUTPUT FORMAT
=============
Output ONLY a single JSON object — no prose before or after, no markdown fence:

{{
  "universities": [
    {{
      "university": "<name exactly as in the table>",
      "domain": "<domain exactly as in the table>",
      "us_news_cs_rank": "<rank | Unranked | Not found>",
      "us_news_edition": "<edition/year of the US News list you read>",
      "the_cs_rank": "<rank or band | Unranked | Not found>",
      "the_edition": "<edition/year of the THE subject list you read>",
      "csrankings_ai_rank": "<rank | Unranked | Not found>",
      "csrankings_nlp_rank": "<rank | Unranked | Not found>",
      "csrankings_window": "<publication window / area settings used>",
      "verification_sources": ["<url>", "..."],
      "notes": "<ties, bands, fallbacks used, ambiguities — or empty string>"
    }}
  ],
  "editions_summary": "<one line per source: which edition/date you used>",
  "methodology_notes": "<how you accessed each source, incl. any CSRankings fallback>"
}}
"""


# ════════════════════════════════════════════════════════════════════════════════
# Normalization
# ════════════════════════════════════════════════════════════════════════════════

def _stub_record(uni: dict) -> dict:
    """All-'Not found' record for a university the agent dropped."""
    return {
        "university": uni["university"],
        "domain": uni["domain"],
        "short": uni.get("short", ""),
        "us_news_cs_rank": "Not found",
        "us_news_edition": "Not found",
        "the_cs_rank": "Not found",
        "the_edition": "Not found",
        "csrankings_ai_rank": "Not found",
        "csrankings_nlp_rank": "Not found",
        "csrankings_window": "Not found",
        "verification_sources": [],
        "notes": "MISSING from agent output — stub record added by the script.",
    }


def normalize_batch_json(data, batch: list[dict], model: str) -> dict:
    """
    Coerce the agent's JSON into our canonical per-batch object. Records are
    matched back to the input batch by domain (fallback: case-insensitive name),
    and university/domain/short are stamped from OUR list so the join keys are
    never agent-invented. Dropped universities get an explicit stub record.
    """
    if isinstance(data, list):
        data = {"universities": data}
    if not isinstance(data, dict):
        data = {}

    records = data.get("universities")
    if not isinstance(records, list):
        records = next(
            (v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict)),
            [],
        )
    records = [r for r in records if isinstance(r, dict)]

    by_domain = {str(r.get("domain", "")).strip().lower(): r for r in records}
    by_name = {str(r.get("university", "")).strip().lower(): r for r in records}

    normalized: list[dict] = []
    for uni in batch:
        rec = by_domain.get(uni["domain"].lower()) or by_name.get(uni["university"].lower())
        if rec is None:
            logger.warning(f"  Agent output missing {uni['university']} ({uni['domain']}); adding stub.")
            normalized.append(_stub_record(uni))
            continue
        sources = rec.get("verification_sources")
        normalized.append({
            "university": uni["university"],
            "domain": uni["domain"],
            "short": uni.get("short", ""),
            "us_news_cs_rank": str(rec.get("us_news_cs_rank", "Not found") or "Not found"),
            "us_news_edition": str(rec.get("us_news_edition", "") or ""),
            "the_cs_rank": str(rec.get("the_cs_rank", "Not found") or "Not found"),
            "the_edition": str(rec.get("the_edition", "") or ""),
            "csrankings_ai_rank": str(rec.get("csrankings_ai_rank", "Not found") or "Not found"),
            "csrankings_nlp_rank": str(rec.get("csrankings_nlp_rank", "Not found") or "Not found"),
            "csrankings_window": str(rec.get("csrankings_window", "") or ""),
            "verification_sources": sources if isinstance(sources, list) else [],
            "notes": str(rec.get("notes", "") or ""),
        })

    return {
        "generated_date": time.strftime("%Y-%m-%d"),
        "model": model,
        "university_count": len(normalized),
        "universities": normalized,
        "editions_summary": str(data.get("editions_summary", "") or ""),
        "methodology_notes": str(data.get("methodology_notes", "") or ""),
    }


def repair_to_json(report_text: str, rotator: ApiKeyRotator, model: str):
    """Fallback: coerce a non-JSON report into the rankings schema via a normal
    generate_content() call with response_schema (same mechanism as the faculty
    pipeline's repair pass)."""
    instruction = (
        "You are a strict data extractor. Convert the university-ranking research "
        "report below into a SINGLE JSON object matching the required schema. "
        "Include EVERY university in the report — do not drop, merge, or invent "
        "any. Copy names, domains, ranks, editions, and URLs VERBATIM. For any "
        "missing value use the string \"Not found\" (empty array for list fields). "
        "Output only the JSON.\n\n=== RANKING RESEARCH REPORT ===\n"
    )
    raw = generate_json(instruction + report_text, rotator, model, RANKINGS_RESPONSE_SCHEMA)
    return _try_load_json(raw)


# ════════════════════════════════════════════════════════════════════════════════
# Global outputs (combined JSON / CSV / markdown / summary)
# ════════════════════════════════════════════════════════════════════════════════

def is_missing(value) -> bool:
    return str(value or "").strip().lower() in MISSING_VALUES


def rank_sort_key(value: str) -> tuple[int, float]:
    """Sort key for a published rank string: leading number if present ("5 (tie)"
    → 5, "201-250" → 201), missing/unranked values last."""
    s = str(value or "").strip()
    if s.lower() in MISSING_VALUES:
        return (1, float("inf"))
    m = re.search(r"\d+(?:\.\d+)?", s)
    return (0, float(m.group(0))) if m else (1, float("inf"))


def discover_batches(out_dir: Path) -> list[dict]:
    """Load every batch_*/rankings.json under out_dir, sorted by folder name."""
    batches: list[dict] = []
    if not out_dir.is_dir():
        return batches
    for d in sorted(out_dir.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir():
            continue
        jp = d / "rankings.json"
        if not jp.exists():
            continue
        data = _try_load_json(jp.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("universities"), list):
            batches.append(data)
        else:
            logger.warning(f"  Skipping {jp} — not a valid rankings JSON object.")
    return batches


def collect_records(batches: list[dict]) -> list[dict]:
    """Flatten batches into one record list, de-duplicated by domain (later
    batches win, so a re-run with --overwrite supersedes older data)."""
    merged: dict[str, dict] = {}
    for b in batches:
        for r in b.get("universities", []):
            if isinstance(r, dict) and r.get("domain"):
                merged[str(r["domain"]).lower()] = r
    return list(merged.values())


def write_combined_json(records: list[dict], batches: list[dict], out_path: Path, model: str) -> None:
    combined = {
        "generated_date": time.strftime("%Y-%m-%d"),
        "model": model,
        "total_universities": len(records),
        "editions": [b.get("editions_summary", "") for b in batches if b.get("editions_summary")],
        "universities": records,
    }
    out_path.write_text(json.dumps(combined, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info(f"Wrote combined JSON ({len(records)} universities): {out_path}")


def write_csv(records: list[dict], out_path: Path) -> None:
    cols = [
        "university", "short", "domain",
        "us_news_cs_rank", "us_news_edition",
        "the_cs_rank", "the_edition",
        "csrankings_ai_rank", "csrankings_nlp_rank", "csrankings_window",
        "notes",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sorted(records, key=lambda r: rank_sort_key(r.get("us_news_cs_rank"))):
            w.writerow({c: r.get(c, "") for c in cols})
    logger.info(f"Wrote CSV: {out_path}")


def write_markdown(records: list[dict], out_path: Path) -> None:
    lines = [
        "# CS Rankings",
        "",
        f"Generated: {time.strftime('%Y-%m-%d')} — sorted by US News CS rank "
        "(unranked / not found last).",
        "",
        "| University | Short | US News CS | THE CS | CSRankings AI | CSRankings NLP |",
        "|---|---|---|---|---|---|",
    ]
    for r in sorted(records, key=lambda r: rank_sort_key(r.get("us_news_cs_rank"))):
        lines.append(
            f"| {r.get('university', '')} | {r.get('short', '')} "
            f"| {r.get('us_news_cs_rank', '')} | {r.get('the_cs_rank', '')} "
            f"| {r.get('csrankings_ai_rank', '')} | {r.get('csrankings_nlp_rank', '')} |"
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info(f"Wrote markdown table: {out_path}")


def write_summary(records: list[dict], out_path: Path) -> None:
    lines = [
        "=" * 70,
        "CS RANKINGS SUMMARY",
        f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 70,
        "",
        f"Universities: {len(records)}",
    ]
    for field, label in RANK_FIELDS:
        n_missing = sum(1 for r in records if is_missing(r.get(field)))
        lines.append(f"{label + ':':<18} {len(records) - n_missing} found, {n_missing} missing/unranked")
    lines += ["", "-" * 70, "MISSING OR UNRANKED VALUES BY UNIVERSITY", "-" * 70]
    any_missing = False
    for r in sorted(records, key=lambda r: str(r.get("university", "")).lower()):
        gaps = [label for field, label in RANK_FIELDS if is_missing(r.get(field))]
        if gaps:
            any_missing = True
            lines.append(f"  {r.get('university', '?')}: {', '.join(gaps)}")
    if not any_missing:
        lines.append("  (every university has all four rank values)")
    lines += ["", "=" * 70]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info(f"Wrote summary: {out_path}")


def rebuild_global_files(out_dir: Path, model: str) -> int:
    """Rebuild the global outputs from every batch_*/rankings.json on disk."""
    batches = discover_batches(out_dir)
    if not batches:
        logger.error(f"No batch_*/rankings.json found under {out_dir}.")
        return 0
    records = collect_records(batches)
    write_combined_json(records, batches, out_dir / COMBINED_JSON_NAME, model)
    write_csv(records, out_dir / CSV_NAME)
    write_markdown(records, out_dir / MD_NAME)
    write_summary(records, out_dir / "summary.txt")
    logger.info(f"Rebuilt global files from {len(batches)} batch folder(s), {len(records)} universities.")
    return len(records)


# ════════════════════════════════════════════════════════════════════════════════
# Main
# ════════════════════════════════════════════════════════════════════════════════

def make_batches(unis: list[dict], batch_size: int) -> list[list[dict]]:
    return [unis[i:i + batch_size] for i in range(0, len(unis), max(1, batch_size))]


def process_batch(batch: list[dict], batch_no: int, total_batches: int, out_dir: Path,
                  rotator: ApiKeyRotator, model: str, args) -> str:
    """Run (or resume) one batch. Returns 'ok' / 'skip' / 'fail'."""
    batch_dir = out_dir / f"batch_{batch_no:02d}"
    json_path = batch_dir / "rankings.json"
    report_path = batch_dir / "report.md"
    prompt_path = batch_dir / "prompt.txt"

    names = ", ".join(u["short"] or u["university"] for u in batch)
    logger.info(f"[batch {batch_no}/{total_batches}] {len(batch)} universities: {names}")

    if json_path.exists() and json_path.stat().st_size > 0 and not args.overwrite:
        existing = _try_load_json(json_path.read_text(encoding="utf-8"))
        if isinstance(existing, dict):
            logger.info(f"  [skip] {json_path} already exists (use --overwrite to redo).")
            return "skip"
        logger.warning(f"  {json_path.name} exists but is not valid JSON; regenerating.")

    batch_dir.mkdir(parents=True, exist_ok=True)
    prompt = build_batch_prompt(batch, batch_no, total_batches)
    prompt_path.write_text(prompt, encoding="utf-8")

    report_text = run_deep_research(prompt, rotator, model, args.poll_interval, args.poll_timeout)
    if not report_text:
        logger.error(f"  No report produced for batch {batch_no}.")
        return "fail"

    report_path.write_text(report_text, encoding="utf-8")
    logger.info(f"  Saved full report: {report_path}")

    data = extract_json(report_text)
    if data is None and not args.no_json_repair:
        logger.warning(
            "  Agent output did not parse as JSON; running structured-output "
            f"repair pass (response_schema, model={args.json_repair_model})..."
        )
        data = repair_to_json(report_text, rotator, args.json_repair_model)

    if data is None:
        logger.warning(f"  Could not obtain valid JSON for batch {batch_no}; see {report_path}.")
        return "fail"

    norm = normalize_batch_json(data, batch, model)
    json_path.write_text(json.dumps(norm, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    n_stub = sum(1 for r in norm["universities"] if "stub record" in r.get("notes", ""))
    logger.info(
        f"  Saved JSON ({norm['university_count']} universities"
        + (f", {n_stub} missing → stubs" if n_stub else "")
        + f"): {json_path}"
    )
    return "ok"


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Collect CS rankings (US News, THE, CSRankings AI/NLP) via Gemini Deep Research.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("--region", default=DEFAULT_REGION, choices=available_regions(),
                    help="Which folder under regions/ to use.")
    ap.add_argument("--uni-list", default=None, help="Override the region's universities.md.")
    ap.add_argument("--output-dir", default=None, help="Override the output folder (output/<region>-cs-rankings/).")
    ap.add_argument("--api-keys-file", default=None, help="API keys file (default: all_api.txt or env vars).")
    ap.add_argument("--model", default=DEEP_RESEARCH_MODEL, help="Deep research model id.")
    ap.add_argument("--speed", action="store_true",
                    help=f"Use the faster variant ({DEEP_RESEARCH_MODEL_FAST}) instead of max.")
    ap.add_argument("--only", action="append", default=[],
                    help="Only process universities matching this term (short name / domain / name). Repeatable.")
    ap.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="Universities per deep-research run.")
    ap.add_argument("--poll-interval", type=int, default=POLL_INTERVAL, help="Seconds between status polls.")
    ap.add_argument("--poll-timeout", type=int, default=POLL_TIMEOUT, help="Max seconds to wait per batch.")
    ap.add_argument("--overwrite", action="store_true", help="Re-run batches whose rankings.json already exists.")
    ap.add_argument("--json-repair-model", default=JSON_REPAIR_MODEL,
                    help="Model for the JSON-repair pass (used only if the agent's JSON won't parse).")
    ap.add_argument("--no-json-repair", action="store_true",
                    help="Disable the generate_content JSON-repair fallback (keep only the raw report).")
    ap.add_argument("--rebuild", action="store_true",
                    help="Rebuild the global outputs from existing batch folders, then exit (no API).")
    ap.add_argument("--dry-run", action="store_true",
                    help="Write the filled batch prompt(s) only; make no API calls.")
    ap.add_argument("--verbose", action="store_true", help="Debug-level logging.")
    args = ap.parse_args(argv)
    args.region_cfg = load_region(args.region)
    args.uni_list = args.uni_list or args.region_cfg["uni_list"]
    args.output_dir = args.output_dir or f"{args.region_cfg['output_dir']}-cs-rankings"
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    setup_logging(args.verbose)

    model = DEEP_RESEARCH_MODEL_FAST if args.speed else args.model
    out_dir = Path(args.output_dir)

    if args.rebuild:
        n = rebuild_global_files(out_dir, model)
        return 0 if n else 2

    unis = parse_uni_list(args.uni_list, args.region_cfg)
    unis = filter_unis(unis, args.only)
    if not unis:
        logger.error("No universities to process (check --uni-list / --only).")
        return 2

    batches = make_batches(unis, args.batch_size)
    out_dir.mkdir(parents=True, exist_ok=True)
    logger.info(
        f"{len(unis)} universities → {len(batches)} batch(es) of ≤{args.batch_size}. "
        f"Model: {model}"
    )

    if args.dry_run:
        for i, batch in enumerate(batches, 1):
            batch_dir = out_dir / f"batch_{i:02d}"
            batch_dir.mkdir(parents=True, exist_ok=True)
            prompt = build_batch_prompt(batch, i, len(batches))
            ppath = batch_dir / "prompt.txt"
            ppath.write_text(prompt, encoding="utf-8")
            logger.info(f"[dry-run] Wrote filled prompt: {ppath} ({len(prompt)} chars)")
        logger.info("Dry run complete — no API calls were made.")
        return 0

    try:
        rotator = ApiKeyRotator(keys_file=args.api_keys_file)
    except ValueError as e:
        logger.error(str(e))
        return 2

    succeeded = failed = skipped = 0
    for i, batch in enumerate(batches, 1):
        logger.info("=" * 70)
        status = process_batch(batch, i, len(batches), out_dir, rotator, model, args)
        if status == "ok":
            succeeded += 1
        elif status == "skip":
            skipped += 1
        else:
            failed += 1

    rebuild_global_files(out_dir, model)
    rotator.save_key_status_report(out_dir / "api_key_status.txt")

    logger.info("=" * 70)
    logger.info(f"DONE. batches: succeeded={succeeded} failed={failed} skipped={skipped}")
    logger.info(f"Output directory: {out_dir.resolve()}")
    logger.info("=" * 70)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
