#!/usr/bin/env python3
"""
Faculty Deep Research Pipeline (Gemini Deep Research API)
=========================================================

Runs Gemini's **Deep Research** agent (https://ai.google.dev/gemini-api/docs/deep-research)
over a list of universities to discover NLP / LLM / VLM faculty, then writes one JSON
file per university plus a combined JSON.

Everything country-specific lives in `regions/<region>/`, so one script serves all
countries:

  regions/usa/prompt.md         the search instructions sent to the agent
  regions/usa/universities.md   the table of universities to process
  regions/usa/region.json       AI institutes, email domains and search hints

Agent tools
-----------
  * google_search   finds staff pages, Scholar/DBLP profiles, grants and lab pages
  * url_context     opens those pages, so emails are read rather than guessed
  * code_execution  de-duplicates candidates and assembles the JSON

API key
-------
Set GEMINI_API_KEY, or put a key in `all_api.txt` in the folder you run from. That file
is git-ignored. Never commit a key.

Usage (from the repository root)
--------------------------------
  # Write the exact prompts without calling the API (free):
  python pipeline/faculty_deep_research.py --region usa --dry-run

  # One university first, to check cost and quality:
  python pipeline/faculty_deep_research.py --region usa --only buffalo.edu

  # Every university in the region (resumes: finished ones are skipped):
  python pipeline/faculty_deep_research.py --region usa

  # Rebuild the combined JSON + summary from existing folders (no API):
  python pipeline/faculty_deep_research.py --region usa --rebuild

Outputs (under output/<region>/ by default)
  <University_Name>/faculty.json  structured faculty records
  <University_Name>/report.md     the raw agent report
  <University_Name>/prompt.txt    the exact prompt that was sent
  All_faculty_combined.json       every university merged
  summary.txt                     totals + missing emails by university
  api_key_status.txt              per-key usage report

Why JSON via a repair pass? The Deep Research agent does NOT support structured
output, so the prompt asks it to emit JSON, the script parses that directly, and
only if that fails does it run a generate_content() pass with
response_mime_type="application/json" + response_schema to coerce valid JSON.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from pathlib import Path

from google import genai
from google.genai import types

try:
    from tqdm import tqdm
except ImportError:  # graceful fallback — progress bars become no-ops
    class tqdm:  # type: ignore
        """Minimal stand-in if tqdm isn't installed: iterates transparently and
        routes .write() to print, so the pipeline still runs (without bars)."""
        def __init__(self, iterable=None, **kwargs):
            self._iterable = iterable if iterable is not None else []

        def __iter__(self):
            return iter(self._iterable)

        def set_postfix_str(self, *a, **k):
            pass

        def update(self, n: int = 1):
            pass

        def close(self):
            pass

        @staticmethod
        def write(msg, file=None):
            print(msg, file=file)

# ════════════════════════════════════════════════════════════════════════════════
# Configuration
# ════════════════════════════════════════════════════════════════════════════════

# Deep Research model for the faculty-search task (maximum comprehensiveness).
DEEP_RESEARCH_MODEL = "deep-research-max-preview-04-2026"
# Faster / lighter variant, selectable with --speed.
DEEP_RESEARCH_MODEL_FAST = "deep-research-preview-04-2026"

PIPELINE_DIR = Path(__file__).resolve().parent
REGIONS_DIR = PIPELINE_DIR / "regions"          # One folder per country
DEFAULT_REGION = "usa"
OUTPUT_ROOT = PIPELINE_DIR.parent / "output"    # Results go to output/<region>/ (git-ignored)

API_KEYS_FILE = "all_api.txt"        # Default API keys file (git-ignored)
CALLS_PER_DAY = 500                    # Max API calls per key per day
RATE_LIMIT_DELAY = 5.0                 # Delay between API calls (seconds)
MAX_RETRIES = 3                        # Max retry attempts per research task

# Deep-research polling controls (these tasks run for several minutes).
POLL_INTERVAL = 15                     # Seconds between status polls
POLL_TIMEOUT = 5400                    # Max seconds to wait for one university (90 min)
MAX_POLL_TRANSIENT_ERRORS = 6         # Consecutive poll get() errors before giving up

# Built-in tools for the agent. See the module docstring for the rationale.
DEEP_RESEARCH_TOOLS = [
    {"type": "google_search"},
    {"type": "url_context"},
    {"type": "code_execution"},
]

# Agent behaviour. collaborative_planning MUST be False for an unattended script
# (True makes the agent pause for a human to approve its plan).
AGENT_CONFIG = {
    "type": "deep-research",
    "thinking_summaries": "auto",
    "collaborative_planning": False,
}

# Interaction status buckets (lower-cased before comparison; supersets for safety).
TERMINAL_SUCCESS = {"completed", "succeeded", "success", "done"}
TERMINAL_FAILURE = {"failed", "error", "errored", "cancelled", "canceled", "expired"}
NEEDS_INPUT = {"awaiting_input", "requires_action", "needs_input", "paused", "awaiting_approval"}


def available_regions() -> list[str]:
    return sorted(p.parent.name for p in REGIONS_DIR.glob("*/region.json"))


def load_region(name: str) -> dict:
    """Read regions/<name>/region.json and add the paths that belong to it."""
    folder = REGIONS_DIR / name
    cfg = json.loads((folder / "region.json").read_text(encoding="utf-8"))
    cfg["prompt_file"] = folder / "prompt.md"
    cfg["uni_list"] = folder / "universities.md"
    cfg["output_dir"] = OUTPUT_ROOT / name
    return cfg


# Official-email priority now lives in the prompt itself (Step 4 + Global Rules),
# so nothing is appended at runtime. The script only substitutes [CURRENT_DATE].

# ── JSON output ──
# Deep Research itself does NOT support structured output (verified against the docs:
# "The Deep Research Agent currently doesn't support structured outputs"), so we
# CANNOT pass response_mime_type / response_schema to interactions.create(). Instead
# the PROMPT asks the agent to emit a JSON object, the script parses that text
# directly, and ONLY if that parse fails does it run a normal generate_content()
# repair pass WITH response_mime_type="application/json" + response_schema, to coerce
# the report into valid JSON.
JSON_REPAIR_MODEL = "gemini-3.1-flash-lite"   # model for the fallback JSON-repair pass
COMBINED_JSON_NAME = "All_faculty_combined.json"   # global file, at the output-dir root

# response_schema for the repair pass (OpenAPI-style dict, like the pipeline's schema).
FACULTY_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "university": {"type": "string"},
        "faculty": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rank": {"type": "integer"},
                    "full_name": {"type": "string"},
                    "department": {"type": "string"},
                    "research_focus": {"type": "string"},
                    "activity_level": {"type": "string"},
                    "publication_strength": {"type": "string"},
                    "sample_publications": {"type": "array", "items": {"type": "string"}},
                    "official_email": {"type": "string"},
                    "google_scholar_url": {"type": "string"},
                    "personal_or_lab_url": {"type": "string"},
                    "dblp_or_semantic_scholar_url": {"type": "string"},
                    "funding": {"type": "string"},
                    "active_projects_lab": {"type": "string"},
                    "phd_recruiting": {"type": "string"},
                    "verification_sources": {"type": "array", "items": {"type": "string"}},
                    "notes_flags": {"type": "string"},
                },
                "required": ["full_name", "department", "research_focus", "official_email"],
            },
        },
        "summary_statistics": {"type": "string"},
        "dropped_candidates": {"type": "string"},
        "discovery_route_audit": {"type": "string"},
        "coverage_confidence": {"type": "string"},
    },
    "required": ["faculty"],
}

# ════════════════════════════════════════════════════════════════════════════════
# Logging Setup
# ════════════════════════════════════════════════════════════════════════════════

logger = logging.getLogger("faculty_deep_research")


class _TqdmLoggingHandler(logging.Handler):
    """Emit log records via tqdm.write so they don't corrupt an active progress
    bar. Bars and logs both share sys.stdout, so they never interleave badly."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            tqdm.write(self.format(record), file=sys.stdout)
        except Exception:
            self.handleError(record)


