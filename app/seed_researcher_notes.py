"""Verified Existing Work notes added after the accepted catalog seed.

Live databases already carry earlier one-time seed markers, so these notes are
inserted by ``db.seed_researcher_existing_work`` with their own marker. Each
note is matched by problem slug and skipped when the same title or source URL
is already present, so curator edits are never overwritten.
"""
from __future__ import annotations

RESEARCHER_NOTES_SEED_KEY = "seed_researcher_existing_work_v1"

HOUSING_SLUG = "building-affordable-housing-faster-and-at-lower-cost"
AMR_SLUG = "antimicrobial-resistance"

PLESS_NOTE_TITLE = (
    "Affordable and Scalable Modular Multifamily Housing: A Case Study on Cost, "
    "Construction Time Savings, and Waste Reduction in California"
)
PLESS_NOTE_AUTHORS = (
    "Thibault Marzullo, Shanti Pless, Nick Cindrick, Landan Taylor, "
    "Nick Caton, Aman Patel, Isabella Hess"
)
PLESS_NOTE_URL = (
    "https://www.aceee.org/proceedings/"
    "affordable-and-scalable-modular-multifamily-housing-a-case-study-on-cost-"
    "construction-time-savings-and-waste-reduction-in-california/"
)
PLESS_NOTE_CONTENT_V1 = (
    "Marzullo, Pless, Cindrick, Taylor, Caton, Patel, and Hess, in the 2026 "
    "ACEEE Summer Study on Energy Efficiency in Buildings, compare a 195-unit "
    "stick-built project with a 66-unit modular project in Los Angeles. They "
    "find that modular construction reduced project timelines by 48% and "
    "materials waste by an average of 46%."
)
PLESS_NOTE_CONTENT = (
    "Marzullo, Pless, Cindrick, Taylor, Caton, Patel, and Hess, in the 2026 "
    "ACEEE Summer Study on Energy Efficiency in Buildings, compare a 195-unit "
    "stick-built project with a 66-unit modular project built by the same Los "
    "Angeles developer. The modular project took 48% less time and generated "
    "an average of 46% less materials waste than the conventional project, but "
    "cost about 20% more per square foot (about $818/ft² versus $678/ft²)."
)

OUTTERSON_NOTE_TITLE = (
    "Estimating The Appropriate Size Of Global Pull Incentives For "
    "Antibacterial Medicines"
)
OUTTERSON_NOTE_AUTHORS = "Kevin Outterson"
OUTTERSON_NOTE_URL = "https://doi.org/10.1377/hlthaff.2021.00688"
OUTTERSON_NOTE_CONTENT = (
    "Outterson, in Health Affairs (2021), models the global pull incentives "
    "needed for a functional antibacterial market, including subscriptions and "
    "market-entry rewards. The paper finds that push funding should continue "
    "and that governments also need pull incentives worth several billion "
    "dollars for a highly innovative antibacterial."
)

RESEARCHER_EXISTING_WORK_NOTES = [
    {
        "slug": HOUSING_SLUG,
        "title": PLESS_NOTE_TITLE,
        "note_type": "Existing Work",
        "content": PLESS_NOTE_CONTENT,
        "source_url": PLESS_NOTE_URL,
        "author": PLESS_NOTE_AUTHORS,
        "year": 2026,
        "venue": "ACEEE 2026 Summer Study on Energy Efficiency in Buildings",
    },
    {
        "slug": AMR_SLUG,
        "title": OUTTERSON_NOTE_TITLE,
        "note_type": "Existing Work",
        "content": OUTTERSON_NOTE_CONTENT,
        "source_url": OUTTERSON_NOTE_URL,
        "author": OUTTERSON_NOTE_AUTHORS,
        "year": 2021,
        "venue": "Health Affairs",
        "doi": "10.1377/hlthaff.2021.00688",
    },
]
