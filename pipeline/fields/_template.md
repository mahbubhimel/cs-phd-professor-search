How this works: each block below replaces the block with the same name in
regions/<country>/prompt.md when you search a field other than the default.

  {{name}}       the field's name
  {{keywords}}   the whole list, separated by commas
  {{keywords*}}  repeats the line once for every item
  {{n}}          the item's number, on a repeated line

The "chat" block replaces "output" when the prompt is meant for a chat assistant.

<!-- field:note -->

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
THIS SEARCH IS FOR ONE FIELD: {{name}}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

The target areas, keywords, departments and venues below are set for {{name}}.
Some country notes in this prompt were first written for computer science and AI, so:

- Where a step says "CS-side" or "CS-adjacent", read it as the eligible departments listed below.
- Where it says "AI / NLP / ML institute", look for the university's main institute, centre or
  lab in {{name}}.
- Use AI-specific institutes, funders, directories and rankings only if they matter for {{name}}.
- If {{name}} is not a computer science field, look up its real PhD deadlines, funders and
  rankings instead of assuming the computer science ones.
<!-- /field:note -->

<!-- field:cite -->
Faculty who merely _cite_ {{name}} work in passing, or whose only relevant work predates 2018 with no recent activity, should be flagged (not excluded) and noted as "Legacy/borderline — verify manually."
<!-- /field:cite -->

<!-- field:era -->
- 2023–present = strongest signal of an active agenda in {{name}}.
<!-- /field:era -->

<!-- field:dept_rule -->
**Only include faculty whose PRIMARY appointment is in one of the eligible departments below.**
<!-- /field:dept_rule -->

<!-- field:departments -->
ELIGIBLE departments (under whatever name this university uses):

- {{departments*}}
- Any named institute or research center in {{name}} that grants faculty appointments

INELIGIBLE: every other department, unless the person holds a JOINT appointment with an eligible one.

> If a faculty member holds a JOINT appointment, INCLUDE them and note both departments.
> If someone clearly leads research in {{name}} from a department that is not listed, retain
> them with the flag "Dept outside list — check manually".
<!-- /field:departments -->

<!-- field:areas -->
{{n}}. {{topics*}}

A person qualifies if their own research clearly falls in at least one of these areas.
<!-- /field:areas -->

<!-- field:route1 -->
Specifically target: {{departments}}, and any named institutes or centers in {{name}}.
<!-- /field:route1 -->

<!-- field:site -->
site:[UNIVERSITY_DOMAIN] professor "{{name}}"
site:[UNIVERSITY_DOMAIN] "{{searches*}}"
<!-- /field:site -->

<!-- field:scholar -->
"[TARGET_UNIVERSITY]" "{{searches*}}"
<!-- /field:scholar -->

<!-- field:indexes -->
affiliation:"[TARGET_UNIVERSITY]" with topic filters for {{searches}}
<!-- /field:indexes -->

<!-- field:groups -->
Search for named research groups, labs, or centers in {{name}} at [TARGET_UNIVERSITY].
Search patterns to use:
"[UNIVERSITY_SHORT_NAME] {{name}} research group"
"[UNIVERSITY_SHORT_NAME] {{searches*}} lab"
<!-- /field:groups -->

<!-- field:keywords -->
Keywords to check: {{keywords}}, or any method or term strongly associated with {{name}}.
<!-- /field:keywords -->

<!-- field:applied -->
- RETAIN + FLAG "Borderline — applied domain": {{name}} is a side topic in their work, not the main one
<!-- /field:applied -->

<!-- field:venues -->
── TIER A — Strong (the top venues in this field) ──
{{top_venues}}
→ Label: "Tier A"

── TIER B — Good (other respected venues) ──
{{good_venues}}
→ Label: "Tier B"
<!-- /field:venues -->

<!-- field:order -->
List faculty in PRIORITY order: people whose main research is {{name}} and Tier A profiles
first; applied-domain, borderline, and unverified entries last. Set "rank" to this order. If
you are running low on output budget, emit the highest-priority faculty first rather than
stopping mid-list.
<!-- /field:order -->

<!-- field:reader -->
- Assume the reader is a prospective PhD student in {{name}} — prioritize completeness and accuracy
<!-- /field:reader -->

<!-- field:chat -->
Your reader is a person, so reply in Markdown, not JSON. Use this order:

1. **Summary.** One or two sentences: how many professors you found, and how complete the list is.
2. **Table.** Most relevant people first, with these columns:

   | # | Professor | Department | Research focus | Official email | Website | Google Scholar | PhD openings |

   - Official email: only an address you saw on an official page. Otherwise write "Not found".
   - PhD openings: what their page says, in a few words. Otherwise write "Not found".
3. **Evidence.** For each professor: one or two recent papers (title, venue, year) and links to
   the pages you used.
4. **Check by hand.** Anyone who may be on leave, retired, moving, or not supervising, and any
   detail that only one source supports.
<!-- /field:chat -->
