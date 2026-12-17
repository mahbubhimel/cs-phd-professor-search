"""
Build the prompt for one country, one university and one research field.
Standard library only.

A field is a small JSON file in pipeline/fields/. Only "name", "topics" and "keywords"
are required:

  {
    "name": "Robotics",
    "topics": ["Robot learning: ...", "Manipulation: ..."],
    "keywords": ["robotics", "robot learning", "SLAM"],
    "departments": ["Computer Science", "Mechanical Engineering"],
    "top_venues": ["ICRA", "RSS"],
    "good_venues": ["IEEE RA-L"]
  }

To make your own, copy one of those files, change it, and pass its path with --field.

regions/<country>/prompt.md marks the parts that depend on the field, like this:

  <!-- field:keywords -->
  ...
  <!-- /field:keywords -->

With the default field the text between the markers is used as it is. With any other field
it is replaced by the block of the same name in fields/_template.md.

docs/prompt.js does the same job in the browser. If you change the rules here, change them
there too: scripts/check_prompts.py compares the two.
"""
from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
REGIONS_DIR = PIPELINE_DIR / "regions"          # One folder per country
FIELDS_DIR = PIPELINE_DIR / "fields"
DEFAULT_REGION = "usa"
OUTPUT_ROOT = PIPELINE_DIR.parent / "output"    # Results go to output/<region>/ (git-ignored)
DEFAULT_FIELD = "nlp-llm-vlm"
MAX_SEARCHES = 10      # at most this many keywords become search queries
INSTITUTE_HINT = '"{university} {field} research institute" OR "{short} {field} group" (search for it)'

logger = logging.getLogger("faculty_deep_research")

DEFAULTS = {
    "departments": ["Computer Science / Computing / Software Engineering", "Electrical & Computer Engineering",
                    "Information / Information Science / Information Systems"],
    "top_venues": ["the most selective peer-reviewed conferences and journals in this field (identify them first)"],
    "good_venues": ["other well-regarded peer-reviewed venues in this field"],
}
BLOCK_RE = re.compile(r"<!-- field:(\w+) -->\n(.*?)<!-- /field:\1 -->\n?", re.S)
MARKER_RE = re.compile(r"<!-- /?field:\w+ -->\n?")


def available_fields() -> list[str]:
    return sorted(p.stem for p in FIELDS_DIR.glob("*.json"))


def load_field(name: str) -> dict:
    """`name` is a file in pipeline/fields/ (without .json) or a path to your own file."""
    path = Path(name) if name.endswith(".json") else FIELDS_DIR / f"{name}.json"
    if not path.exists():
        raise ValueError(f"Field not found: {name}. Ready-made fields: {', '.join(available_fields())}. "
                         "To use your own, pass the path to a .json file.")
    try:
        field = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"{path} is not valid JSON: {e}") from e
    problems = check_field(field)
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    # Only the file that ships with the prompts is the default. An edited copy is a new field.
    return {**field, "slug": path.stem, "default": path.resolve() == (FIELDS_DIR / f"{DEFAULT_FIELD}.json").resolve()}


def check_field(field) -> list[str]:
    if not isinstance(field, dict):
        return ["the file must contain one JSON object"]
    problems = []
    if not isinstance(field.get("name"), str) or not field["name"].strip():
        problems.append('"name" must be text')
    if re.search(r"[{}]", json.dumps(list(field.values()), ensure_ascii=False)):
        problems.append("curly brackets are not allowed")
    for key in ("topics", "keywords", *DEFAULTS):
        value = field.get(key, [])
        if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
            problems.append(f'"{key}" must be a list of text')
        elif key in ("topics", "keywords") and not value:
            problems.append(f'"{key}" needs at least one entry')
    return problems


def is_default(field: dict | None) -> bool:
    return not field or bool(field.get("default"))


def field_folder(region: str, field: dict | None) -> str:
    """Results for another field get their own folder: output/usa-robotics/"""
    return region if is_default(field) else f"{region}-{field['slug']}"


def blocks(text: str) -> dict[str, str]:
    return {m.group(1): m.group(2) for m in BLOCK_RE.finditer(text)}


def fill_block(block: str, field: dict) -> str:
    lists = {"topics": field["topics"], "keywords": field["keywords"], "searches": field["keywords"][:MAX_SEARCHES],
             **{key: field.get(key) or default for key, default in DEFAULTS.items()}}
    lines = []
    for line in block.split("\n"):
        line = line.replace("{{name}}", field["name"].strip())
        for key, items in lists.items():
            line = line.replace("{{%s}}" % key, ", ".join(items))
        repeat = re.search(r"\{\{(\w+)\*\}\}", line)
        if repeat:
            lines += [line.replace("{{n}}", str(n)).replace(repeat.group(0), item) for n, item in enumerate(lists[repeat.group(1)], 1)]
        else:
            lines.append(line)
    return "\n".join(lines)


def apply_field(prompt: str, field: dict | None) -> str:
    """Return the prompt with its field blocks filled in and the markers removed."""
    if not is_default(field):
        for name, block in blocks((FIELDS_DIR / "_template.md").read_text(encoding="utf-8")).items():
            filled = fill_block(block, field)
            prompt = re.sub(rf"<!-- field:{name} -->\n.*?<!-- /field:{name} -->\n?", lambda _: filled, prompt, flags=re.S)
    return MARKER_RE.sub("", prompt)


def available_regions() -> list[str]:
    return sorted(p.parent.name for p in REGIONS_DIR.glob("*/region.json"))


def load_region(name: str, field: dict | None = None) -> dict:
    """Read regions/<name>/region.json and add the paths that belong to it."""
    folder = REGIONS_DIR / name
    cfg = json.loads((folder / "region.json").read_text(encoding="utf-8"))
    cfg["prompt_file"] = folder / "prompt.md"
    cfg["uni_list"] = folder / "universities.md"
    cfg["output_dir"] = OUTPUT_ROOT / field_folder(name, field)
    if not is_default(field):
        # The listed institutes are AI institutes, so let the agent find the right one.
        cfg["institutes"] = {}
        cfg["institute_hint"] = INSTITUTE_HINT.replace("{field}", field["name"].strip())
    return cfg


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
