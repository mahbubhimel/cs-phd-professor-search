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

## Add a university or country

Follow the [pipeline guide](pipeline/README.md), then include the new `professors/` folder in your pull request.

## Check your change

```bash
python scripts/build_hub.py
python scripts/validate.py
```

Both use only the Python standard library.

## Never commit

API keys, `.env` files, `all_api.txt`, or anything that is not public information about a person's academic work.
