# Where AI can help

One JSON file per problem slug, copied from Research. `ledger.yml` is the
claim ledger: each claim lists its source and a passage copied from that
source.

The loader in `app/ai_help.py` reads these files. A section appears on a
problem page only when that slug exists in the catalog. The dementia
screening file is stored here so the section can appear once that page is
seeded. The AI opportunities index lists tasks only for problem pages that
already exist.

Page copy uses whole sentences from these JSON files. Display cuts live in
the loader.