def setup_logging(verbose: bool = False) -> None:
    """Configure structured logging to stdout, tqdm-aware so progress bars and
    log lines coexist cleanly."""
    level = logging.DEBUG if verbose else logging.INFO
    fmt = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console = _TqdmLoggingHandler()
    console.setFormatter(fmt)
    console.setLevel(level)
    logger.handlers.clear()   # avoid duplicate handlers if called more than once
    logger.addHandler(console)
    logger.setLevel(level)


# ════════════════════════════════════════════════════════════════════════════════
# API Key Management
# ════════════════════════════════════════════════════════════════════════════════

class ApiKeyRotator:
    """
    Manages multiple Gemini API keys with automatic rotation and error handling.

    API-handling strategy ported faithfully from cluster_gemini.py's
    GeminiApiKeyManager.

    Features:
      - Round-robin rotation through keys
      - Per-key usage tracking with calls_per_day limit
      - Three-way error classification: permanent / rate_limit / transient
          * permanent (leaked/revoked/invalid key) → blacklist forever
          * rate_limit (429/quota): temporary cooldown for the first 2 hits,
            then mark the key exhausted after 3 consecutive hits
          * transient (server/network): exponential cooldown, retry-able
      - Server retry-delay extraction from 429 messages ("retry in 36.8s")
      - Per-key client caching (one genai.Client per API key)
      - Distinguishes "all keys permanently dead" from "all just cooling down"

    Loads keys from:
      1. A specified file (one key per line, or comma-separated)
      2. Environment variables: GEMINI_API_KEY_1, GEMINI_API_KEY_2, ...
      3. Fallback single key: GEMINI_API_KEY
    """

    def __init__(
        self,
        keys_file: str | None = None,
        calls_per_day: int = CALLS_PER_DAY,
        rate_limit_delay: float = RATE_LIMIT_DELAY,
    ):
        self.keys: list[str] = []
        self.calls_per_day = calls_per_day
        self.rate_limit_delay = rate_limit_delay
        self._current_index: int = 0
        self._total_calls: int = 0

        # Per-key tracking
        self.usage_count: dict[str, int] = {}
        self.failure_count: dict[str, int] = {}
        self.cooldown_until: dict[str, float] = {}
        self._rate_limit_hits: dict[str, int] = {}  # consecutive 429s per key
        self.exhausted_keys: set[str] = set()       # quota burned (may recover next day)
        self.blacklisted_keys: set[str] = set()     # permanently invalid (leaked/revoked)
        self._clients: dict[str, genai.Client] = {}

        self._load_keys(keys_file)
        if not self.keys:
            raise ValueError(
                "No API keys found. Provide keys via:\n"
                f"  1. File: {API_KEYS_FILE} (one key per line)\n"
                "  2. Env vars: GEMINI_API_KEY_1, GEMINI_API_KEY_2, ...\n"
                "  3. Env var: GEMINI_API_KEY (single key)"
            )

        # Initialize per-key tracking dicts
        for key in self.keys:
            self.usage_count[key] = 0
            self.failure_count[key] = 0
            self.cooldown_until[key] = 0.0
            self._rate_limit_hits[key] = 0

        # Cache the first client
        self._clients[self.keys[0]] = genai.Client(api_key=self.keys[0])

        logger.info(
            f"ApiKeyRotator initialized with {len(self.keys)} key(s), "
            f"calls_per_day={calls_per_day}, delay={rate_limit_delay}s"
        )

    def _load_keys(self, keys_file: str | None) -> None:
        """Load API keys from file or environment variables."""
        # Try file-based loading
        paths_to_try = []
        if keys_file:
            paths_to_try.append(keys_file)
        paths_to_try.append(API_KEYS_FILE)

        for path in paths_to_try:
            if os.path.exists(path):
                try:
                    with open(path, "r") as fh:
                        content = fh.read().strip()
                    if content:
                        raw = re.split(r"[,\n]+", content)
                        self.keys = [k.strip() for k in raw if k.strip()]
                        if self.keys:
                            logger.info(f"Loaded {len(self.keys)} API key(s) from {path}")
                            return
                except Exception as e:
                    logger.warning(f"Failed to read keys from {path}: {e}")

        # Try numbered environment variables: GEMINI_API_KEY_1, GEMINI_API_KEY_2, ...
        i = 1
        while True:
            key = os.environ.get(f"GEMINI_API_KEY_{i}", "").strip()
            if not key:
                break
            self.keys.append(key)
            i += 1

        if self.keys:
            logger.info(f"Loaded {len(self.keys)} API key(s) from environment variables")
            return

        # Try single environment variable
        single = os.environ.get("GEMINI_API_KEY", "").strip()
        if single:
            self.keys = [single]
            logger.info("Loaded 1 API key from GEMINI_API_KEY env var")

    @property
    def current_key(self) -> str:
        """Return the current API key."""
        return self.keys[self._current_index]

    @property
    def current_key_masked(self) -> str:
        """Return the current key with middle chars masked."""
        key = self.current_key
        return key[:4] + "..." + key[-4:] if len(key) > 8 else "****"

    def get_client(self) -> genai.Client:
        """Return a cached genai.Client for the current API key."""
        key = self.current_key
        if key not in self._clients:
            self._clients[key] = genai.Client(api_key=key)
        return self._clients[key]

    def rotate_key(self) -> bool:
        """
        Rotate to the next available API key.
        Skips blacklisted, exhausted, and cooldown keys.
        Returns True if a valid key was found, False if all keys are unavailable.
        """
        attempts = 0
        while attempts < len(self.keys):
            self._current_index = (self._current_index + 1) % len(self.keys)
            attempts += 1
            key = self.keys[self._current_index]
            if key in self.blacklisted_keys:
                continue
            if key in self.exhausted_keys:
                continue
            if time.time() < self.cooldown_until.get(key, 0):
                continue
            if self.usage_count.get(key, 0) >= self.calls_per_day:
                self.exhausted_keys.add(key)
                continue
            logger.info(
                f"Rotated to key [{self._current_index}] "
                f"(masked: {self.current_key_masked}, "
                f"usage: {self.usage_count.get(key, 0)}/{self.calls_per_day})"
            )
            return True
        logger.error("All API keys are exhausted, blacklisted, or in cooldown!")
        return False

    def has_any_usable_key(self) -> bool:
        """
        True if any key could still be used (not blacklisted, not exhausted —
        possibly in cooldown but will recover). False only if every key is
        permanently dead.
        """
        for key in self.keys:
            if key in self.blacklisted_keys:
                continue
            if key in self.exhausted_keys:
                continue
            return True
        return False

    def park_key(self, key: str, seconds: float) -> None:
        """Apply a temporary cooldown to a specific key (used by the caller to
        park a transiently-failing key once it rotates away from it)."""
        if key in self.keys:
            self.cooldown_until[key] = time.time() + seconds

    def wait_for_cooldown_expiry(self) -> float:
        """
        Shortest remaining cooldown across all non-blacklisted, non-exhausted
        keys. Returns 0 if a key is already available.
        """
        now = time.time()
        min_wait = float("inf")
        for key in self.keys:
            if key in self.blacklisted_keys or key in self.exhausted_keys:
                continue
            remaining = self.cooldown_until.get(key, 0) - now
            if remaining <= 0:
                return 0  # already available
            min_wait = min(min_wait, remaining)
        return min_wait if min_wait != float("inf") else 0

    def report_success(self) -> None:
        """Report a successful API call — increments usage count, resets failure count."""
        key = self.current_key
        self.usage_count[key] = self.usage_count.get(key, 0) + 1
        self.failure_count[key] = 0
        self._rate_limit_hits[key] = 0
        self._total_calls += 1

    def blacklist_key(self, key: str | None = None) -> None:
        """Permanently blacklist a key (leaked/revoked/invalid) for this run."""
        key = key or self.current_key
        self.blacklisted_keys.add(key)
        masked = key[:4] + "..." + key[-4:] if len(key) > 8 else "****"
        idx = self.keys.index(key) if key in self.keys else -1
        logger.warning(
            f"Key [{idx}] ({masked}) PERMANENTLY BLACKLISTED — will not be retried."
        )

    def blacklisted_key_indices(self) -> list[int]:
        """Positions (in self.keys) of currently-blacklisted keys — for checkpointing
        without writing raw key strings to disk."""
        return sorted(self.keys.index(k) for k in self.blacklisted_keys if k in self.keys)

    def restore_blacklisted_key_indices(self, indices: list[int]) -> None:
        """Re-blacklist keys from a checkpoint by index (keys load in stable order)."""
        for i in indices:
            if isinstance(i, int) and 0 <= i < len(self.keys):
                self.blacklisted_keys.add(self.keys[i])
                logger.info(f"Restored blacklisted key [{i}] from checkpoint")

    def report_error(self, error: Exception) -> str:
        """
        Report an API call error; classify and handle it.

        Returns the error type: 'permanent', 'rate_limit', or 'transient'.

        Rate-limit handling: the first 2 hits on a key apply a temporary
        cooldown (using the server's retry delay if given, min 45s); a 3rd
        consecutive hit marks the key exhausted (daily quota truly burned).
        """
        key = self.current_key
        self.failure_count[key] = self.failure_count.get(key, 0) + 1
        error_type = self.classify_error_type(error)

        if error_type == "permanent":
            self.blacklist_key(key)
        elif error_type == "rate_limit":
            self._rate_limit_hits[key] = self._rate_limit_hits.get(key, 0) + 1
            hits = self._rate_limit_hits[key]
            if hits >= 3:
                self.exhausted_keys.add(key)
                logger.warning(
                    f"Key [{self._current_index}] ({self.current_key_masked}) "
                    f"EXHAUSTED — hit rate-limit {hits} times, daily quota likely used up."
                )
            else:
                retry_delay = self._extract_retry_delay(error)
                cooldown = max(retry_delay, 45)
                self.cooldown_until[key] = time.time() + cooldown
                logger.warning(
                    f"Key [{self._current_index}] ({self.current_key_masked}) "
                    f"rate-limited (hit {hits}/3), cooldown {cooldown:.0f}s. "
                    f"Will retry after cooldown."
                )
        else:  # transient
            # Deliberately NO cooldown here. Same-call quick backoff + retry is the
            # caller's job; a cooldown is applied (via park_key) only when the loop
            # gives up on this key and rotates to another. This prevents a single-key
            # run from stalling on a long cooldown over a brief network blip.
            logger.warning(
                f"Key [{self._current_index}] ({self.current_key_masked}) "
                f"transient error: {str(error)[:150]}"
            )

        return error_type

    @staticmethod
    def _extract_retry_delay(error: Exception) -> float:
        """
        Extract the retry delay from a 429 error message.
        Handles 'retry in 36.8s' and 'retryDelay: "36s"'. Returns 0 if absent.
        """
        msg = str(error)
        match = re.search(r"retry\s+in\s+([\d.]+)\s*s", msg, re.IGNORECASE)
        if match:
            return float(match.group(1))
        match = re.search(r"retryDelay.*?'(\d+)s'", msg)
        if match:
            return float(match.group(1))
        return 0

    def classify_error_type(self, error: Exception) -> str:
        """
        Classify an API error:
          - 'permanent': key is dead forever (leaked, revoked, invalid)
          - 'rate_limit': key hit quota/rate limits (may recover later)
          - 'transient': temporary server/network error (retry after cooldown)
        """
        msg = str(error).lower()

        permanent_indicators = [
            "leaked", "api_key_invalid", "api key invalid",
            "permission_denied", "permission denied", "forbidden",
            "invalid api key", "key not found",
            "api key not valid", "api key expired", "revoked", "disabled",
        ]
        quota_indicators_in_403 = ["quota", "rate limit", "rate_limit", "resource_exhausted"]

        if any(ind in msg for ind in permanent_indicators):
            # A 403 that is actually a quota error should be treated as rate_limit
            if any(qi in msg for qi in quota_indicators_in_403):
                return "rate_limit"
            return "permanent"

        rate_limit_indicators = [
            "429", "quota", "rate limit", "rate_limit",
            "resource_exhausted", "too many requests", "resourceexhausted",
        ]
        if any(ind in msg for ind in rate_limit_indicators):
            return "rate_limit"

        return "transient"

    def wait_rate_limit(self) -> None:
        """Wait for the configured rate limit delay."""
        time.sleep(self.rate_limit_delay)

    def get_usage_stats(self) -> dict:
        """Return usage statistics across all keys."""
        total_used = sum(self.usage_count.values())
        total_available = len(self.keys) * self.calls_per_day
        return {
            "total_used": total_used,
            "total_available": total_available,
            "active_keys": len(self.keys) - len(self.exhausted_keys) - len(self.blacklisted_keys),
            "exhausted_keys": len(self.exhausted_keys),
            "blacklisted_keys": len(self.blacklisted_keys),
        }

    @property
    def total_calls(self) -> int:
        return self._total_calls

    def save_key_status_report(self, output_path: Path) -> None:
        """Write a human-readable report of per-key status to a text file."""
        lines: list[str] = ["=" * 70, "API KEY STATUS REPORT",
                            f"Generated at: {time.strftime('%Y-%m-%d %H:%M:%S')}",
                            "=" * 70, "",
                            f"Total keys: {len(self.keys)}",
                            f"Total API calls made: {self._total_calls}",
                            f"Calls per day limit: {self.calls_per_day}", ""]
        for idx, key in enumerate(self.keys):
            masked = key[:4] + "..." + key[-4:] if len(key) > 8 else "****"
            usage = self.usage_count.get(key, 0)
            if key in self.blacklisted_keys:
                status = "PERMANENTLY BLACKLISTED — leaked/invalid"
            elif key in self.exhausted_keys:
                status = "EXHAUSTED"
            elif usage > 0:
                status = f"ACTIVE — remaining {self.calls_per_day - usage}"
            else:
                status = "INTACT (unused)"
            lines.append(f"  Key [{idx}] {masked}  — usage: {usage}/{self.calls_per_day}  [{status}]")
        lines.append("=" * 70)
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            logger.info(f"Saved API key status report: {output_path}")
        except OSError as e:
            logger.warning(f"Failed to save key status report: {e}")


