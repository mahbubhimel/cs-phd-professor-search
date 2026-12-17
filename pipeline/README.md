# Pipeline guide

This folder holds the code that collected the data. Run every command from the **repository root**, not from this folder.

- [Set up](#set-up)
- [Run a search](#run-a-search)
- [Publish the results in the hub](#publish-the-results-in-the-hub)
- [Add a country](#add-a-country)
- [Search a different field](#search-a-different-field)
- [Script reference](#script-reference)
- [Common problems](#common-problems)

## Set up

You need Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Get a key from [Google AI Studio](https://aistudio.google.com/apikey), then use **one** of these:

```bash
export GEMINI_API_KEY="your-key"   # Windows: set GEMINI_API_KEY=your-key
```

or put the key in a file called `all_api.txt` in the repository root. Git ignores that file. Never paste a key into a script or commit one. If a key ever leaks, delete it in AI Studio straight away.

## Run a search

**1. Preview for free.** This writes the exact prompt and makes no API call.

```bash
python pipeline/faculty_deep_research.py --region usa --only buffalo.edu --dry-run
```

Read it in `output/usa/University_at_Buffalo_SUNY/prompt.txt`.

**2. Run one university.** `--only` matches the short name, domain or full name, and you can repeat it.

```bash
python pipeline/faculty_deep_research.py --region usa --only buffalo.edu
```

Deep Research is a paid API and one university can take many minutes (the script waits up to 90). Check the cost in your Google account before you run a whole country.

**3. Run the whole region.** If it stops, run the same command again. Finished universities are skipped.

```bash
python pipeline/faculty_deep_research.py --region usa
```

**4. Fill in missing emails.**

```bash
python pipeline/check_missing_emails.py --region usa             # who has no email?
python pipeline/missing_email_search.py --region usa --dry-run   # how many calls would it take?
python pipeline/missing_email_search.py --region usa             # one call per university
python pipeline/missing_email_search.py --region usa --per-faculty   # one call per person still missing
```

Results go to `output/<region>/`, which Git ignores. Open `professors.csv` there in Excel or Google Sheets.

## Publish the results in the hub

```bash
python scripts/import_results.py --region usa    # clean the results and copy them to professors/
python scripts/build_hub.py                      # rebuild pages, CSV files, search data and README
python scripts/validate.py                       # check the data, and check that no key slipped in
```

This is for the default field. The hub lists professors in NLP and AI, so keep results for other fields in their own `professors.csv`.

`import_results.py` replaces the `faculty.json` of every university it finds in the output folder, so any manual correction to those universities is lost. Check `git diff` before you commit.

## Add a country

1. Copy the closest region:

   ```bash
   cp -r pipeline/regions/canada pipeline/regions/germany
   ```

2. Edit the three files in the new folder:

   | File | What to change |
   |---|---|
   | `universities.md` | One table row per university: name, address, web domain, short name |
   | `prompt.md` | Admission dates, funding agencies, academic titles and department names for that country |
   | `region.json` | See below |

   ```json
   {
     "name": "Germany",
     "institutes": { "example.de": "Name of that university's AI institute" },
     "institute_hint": "\"{university} AI research institute\" OR \"{short} NLP group\" (search for it)",
     "affiliate_domains": { "example.de": ["partner-institute.de"] },
     "email_extra_rules": ["Optional extra rule for the email search."]
   }
   ```

3. Add one line to `COUNTRIES` in [`scripts/hublib.py`](../scripts/hublib.py), for example `"germany": ("Germany", "🇩🇪"),`.
4. Test with `--dry-run`, then with one university.

In `prompt.md`, keep the tokens in square brackets, such as `[TARGET_UNIVERSITY]` and `[CURRENT_DATE]`. The script fills them in. Keep the `<!-- field:… -->` markers, so that `--field` works for the new country. Keep the OUTPUT FORMAT section too, because the code reads that JSON.

## Search a different field

You do not need to edit a prompt. Add `--field` to the command:

```bash
python pipeline/faculty_deep_research.py --region usa --field robotics --only mit.edu --dry-run
```

Ready-made fields are the files in [`fields/`](fields): `computer-vision`, `robotics`, `cybersecurity`, `human-computer-interaction`, `systems-and-networking`, `software-engineering`, `databases-and-data-mining`, `theory-and-algorithms`, `bioinformatics` and `materials-science`. Without `--field`, the search is for NLP, LLMs and vision-language (`nlp-llm-vlm`).

**To make your own field**, use the [Prompt Builder](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html) (choose "Python code", then "Download field file"), or write the file by hand:

```json
{
  "name": "Quantum computing",
  "topics": ["Quantum algorithms and complexity", "Quantum error correction"],
  "keywords": ["quantum computing", "quantum algorithms", "qubits"],
  "departments": ["Computer Science", "Physics"],
  "top_venues": ["PRX Quantum", "QIP"],
  "good_venues": ["Quantum"]
}
```

```bash
python pipeline/faculty_deep_research.py --region usa --field quantum-computing.json --only mit.edu
```

| Key | What it does | Required |
|---|---|:-:|
| `name` | The field's name, used all through the prompt | Yes |
| `topics` | Decides who counts as a match | Yes |
| `keywords` | Used to check each person. The first 10 are also search phrases, so put the best ones first | Yes |
| `departments` | Where to look. Default: computer science, electrical engineering and information departments | No |
| `top_venues`, `good_venues` | Conferences and journals for the A and B labels. Default: the agent works them out | No |

Results for another field go to their own folder, for example `output/usa-robotics/`, so they never mix with the NLP results. Pass the same `--field` to `check_missing_emails.py`, `missing_email_search.py` and `build_contacts.py`.

**How it works.** In each `regions/<country>/prompt.md`, the parts that depend on the field sit between markers such as `<!-- field:keywords -->` and `<!-- /field:keywords -->`. For another field, [`prompts.py`](prompts.py) replaces them with the matching block from [`fields/_template.md`](fields/_template.md). Everything specific to the country stays the same.

## Script reference

| Script | What it does | Uses the API |
|---|---|:-:|
| `pipeline/faculty_deep_research.py` | Finds professors, one university at a time | Yes |
| `pipeline/missing_email_search.py` | Looks again for emails that were not found | Yes |
| `pipeline/cs_ranking_deep_research.py` | Collects US News, THE and CSRankings positions | Yes |
| `pipeline/check_missing_emails.py` | Lists people without an email | No |
| `pipeline/build_contacts.py` | Writes a short list: university, last name, email | No |
| `scripts/import_results.py` | Cleans results and copies them into `professors/` | No |
| `scripts/build_hub.py` | Rebuilds every page from the data | No |
| `scripts/validate.py` | Checks the data and the field files, and looks for leaked keys | No |
| `scripts/check_prompts.py` | Checks that the Prompt Builder page and the code give the same prompts. Needs Node.js | No |

Useful options for `faculty_deep_research.py`:

| Option | Meaning |
|---|---|
| `--region NAME` | Folder under `pipeline/regions/` (default `usa`) |
| `--field NAME` | A name from `pipeline/fields/`, or the path to your own `.json` file |
| `--only TEXT` | Only matching universities; can be repeated |
| `--dry-run` | Write prompts only, no API call |
| `--speed` | Use the faster, less thorough agent |
| `--overwrite` | Search again even if results exist |
| `--rebuild` | Rebuild the combined file from existing results, no API call |

Run any script with `--help` for the full list.

## Common problems

| You see | Try this |
|---|---|
| `Field not found` | Check the name against `pipeline/fields/`. For your own file, include `.json` and run the command from the folder that holds it |
| `No API keys found` | Set `GEMINI_API_KEY` in the same terminal window, or create `all_api.txt` in the folder you run from |
| `No universities to process` | `--only` matched nothing. Check the spelling in `universities.md` |
| 429 or quota errors | Your plan's limit is used up. Wait, or check billing in Google AI Studio |
| Model not found | The Deep Research models are previews and their names change. Find the current name in the [Gemini docs](https://ai.google.dev/gemini-api/docs/deep-research) and pass it with `--model` |
| `Could not obtain valid JSON` | Open `report.md` in that university's output folder, then run again with `--overwrite` |
