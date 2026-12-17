#!/usr/bin/env python3
"""
Check that the Prompt Builder page gives the same prompts as the pipeline.

Builds every ready-made field for every country (first and last university in each list)
with pipeline/prompts.py and with docs/prompt.js, then compares the text. Needs Node.js.

Usage (from the repository root):
    python scripts/check_prompts.py
"""
from __future__ import annotations

import json
import subprocess
import time

from hublib import COUNTRIES, ROOT, prompts

NODE = """
const kit = require(process.argv[1]), data = require(process.argv[2]);
const jobs = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(jobs.map(job => kit.plain(kit.build(data, job)))));
"""
# An awkward field: no optional lists, and characters that are special in replacements.
ODD = {"name": " C++ & $& \\1 \"quotes\" ", "topics": ["R&D: $1 and \\g<0>"], "keywords": [f"kéyword {n}" for n in range(1, 13)], "slug": "odd"}


def main() -> int:
    jobs, expected, today = [], [], time.strftime("%Y-%m-%d")
    fields = [prompts.load_field(name) for name in prompts.available_fields()] + [ODD]
    for region in COUNTRIES:
        for field in fields:
            cfg = prompts.load_region(region, field)
            unis = prompts.parse_uni_list(cfg["uni_list"], cfg)
            template = prompts.apply_field(cfg["prompt_file"].read_text(encoding="utf-8"), field)
            for uni in (unis[0], unis[-1]):
                jobs.append({"region": region, "field": field, "uni": uni, "date": today})
                expected.append(prompts.fill_prompt(template, uni))
    run = subprocess.run(["node", "-e", NODE, str(ROOT / "docs/prompt.js"), str(ROOT / "docs/prompts.json")],
                         input=json.dumps(jobs), capture_output=True, text=True, encoding="utf-8", check=True)
    results = json.loads(run.stdout)
    wrong = [f"{j['region']} / {j['field']['slug']} / {j['uni']['short']}" for j, a, b in zip(jobs, expected, results, strict=True) if a != b]
    leftovers = [f"{j['region']} / {j['field']['slug']}" for j, a in zip(jobs, expected) if "<!-- " in a or "{{" in a]
    for line in wrong:
        print("different:", line)
    for line in leftovers:
        print("marker left in the prompt:", line)
    print(f"{len(jobs)} prompts compared, {len(wrong)} different, {len(leftovers)} with leftover markers")
    return 1 if wrong or leftovers else 0


if __name__ == "__main__":
    raise SystemExit(main())