# ════════════════════════════════════════════════════════════════════════════════
# University list parsing
# ════════════════════════════════════════════════════════════════════════════════

def slugify(name: str) -> str:
    """Filesystem-safe slug from a university name."""
    s = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")
    return s or "university"


def parse_uni_list(path: str | Path, region: dict) -> list[dict]:
    """
    Parse the markdown table in universities.md into a list of dicts with keys:
    university, address, domain, short, institute.

    Columns expected (in order):
      TARGET_UNIVERSITY | TARGET_UNIVERSITY_FULL_ADDRESS | UNIVERSITY_DOMAIN | UNIVERSITY_SHORT_NAME
    """
    p = Path(path)
    if not p.exists():
        logger.error(f"University list not found: {path}")
        return []

    unis: list[dict] = []
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 4:
            continue
        joined = "".join(cells)
        # Skip the header row and the |---|---| separator row.
        if "target_university" in joined.lower():
            continue
        if set(joined) <= set("-: "):
            continue

        university, address, domain, short = cells[0], cells[1], cells[2], cells[3]
        if not university or not domain:
            continue

        institute = region["institutes"].get(domain.lower()) or (
            region["institute_hint"].format(university=university, short=short)
        )
        unis.append({
            "university": university,
            "address": address,
            "domain": domain,
            "short": short,
            "institute": institute,
        })

    logger.info(f"Parsed {len(unis)} universit(y/ies) from {path}")
    return unis


