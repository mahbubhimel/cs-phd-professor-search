# Contributing

Corrections are the most useful contribution. Professors move, retire and change email addresses all the time.

## Fix one entry

1. Open the university's `faculty.json` under `professors/<country>/<university>/`.
2. Change the entry. Add the page you checked to `sources`.
3. Open a pull request.

Please edit only `faculty.json`. The README pages, CSV files, topic pages and search data are rebuilt from it automatically after the merge.

| Field | Allowed values |
|---|---|
| `email` | An address you saw on an official page, or `null`. Never guess one from a name pattern, and never add a personal address such as Gmail |
| `email_status` | `listed`, `double-check`, `withheld` (only a personal address was found) or `missing` |
| `phd_openings` | `signal`, `not-taking` or `unknown` |
| `venue_tier` | `A`, `B`, `C`, a mix such as `A/B`, or `null` |
| `activity` | `active`, `related field`, `earlier work` or `null` |

## Add a research field

A field is one small file that lets anyone search for professors in that area.

1. Build it in the [Prompt Builder](https://mahbubhimel.github.io/cs-phd-professor-search/prompt-builder.html): choose "My own field", fill in the topics, keywords, departments and venues, choose "Python code", then "Download field file".
2. Put the file in `pipeline/fields/`. Its name is what people type after `--field`, so keep it short, for example `quantum-computing.json`.
3. Try it on one university, and say in your pull request how good the results were.

After the merge it appears in the Prompt Builder automatically.

## Add a university or country

Follow the [pipeline guide](pipeline/README.md), then include the new `professors/` folder in your pull request.

## Check your change

```bash
python scripts/build_hub.py
python scripts/validate.py
```

Both use only the Python standard library. If you changed a prompt, `pipeline/prompts.py` or `docs/prompt.js`, also run `python scripts/check_prompts.py`, which needs Node.js.

## Never commit

API keys, `.env` files, `all_api.txt`, or anything that is not public information about a person's academic work.
