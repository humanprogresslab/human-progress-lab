# Finding of the day

Each finding is one JSON file named `YYYY-MM-DD.json` in this directory.
The date in the filename must match the `date` field.

The homepage shows the newest finding whose date is today or earlier in
America/Buenos_Aires. If today has no file, the most recent earlier finding
is shown. Files are the source of truth: on startup, rows whose files are
missing or invalid are removed. If this directory has no valid files, the
homepage block is hidden and finding redirects return 404.

Ship content in small follow-up pull requests. Do not add extra fields.

## Fields

All fields are required strings.

| Field | Rules |
|---|---|
| `headline` | Plain language, at most 120 characters, one line |
| `context` | One sentence |
| `caveat` | Required, non-empty, always shown |
| `source_name` | Publication or organization name |
| `source_url` | `http://` or `https://` URL, or a DOI (`10.xxxx/...`). DOIs, including `http://doi.org/...` and `http://dx.doi.org/...`, are rendered as `https://doi.org/...` |
| `date` | `YYYY-MM-DD` |
| `problem_slug` | Catalog slug. The problem link is hidden when the slug is unknown |

## Example

```json
{
  "headline": "A short plain-language result",
  "context": "One sentence that says what changed and why it matters.",
  "caveat": "This result is from one study and may not hold everywhere.",
  "source_name": "Example Journal",
  "source_url": "https://example.org/paper",
  "date": "2026-12-30",
  "problem_slug": "antimicrobial-resistance"
}
```

Invalid files are skipped at startup and a warning is logged. Tests reject
any committed file that does not match this format.