# ════════════════════════════════════════════════════════════════════════════════
# Prompt templating
# ════════════════════════════════════════════════════════════════════════════════

def build_config_block(uni: dict) -> str:
    """Clean, unambiguous replacement for the prompt's box-drawing placeholder
    table, filled with this university's concrete values."""
    rows = [
        ("TARGET_UNIVERSITY", uni["university"]),
        ("TARGET_UNIVERSITY_FULL_ADDRESS", uni["address"]),
        ("UNIVERSITY_DOMAIN", uni["domain"]),
        ("UNIVERSITY_SHORT_NAME", uni["short"]),
        ("REGIONAL_AI_INSTITUTE", uni["institute"]),
    ]
    w = max(len(k) for k, _ in rows)
    lines = ["=" * 64, "TARGET CONFIGURATION (filled in for this run)", "=" * 64]
    lines += [f"{k.ljust(w)} : {v}" for k, v in rows]
    lines.append("=" * 64)
    return "\n".join(lines)


def fill_prompt(template: str, uni: dict) -> str:
    """
    Produce the final prompt for one university:
      1. Replace the box-drawing reference table (the only place with hard-coded
         example values) with a clean filled-in config block.
      2. Substitute every [PLACEHOLDER] token (including [CURRENT_DATE]) in the body.

    Note: [Full Name], [Faculty Full Name], etc. are instructions to the agent
    and are intentionally left untouched — only the five configuration tokens
    are substituted.
    """
    config_block = build_config_block(uni)

    # Replace the first box-drawing table (┌ ... ┘) with the config block.
    # A function replacement avoids backslash/group interpretation in re.subn.
    text, n = re.subn(r"┌[\s\S]*?┘", lambda _m: config_block, template, count=1)
    if n == 0:
        logger.warning("Reference placeholder table not found; prepending config block.")
        text = config_block + "\n\n" + template

    # Anchor temporal language ("current"/"active"/"recruiting") to the run date.
    today = time.strftime("%Y-%m-%d")

    # Longest token first is not strictly required (closing ']' makes them
    # non-overlapping), but kept for clarity.
    for token, value in [
        ("[TARGET_UNIVERSITY_FULL_ADDRESS]", uni["address"]),
        ("[TARGET_UNIVERSITY]", uni["university"]),
        ("[UNIVERSITY_DOMAIN]", uni["domain"]),
        ("[UNIVERSITY_SHORT_NAME]", uni["short"]),
        ("[REGIONAL_AI_INSTITUTE]", uni["institute"]),
        ("[CURRENT_DATE]", today),
    ]:
        text = text.replace(token, value)

    return text


# ════════════════════════════════════════════════════════════════════════════════
# Deep Research call + polling
# ════════════════════════════════════════════════════════════════════════════════

def _create_interaction(client: genai.Client, prompt: str, model: str):
    """Start a background Deep Research interaction. Falls back gracefully if this
    SDK build doesn't accept agent_config/tools kwargs."""
    try:
        return client.interactions.create(
            input=prompt,
            agent=model,
            tools=DEEP_RESEARCH_TOOLS,
            agent_config=AGENT_CONFIG,
            background=True,
        )
    except TypeError as e:
        logger.warning(f"create() signature mismatch ({e}); retrying without agent_config.")
        return client.interactions.create(
            input=prompt,
            agent=model,
            tools=DEEP_RESEARCH_TOOLS,
            background=True,
        )


def extract_report_text(interaction) -> str:
    """
    Robustly pull the final report text out of a completed interaction.

    The documented shape is interaction.steps[-1].content[i].text, where each
    step has a .type ("model_output") and a list of content items with their own
    .type ("text") and .text. We defend against minor SDK shape differences and
    fall back to .outputs / .output_text / .text.
    """
    def texts_from_step(step) -> list[str]:
        out = []
        for item in (getattr(step, "content", None) or []):
            itype = getattr(item, "type", None)
            txt = getattr(item, "text", None)
            if txt and (itype in (None, "text")):
                out.append(txt)
        return out

    steps = getattr(interaction, "steps", None) or []

    # Prefer the last model-output step that carries text.
    for step in reversed(steps):
        stype = getattr(step, "type", None)
        if stype in (None, "model_output", "model_response", "output", "final"):
            chunk = texts_from_step(step)
            if chunk:
                return "\n".join(chunk).strip()

    # Fallback: last step of any type that has text.
    for step in reversed(steps):
        chunk = texts_from_step(step)
        if chunk:
            return "\n".join(chunk).strip()

    # Fallback: outputs[].text
    for out in reversed(getattr(interaction, "outputs", None) or []):
        txt = getattr(out, "text", None)
        if txt:
            return txt.strip()

    # Fallback: scalar attributes.
    for attr in ("output_text", "text"):
        val = getattr(interaction, attr, None)
        if val:
            return str(val).strip()

    return ""


def poll_interaction(client: genai.Client, interaction_id: str,
                     poll_interval: int, poll_timeout: int):
    """
    Poll a background interaction until it reaches a terminal state or times out.
    Returns the final interaction object. Transient get() errors are tolerated
    (the task keeps running server-side); too many in a row raise.
    """
    start = time.time()
    transient = 0
    last_status = None
    interaction = None

    while True:
        elapsed = time.time() - start
        if elapsed > poll_timeout:
            raise TimeoutError(
                f"Deep research exceeded poll_timeout={poll_timeout}s "
                f"(id={interaction_id}, last status={last_status})"
            )

        time.sleep(poll_interval)

        try:
            interaction = client.interactions.get(interaction_id)
            transient = 0
        except Exception as e:
            transient += 1
            logger.warning(
                f"  poll get() error {transient}/{MAX_POLL_TRANSIENT_ERRORS}: "
                f"{str(e)[:120]}"
            )
            if transient >= MAX_POLL_TRANSIENT_ERRORS:
                raise
            continue

        status = (getattr(interaction, "status", "") or "").lower()
        if status != last_status:
            logger.info(f"  status: {status or '(unknown)'}  (elapsed {int(elapsed)}s)")
            last_status = status

        if status in TERMINAL_SUCCESS or status in TERMINAL_FAILURE:
            return interaction
        if status in NEEDS_INPUT:
            logger.error(
                f"  Interaction is waiting for human input (status={status}); "
                f"collaborative_planning must be False. Aborting this attempt."
            )
            return interaction


def run_deep_research(prompt: str, key_rotator: ApiKeyRotator, model: str,
                      poll_interval: int, poll_timeout: int) -> str | None:
    """
    Run one Deep Research task with multi-key rotation, mirroring the pipeline's
    permanent/rate_limit/transient handling. Returns the final report text, or
    None if every key is unavailable / all attempts fail.
    """
    max_attempts = max(MAX_RETRIES, len(key_rotator.keys) * 2)
    last_error = None

    for attempt in range(max_attempts):
        # Ensure the current key is usable; rotate (or wait) if not.
        current = key_rotator.current_key
        if (
            current in key_rotator.blacklisted_keys
            or current in key_rotator.exhausted_keys
            or time.time() < key_rotator.cooldown_until.get(current, 0)
        ):
            if not key_rotator.rotate_key():
                if key_rotator.has_any_usable_key():
                    wait = key_rotator.wait_for_cooldown_expiry()
                    if wait > 0:
                        logger.info(f"  All keys cooling down; waiting {wait:.0f}s...")
                        time.sleep(wait + 1)
                        continue
                logger.error("  No usable API key remains.")
                break

        # --- Start the interaction ---
        try:
            key_rotator.wait_rate_limit()
            client = key_rotator.get_client()
            logger.info(
                f"  Starting deep research (model={model}, "
                f"key={key_rotator.current_key_masked}, "
                f"attempt {attempt + 1}/{max_attempts})..."
            )
            interaction = _create_interaction(client, prompt, model)
        except AttributeError:
            logger.error(
                "This google-genai build has no 'interactions' API. "
                "Upgrade with:  pip install -U 'google-genai>=1.55.0'"
            )
            return None
        except Exception as e:
            last_error = e
            etype = key_rotator.report_error(e)
            logger.warning(f"  create() failed ({etype}): {str(e)[:160]}")
            if etype in ("permanent", "rate_limit"):
                if not key_rotator.rotate_key() and not key_rotator.has_any_usable_key():
                    break
            else:  # transient — brief backoff, retry same key
                time.sleep(min(2 ** (attempt + 1), 10))
            continue

        interaction_id = getattr(interaction, "id", None)
        if not interaction_id:
            logger.warning("  create() returned no interaction id; retrying.")
            continue
        logger.info(f"  Interaction started: id={interaction_id}")

        # --- Poll to completion ---
        try:
            final = poll_interaction(client, interaction_id, poll_interval, poll_timeout)
        except Exception as e:
            last_error = e
            logger.warning(f"  Polling aborted: {str(e)[:160]}. Rotating key and retrying.")
            key_rotator.rotate_key()
            continue

        status = (getattr(final, "status", "") or "").lower()
        if status in TERMINAL_SUCCESS:
            text = extract_report_text(final)
            if text.strip():
                key_rotator.report_success()
                logger.info(f"  Deep research completed ({len(text)} chars).")
                return text
            logger.warning("  Completed but report text was empty; retrying.")
            key_rotator.rotate_key()
            continue

        # Non-success terminal (or needs-input) state.
        err = getattr(final, "error", None)
        last_error = err or f"status={status}"
        logger.warning(
            f"  Research did not complete (status={status}, error={str(err)[:120]}). "
            f"Rotating key and retrying."
        )
        # Best-effort classification if there's an error payload.
        if err is not None:
            key_rotator.report_error(err if isinstance(err, Exception) else Exception(str(err)))
        key_rotator.rotate_key()
        continue

    logger.error(
        f"  Deep research FAILED after {max_attempts} attempts. "
        f"Last error: {str(last_error)[:200]}"
    )
    return None


# ════════════════════════════════════════════════════════════════════════════════
# Output extraction
# ════════════════════════════════════════════════════════════════════════════════

def extract_json(report_text: str):
    """
    Pull a JSON object out of the agent's report. The prompt asks for ONLY a JSON
    object, but Deep Research may still wrap it in a ```json fence or add stray
    prose, so we try several candidates plus a light trailing-comma cleanup.
    Returns the parsed object (dict/list) or None.
    """
    text = (report_text or "").strip()
    candidates: list[str] = []

    fence = re.search(r"```(?:json)?\s*\n([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        candidates.append(fence.group(1).strip())

    candidates.append(text)

    # Outermost {...} (handles leading/trailing prose around the object).
    first, last = text.find("{"), text.rfind("}")
    if first != -1 and last > first:
        candidates.append(text[first:last + 1])

    for cand in candidates:
        obj = _try_load_json(cand)
        if obj is not None:
            return obj
    return None


def _try_load_json(s: str | None):
    """json.loads with a light cleanup (strip trailing commas) on failure."""
    if not s:
        return None
    s = s.strip()
    try:
        return json.loads(s)
    except Exception:
        pass
    try:
        return json.loads(re.sub(r",(\s*[}\]])", r"\1", s))  # drop trailing commas
    except Exception:
        return None


def normalize_university_json(data, uni: dict, model: str) -> dict:
    """
    Coerce whatever the agent returned into our canonical per-university object and
    stamp authoritative metadata (university/domain/address/date/model) ourselves,
    so those fields are never wrong even if the agent fumbled them.
    """
    if isinstance(data, list):
        data = {"faculty": data}
    if not isinstance(data, dict):
        data = {}

    faculty = data.get("faculty")
    if not isinstance(faculty, list):
        # Be forgiving: take the first list-of-objects value we can find.
        faculty = next(
            (v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict)),
            [],
        )
    faculty = [f for f in faculty if isinstance(f, dict)]

    return {
        "university": uni["university"],
        "domain": uni["domain"],
        "address": uni["address"],
        "generated_date": time.strftime("%Y-%m-%d"),
        "model": model,
        "faculty_count": len(faculty),
        "faculty": faculty,
        "summary_statistics": data.get("summary_statistics", ""),
        "dropped_candidates": data.get("dropped_candidates", ""),
        "discovery_route_audit": data.get("discovery_route_audit", ""),
        "coverage_confidence": data.get("coverage_confidence", ""),
    }


def generate_json(prompt: str, key_rotator: ApiKeyRotator, model: str, schema: dict) -> str | None:
    """
    Multi-key generate_content() call that forces JSON via
    response_mime_type="application/json" + response_schema.
    Returns the raw JSON text, or None.
    """
    max_attempts = max(MAX_RETRIES, len(key_rotator.keys) * 2)
    last_error = None

    for attempt in range(max_attempts):
        current = key_rotator.current_key
        if (
            current in key_rotator.blacklisted_keys
            or current in key_rotator.exhausted_keys
            or time.time() < key_rotator.cooldown_until.get(current, 0)
        ):
            if not key_rotator.rotate_key():
                if key_rotator.has_any_usable_key():
                    wait = key_rotator.wait_for_cooldown_expiry()
                    if wait > 0:
                        time.sleep(wait + 1)
                        continue
                break

        try:
            key_rotator.wait_rate_limit()
            client = key_rotator.get_client()
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                ),
            )
            key_rotator.report_success()
            return (response.text or "").strip()
        except Exception as e:
            last_error = e
            etype = key_rotator.report_error(e)
            if etype in ("permanent", "rate_limit"):
                if not key_rotator.rotate_key() and not key_rotator.has_any_usable_key():
                    break
            else:
                time.sleep(min(2 ** (attempt + 1), 10))
            continue

    logger.error(f"  JSON-repair generate_content failed. Last error: {str(last_error)[:160]}")
    return None


def repair_to_json(report_text: str, key_rotator: ApiKeyRotator, model: str):
    """
    Fallback for when Deep Research's text won't parse as JSON: ask a normal model
    (with a response_schema) to convert the report into a valid JSON object.
    NOTE: this round-trips through a smaller model, which could in rare cases drop
    entries from a very long list — it runs ONLY when direct parsing has failed.
    """
    instruction = (
        "You are a strict data extractor. Convert the faculty research report below "
        "into a SINGLE JSON object that matches the required schema. Include EVERY "
        "faculty member that appears in the report — do not drop, merge, summarize, "
        "or invent anyone. Copy names, emails, and URLs VERBATIM. For any missing "
        "value use the string \"Not found\" (or an empty array for list fields). "
        "Output only the JSON.\n\n=== FACULTY RESEARCH REPORT ===\n"
    )
    raw = generate_json(instruction + report_text, key_rotator, model, FACULTY_RESPONSE_SCHEMA)
    return _try_load_json(raw)


def write_combined_json(results: list[tuple[dict, dict]], out_path: Path, model: str) -> int:
    """
    Merge every per-university result into one global JSON file: a flat "faculty"
    array where each record is tagged with its "university". Returns faculty count.
    """
    all_faculty: list[dict] = []
    for uni, data in results:
        for f in data.get("faculty", []):
            if isinstance(f, dict):
                all_faculty.append({"university": uni["university"], **f})

    combined = {
        "generated_date": time.strftime("%Y-%m-%d"),
        "model": model,
        "total_universities": len(results),
        "total_faculty": len(all_faculty),
        "faculty": all_faculty,
    }
    out_path.write_text(json.dumps(combined, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info(
        f"Wrote combined JSON ({len(all_faculty)} faculty, {len(results)} universities): {out_path}"
    )
    return len(all_faculty)


def discover_records(out_dir: Path) -> list[tuple[dict, dict]]:
    """
    Scan out_dir for every <folder>/faculty.json and load it. Returns a list of
    (uni_meta, data) pairs sorted by folder name, where uni_meta carries at least
    "university" (taken from the JSON's own field, folder name as fallback). This
    makes the global files reflect ALL folders on disk, independent of any uni-list.
    """
    records: list[tuple[dict, dict]] = []
    if not out_dir.is_dir():
        return records
    for d in sorted(out_dir.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir():
            continue
        jp = d / "faculty.json"
        if not jp.exists():
            continue
        data = _try_load_json(jp.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            logger.warning(f"  Skipping {jp} — not a valid JSON object.")
            continue
        uni_meta = {
            "university": data.get("university") or d.name,
            "domain": data.get("domain", ""),
            "address": data.get("address", ""),
        }
        records.append((uni_meta, data))
    return records


def write_summary(records: list[tuple[dict, dict]], out_path: Path) -> Path:
    """
    Write a global summary.txt: overall totals plus a per-university breakdown of how
    many official emails are still "Not found", listing the affected faculty names.
    `records` is a list of (uni_meta, data) pairs (uni_meta has at least "university").
    """
    def is_missing(e) -> bool:
        return str(e or "").strip().lower() in ("", "not found", "n/a", "none")

    per_uni: list[tuple[str, int, list[str]]] = []  # (name, total, missing_names)
    total_fac = total_missing = 0
    for uni, data in records:
        fac = data.get("faculty", []) if isinstance(data, dict) else []
        names = [
            str(f.get("full_name", "?")) for f in fac
            if isinstance(f, dict) and is_missing(f.get("official_email", ""))
        ]
        per_uni.append((uni.get("university", "?"), len(fac), names))
        total_fac += len(fac)
        total_missing += len(names)

    found = total_fac - total_missing
    pct = (100.0 * total_missing / total_fac) if total_fac else 0.0

    lines = [
        "=" * 70,
        "FACULTY EMAIL SUMMARY",
        f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 70,
        "",
        f"Universities:      {len(records)}",
        f"Total faculty:     {total_fac}",
        f"Emails found:      {found}",
        f"Emails NOT found:  {total_missing}  ({pct:.1f}%)",
        "",
        "-" * 70,
        "MISSING EMAILS BY UNIVERSITY (faculty whose official email is 'Not found')",
        "-" * 70,
    ]
    for name, total, names in per_uni:
        lines.append("")
        lines.append(f"{name} — {len(names)} of {total} missing")
        lines += [f"  - {n}" for n in names] if names else ["  (all emails found)"]
    lines += ["", "=" * 70]

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info(f"Wrote summary: {out_path}  ({total_missing} of {total_fac} emails missing)")
    return out_path


def rebuild_global_files(out_dir: Path, model: str) -> int:
    """
    Rebuild the global combined JSON and summary.txt from ALL <folder>/faculty.json
    files currently under out_dir. Returns the number of universities found.
    """
    records = discover_records(out_dir)
    if not records:
        logger.error(f"No <folder>/faculty.json found under {out_dir}.")
        return 0
    write_combined_json(records, out_dir / COMBINED_JSON_NAME, model)
    write_summary(records, out_dir / "summary.txt")
    logger.info(f"Rebuilt global files from {len(records)} folder(s) on disk.")
    return len(records)


# ════════════════════════════════════════════════════════════════════════════════
# Main
# ════════════════════════════════════════════════════════════════════════════════

def filter_unis(unis: list[dict], only: list[str]) -> list[dict]:
    """Keep universities whose short name / domain / name matches any --only term."""
    if not only:
        return unis
    terms = [t.lower() for t in only]
    kept = []
    for u in unis:
        hay = f"{u['university']} {u['domain']} {u['short']}".lower()
        if any(t in hay for t in terms):
            kept.append(u)
    return kept


def _email_stats(data: dict) -> tuple[int, int, int]:
    """(faculty_count, emails_found, emails_missing) for a per-university data dict."""
    fac = data.get("faculty", []) if isinstance(data, dict) else []
    missing = sum(
        1 for f in fac
        if isinstance(f, dict)
        and str(f.get("official_email", "")).strip().lower() in ("", "not found", "n/a", "none")
    )
    return len(fac), len(fac) - missing, missing


def process_university(uni: dict, idx: int, total: int, out_dir: Path, template: str,
                       rotator: ApiKeyRotator, model: str, args) -> tuple[str, dict | None]:
    """
    Run (or resume) one university. Returns (status, data) where status is
    'ok' / 'skip' / 'fail' and data is the per-university JSON dict (or None).
    """
    slug = slugify(uni["university"])
    uni_dir = out_dir / slug                 # one folder per university
    json_path = uni_dir / "faculty.json"
    report_path = uni_dir / "report.md"
    prompt_path = uni_dir / "prompt.txt"

    logger.info(f"[{idx}/{total}] {uni['university']}  ({uni['domain']})")

    # Resume: skip universities already done unless --overwrite.
    if json_path.exists() and json_path.stat().st_size > 0 and not args.overwrite:
        existing = _try_load_json(json_path.read_text(encoding="utf-8"))
        if existing is not None:
            logger.info(f"  [skip] {json_path} already exists (use --overwrite to redo).")
            return "skip", existing if isinstance(existing, dict) else {"faculty": existing}
        logger.warning(f"  {json_path.name} exists but is not valid JSON; regenerating.")

    uni_dir.mkdir(parents=True, exist_ok=True)
    filled = fill_prompt(template, uni)
    prompt_path.write_text(filled, encoding="utf-8")

    report_text = run_deep_research(filled, rotator, model, args.poll_interval, args.poll_timeout)
    if not report_text:
        logger.error(f"  No report produced for {uni['university']}.")
        return "fail", None

    report_path.write_text(report_text, encoding="utf-8")
    logger.info(f"  Saved full report: {report_path}")

    # Deep Research can't emit guaranteed JSON, so parse its text first; only on
    # failure fall back to the response_schema repair pass.
    data = extract_json(report_text)
    if data is None and not args.no_json_repair:
        logger.warning(
            "  Agent output did not parse as JSON; running structured-output "
            f"repair pass (response_schema, model={args.json_repair_model})..."
        )
        data = repair_to_json(report_text, rotator, args.json_repair_model)

    if data is not None:
        norm = normalize_university_json(data, uni, model)
        json_path.write_text(json.dumps(norm, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        logger.info(f"  Saved JSON ({norm['faculty_count']} faculty): {json_path}")
        return "ok", norm

    logger.warning(f"  Could not obtain valid JSON for {uni['university']}; see {report_path}.")
    return "fail", None


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Run Gemini Deep Research faculty search per university.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("--region", default=DEFAULT_REGION, choices=available_regions(),
                    help="Which folder under regions/ to use.")
    ap.add_argument("--prompt-file", default=None, help="Override the region's prompt.md.")
    ap.add_argument("--uni-list", default=None, help="Override the region's universities.md.")
    ap.add_argument("--output-dir", default=None, help="Override the output folder (output/<region>/).")
    ap.add_argument("--api-keys-file", default=None, help=f"API keys file (default: {API_KEYS_FILE} or env vars).")
    ap.add_argument("--model", default=DEEP_RESEARCH_MODEL, help="Deep research model id.")
    ap.add_argument("--speed", action="store_true",
                    help=f"Use the faster variant ({DEEP_RESEARCH_MODEL_FAST}) instead of max.")
    ap.add_argument("--only", action="append", default=[],
                    help="Only process universities matching this term (short name / domain / name). Repeatable.")
    ap.add_argument("--poll-interval", type=int, default=POLL_INTERVAL, help="Seconds between status polls.")
    ap.add_argument("--poll-timeout", type=int, default=POLL_TIMEOUT, help="Max seconds to wait per university.")
    ap.add_argument("--overwrite", action="store_true", help="Re-run even if an output JSON already exists.")
    ap.add_argument("--json-repair-model", default=JSON_REPAIR_MODEL,
                    help="Model for the JSON-repair pass (used only if the agent's JSON won't parse).")
    ap.add_argument("--no-json-repair", action="store_true",
                    help="Disable the generate_content JSON-repair fallback (keep only the raw report).")
    ap.add_argument("--rebuild", action="store_true",
                    help="Rebuild the global combined JSON + summary.txt from existing folders, then exit (no API).")
    ap.add_argument("--dry-run", action="store_true",
                    help="Write the filled prompt(s) only; make no API calls.")
    ap.add_argument("--verbose", action="store_true", help="Debug-level logging.")
    args = ap.parse_args(argv)
    args.region_cfg = load_region(args.region)
    args.prompt_file = args.prompt_file or args.region_cfg["prompt_file"]
    args.uni_list = args.uni_list or args.region_cfg["uni_list"]
    args.output_dir = args.output_dir or args.region_cfg["output_dir"]
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    setup_logging(args.verbose)

    model = DEEP_RESEARCH_MODEL_FAST if args.speed else args.model

    # --- Rebuild-only: regenerate the global files (combined JSON + summary.txt)
    # from the faculty.json files already on disk, then exit. No template/keys/API. ---
    if args.rebuild:
        n = rebuild_global_files(Path(args.output_dir), model)
        return 0 if n else 2

    # Load inputs.
    template_path = Path(args.prompt_file)
    if not template_path.exists():
        logger.error(f"Prompt template not found: {args.prompt_file}")
        return 2
    template = template_path.read_text(encoding="utf-8")

    unis = parse_uni_list(args.uni_list, args.region_cfg)
    unis = filter_unis(unis, args.only)
    if not unis:
        logger.error("No universities to process (check --uni-list / --only).")
        return 2

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Universities to process: {', '.join(u['short'] or u['university'] for u in unis)}")
    logger.info(f"Model: {model}")
    logger.info(f"Tools: {[t['type'] for t in DEEP_RESEARCH_TOOLS]}")

    # --- Dry run: just emit the filled prompts, no API needed. ---
    if args.dry_run:
        for uni in unis:
            uni_dir = out_dir / slugify(uni["university"])
            uni_dir.mkdir(parents=True, exist_ok=True)
            filled = fill_prompt(template, uni)
            ppath = uni_dir / "prompt.txt"
            ppath.write_text(filled, encoding="utf-8")
            logger.info(f"[dry-run] Wrote filled prompt: {ppath} ({len(filled)} chars)")
        logger.info("Dry run complete — no API calls were made.")
        return 0

    # --- Real run: build the key rotator (identical key management). ---
    try:
        rotator = ApiKeyRotator(keys_file=args.api_keys_file)
    except ValueError as e:
        logger.error(str(e))
        return 2

    succeeded, failed, skipped = 0, 0, 0

    # Progress bar over universities. The tqdm-aware log handler routes log lines
    # above the bar, so per-university summaries and the bar coexist cleanly.
    bar = tqdm(total=len(unis), desc="Universities", unit="uni")
    try:
        for idx, uni in enumerate(unis, 1):
            bar.set_postfix_str(f"→ {uni['short'] or uni['university']}")
            logger.info("=" * 70)

            status, data = process_university(
                uni, idx, len(unis), out_dir, template, rotator, model, args
            )
            if status == "ok":
                succeeded += 1
            elif status == "skip":
                skipped += 1
            else:
                failed += 1

            # Per-university summary (printed after each university finishes).
            if data is not None:
                cnt, found, miss = _email_stats(data)
                logger.info(
                    f"[summary {idx}/{len(unis)}] {uni['university']}: "
                    f"{cnt} faculty | {found} email(s) found, {miss} missing | {status.upper()}"
                )
            else:
                logger.info(f"[summary {idx}/{len(unis)}] {uni['university']}: FAILED — no JSON produced")

            bar.update(1)
            bar.set_postfix_str(f"{len(unis) - idx} remaining")
    finally:
        bar.close()

    # Rebuild the global files (combined JSON + summary.txt) from ALL folders on
    # disk, so they always reflect every university present (regardless of --only).
    rebuild_global_files(out_dir, model)

    # Key status report (same artifact the pipeline produces) — global.
    rotator.save_key_status_report(out_dir / "api_key_status.txt")

    logger.info("=" * 70)
    logger.info(f"DONE. succeeded={succeeded} failed={failed} skipped={skipped}")
    logger.info(f"Output directory: {out_dir.resolve()}")
    logger.info("=" * 70)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
