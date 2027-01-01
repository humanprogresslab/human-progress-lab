"""Accepted research page improvements for five catalog problems.

Runs after the plain-language copy batches so fingerprints match the live
catalog text. A problem description, bottleneck title, or media row is
updated only when the stored text still equals the pre-improvement wording.
``updated_at`` is left unchanged. New notes are inserted only when that
problem does not already have a note with the same source URL. The marker
``page_improvements_research_v1`` makes later startups a no-op.
``page_improvements_research_v2`` then applies the domain-review wording on
databases that already stored the first improvement text.
``page_improvements_research_v3`` then applies the QA wording on databases
that already stored the domain-review text.
``page_improvements_research_v4`` then applies the follow-up malaria and
gloss sentences on databases that already stored the v3 wording.
``page_improvements_malaria_gene_drive_v1`` then inserts eight malaria
gene-drive research notes on databases that already applied the earlier
page-improvement markers. Notes are inserted in reverse display order so
``ORDER BY created_at DESC, id DESC`` shows the field-status note first.
``page_improvements_malaria_gene_drive_date_v1`` then sets those eight
notes' ``created_at`` and ``updated_at`` from each note's own date.

Compatible with SQLite and PostgreSQL.
"""
from __future__ import annotations

import json
from pathlib import Path

PAGE_IMPROVEMENTS_KEY = "page_improvements_research_v1"
PAGE_IMPROVEMENTS_V2_KEY = "page_improvements_research_v2"
PAGE_IMPROVEMENTS_V3_KEY = "page_improvements_research_v3"
PAGE_IMPROVEMENTS_V4_KEY = "page_improvements_research_v4"
MALARIA_GENE_DRIVE_KEY = "page_improvements_malaria_gene_drive_v1"
MALARIA_GENE_DRIVE_DATE_KEY = "page_improvements_malaria_gene_drive_date_v1"
MALARIA_GENE_DRIVE_DEFAULT_DATE = "2027-01-01"

SLUGS = (
    "halting-deforestation-by-protecting-standing-forests",
    "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
    "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",
    "preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills",
    "connecting-new-clean-power-and-storage-to-the-grid-faster",
)

ITEM1_TEXT = (
    "Deforestation in the Brazilian Amazon fell 41.8%, from 5,731 km² in "
    "August 2024–July 2025 to 3,335 km² in August 2025–July 2026, the lowest "
    "level since Brazil's records began in 1988 (INPE, October 2026)."
)
ITEM1_PRELIMINARY_V2 = (
    "The 2025–2026 figure is INPE's preliminary estimate; the consolidated "
    "figure is due in the first half of 2027."
)
ITEM1_PRELIMINARY = (
    "The 2025–2026 figure is INPE's preliminary estimate; the final "
    "figure is due in the first half of 2027."
)
ITEM1_GLOSS_V1 = (
    "INPE is Brazil's National Institute for Space Research (INPE)."
)
ITEM1_GLOSS_V3 = "Brazil's National Institute for Space Research (INPE)."
ITEM1_GLOSS = "INPE is Brazil's National Institute for Space Research."
ITEM1_NOTE_TITLE_V1 = ITEM1_TEXT
ITEM1_NOTE_TITLE_V2 = ITEM1_TEXT + " " + ITEM1_PRELIMINARY_V2
ITEM1_NOTE_CONTENT_V1 = ITEM1_GLOSS_V1 + " Reported in October 2026."
ITEM1_NOTE_CONTENT_V3 = ITEM1_GLOSS_V3 + " Reported in October 2026."
ITEM1_NOTE_CONTENT = ITEM1_GLOSS + " Reported in October 2026."
ITEM1_SOURCE = (
    "https://www.gov.br/inpe/pt-br/assuntos/ultimas-noticias/"
    "brasil-alcanca-menores-taxas-de-desmatamento-da-serie-historica-na-amazonia-e-no-cerrado"
)

ITEM2_TEXT_V2 = (
    "In Ghana, Kenya, and Malawi, introducing the RTS,S malaria vaccine in "
    "2019 was associated with about one in eight deaths averted among young "
    "children eligible for three doses, excluding injury deaths, over a "
    "46-month evaluation (The Lancet, 2026; observational evaluation of a "
    "program with randomly assigned areas)."
)
ITEM2_TEXT_V3 = (
    "In Ghana, Kenya, and Malawi, introducing the RTS,S malaria vaccine in "
    "2019 was associated with about one in eight deaths averted among young "
    "children eligible for three doses, excluding injury deaths, over a "
    "46-month evaluation (The Lancet, 2026; an observational evaluation, "
    "meaning researchers compared areas rather than running a controlled "
    "experiment; the vaccine areas were randomly assigned at program level)."
)
ITEM2_TEXT = (
    "In Ghana, Kenya, and Malawi, introducing the RTS,S malaria vaccine in "
    "2019 was associated with about one in eight deaths averted among young "
    "children eligible for three doses, excluding injury deaths, over a "
    "46-month evaluation (The Lancet, 2026; an observational evaluation of a "
    "cluster-randomised implementation programme. The programme randomly chose "
    "groups of areas to introduce the vaccine in 2019, while other groups "
    "introduced it later; researchers then tracked deaths in both groups.)"
)
ITEM2_DOI = "https://doi.org/10.1016/S0140-6736(26)00248-5"
ITEM2_WHO = (
    "https://www.who.int/news/item/08-05-2026-new-evidence-confirms-malaria-"
    "vaccine-saves-child-lives-and-will-have-high-impact-in-wider-rollout"
)
ITEM2_NOTE_TITLE = (
    "Lancet 2026 evaluation of the RTS,S malaria vaccine in Ghana, Kenya, and Malawi"
)
ITEM2_NOTE_CONTENT_V2 = (
    ITEM2_TEXT_V2
    + " The World Health Organization summarized the findings on 8 May 2026: "
    + ITEM2_WHO
)
ITEM2_NOTE_CONTENT_V3 = (
    ITEM2_TEXT_V3
    + " The World Health Organization summarized the findings on 8 May 2026: "
    + ITEM2_WHO
)
ITEM2_NOTE_CONTENT = (
    ITEM2_TEXT
    + " The World Health Organization summarized the findings on 8 May 2026: "
    + ITEM2_WHO
)

ITEM3_TEXT = (
    "In 2025, less than 1% of the global fiber market came from recycled "
    "textiles. Recycled polyester from plastic bottles accounted for 6.8% of "
    "all fiber produced worldwide (Textile Exchange, September 2026)."
)
ITEM3_BOTTLENECK_V1 = (
    "Old textiles supplied less than 1% of the global fiber market in 2025, "
    "while total fiber production hit a record 139 million tonnes."
)
ITEM3_BOTTLENECK = (
    "Chemical textile recyclers remain stuck between pilot and commercial "
    "scale; recycled textiles supplied less than 1% of the global fiber market "
    "in 2025, while total fiber production hit a record 139 million tonnes "
    "(Textile Exchange, September 2026)."
)
ITEM3_SOURCE = (
    "https://textileexchange.org/app/uploads/2026/09/2026-Materials-Market-Report.pdf"
)
ITEM3_OLD_BOTTLENECK = (
    "Chemical textile recyclers remain stuck between pilot and commercial "
    "scale due to scarce brand purchase commitments, blended cotton-polyester "
    "waste, and immature sorting."
)
ITEM3_PRE_B4_BOTTLENECK = (
    "Chemical textile recyclers remain stuck between pilot and commercial "
    "scale due to scarce binding brand offtake, blended cotton-polyester "
    "waste, and immature sorting."
)
ITEM3_BOTTLENECK_CONTENT = (
    "Industry executives interviewed by C&EN (April 2026) report that despite "
    "millions of euros invested, chemical textile recyclers remain trapped "
    "between pilot and commercial production because apparel brands have been "
    "slow to sign binding purchase commitments, blended fabrics require "
    "separation, and reliable collection, sorting, and feedstock supply chains "
    "are still immature."
)
ITEM3_BOTTLENECK_SOURCE = (
    "https://cen.acs.org/business/start-ups/Textile-recycling-tries-gain-second/104/web/2026/04"
)

ITEM4_OLD_URL = (
    "https://s7d1.scene7.com/is/image/CENODS/Feature--Is-textile-recycling-"
    "having-a-comeback----369349:Widescreen?$responsive$&qlt=90,0&resMode=sharp2"
    "&fmt=webp&op_sharpen=1"
)
ITEM4_OLD_CAPTION = (
    "Editorial illustration contrasting landfilled apparel waste with chemical "
    "textile-to-textile recycling (Mike Reddy / Chemical & Engineering News, April 2026)."
)
ITEM4_NEW_URL = (
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6c/"
    "Afgedankt_textiel_gekleurd_07.07.2014.jpg/"
    "1280px-Afgedankt_textiel_gekleurd_07.07.2014.jpg"
)
ITEM4_FILE_PAGE = (
    "https://commons.wikimedia.org/wiki/File:Afgedankt_textiel_gekleurd_07.07.2014.jpg"
)
ITEM4_LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0"
ITEM4_CAPTION = (
    "Discarded clothing and other textiles, photographed 7 July 2014. "
    "Illustrative image, not a recycling plant. "
    "Title: Afgedankt textiel gekleurd 07.07.2014. Author: Ellen Sillekens. "
    "License: Creative Commons Attribution-ShareAlike 4.0 International "
    "(CC BY-SA 4.0) https://creativecommons.org/licenses/by-sa/4.0 "
    "Source: https://commons.wikimedia.org/wiki/File:Afgedankt_textiel_gekleurd_07.07.2014.jpg "
    "Modifications: none."
)
ITEM4_ALT = "Discarded clothing and other textiles, photographed 7 July 2014."

ITEM5_TEXT = (
    "WHO said on July 25, 2026 that most drowning deaths among children under "
    "5 in Bangladesh occur within 20 metres of the home, mainly in ponds, "
    "ditches, and water containers."
)
ITEM5_SOURCE = (
    "https://www.who.int/bangladesh/news/detail/25-07-2026-unite-to-turn-the-tide-"
    "who-calls-for-stronger-action-to-prevent-drowning-in-bangladesh"
)
ITEM5_NOTE_TITLE = (
    "Bangladesh: most drowning deaths among children under 5 occur within 20 metres of home"
)
ITEM5_NOTE_CONTENT_V2 = (
    ITEM5_TEXT
    + " WHO means the World Health Organization (WHO). This finding is specific to Bangladesh."
)
ITEM5_NOTE_CONTENT_V3 = (
    ITEM5_TEXT
    + " World Health Organization (WHO). This finding is specific to Bangladesh."
)
ITEM5_NOTE_CONTENT = (
    ITEM5_TEXT
    + " WHO is the World Health Organization. This finding is specific to Bangladesh."
)

ITEM6_TEXT = (
    "The IEA said in 2026 that planning, permitting, and completing new grid "
    "infrastructure can take 5 to 15 years, compared with 1 to 5 years for new "
    "solar and wind projects. It estimated that over 2,500 GW of renewable "
    "energy, large electricity-demand, and storage projects worldwide are "
    "stalled in grid connection queues."
)
ITEM6_GLOSS_V2 = (
    "IEA means the International Energy Agency (IEA). GW means gigawatts (GW)."
)
ITEM6_GLOSS_V3 = "International Energy Agency (IEA). Gigawatts (GW)."
ITEM6_GLOSS = "IEA is the International Energy Agency. GW means gigawatts."
ITEM6_BOTTLENECK_V2 = (
    "IEA (2026): building new power grids can take 5–15 years; over 2,500 GW "
    "of projects worldwide are waiting to connect."
)
ITEM6_BOTTLENECK = (
    "International Energy Agency (2026): building new power grids can take "
    "5–15 years; over 2,500 gigawatts of projects worldwide are waiting to connect."
)
ITEM6_SOURCE = "https://www.iea.org/reports/electricity-2026/grids"
ITEM6_OLD_BOTTLENECK = (
    "Over 2,060 GW of generation and storage sit backlogged in U.S. "
    "interconnection queues due to slow transmission studies, upgrade costs, "
    "and speculative filings."
)
ITEM6_BOTTLENECK_CONTENT_V2 = (
    "Berkeley Lab's Queued Up 2026 Edition documents multi-year wait times and "
    "low completion rates as grid operators struggle to process massive queues "
    "and allocate high-voltage network upgrade costs."
)
ITEM6_BOTTLENECK_CONTENT = (
    "The International Energy Agency said in its 2026 Electricity report that "
    "planning, permitting, and completing new grid infrastructure can take 5 to "
    "15 years, compared with 1 to 5 years for new solar and wind projects. It "
    "estimated that over 2,500 gigawatts of renewable energy, large "
    "electricity-demand, and storage projects worldwide are stalled in grid "
    "connection queues."
)
ITEM6_BOTTLENECK_SOURCE_V2 = (
    "https://emp.lbl.gov/publications/queued-2026-edition-characteristics"
)
ITEM6_BOTTLENECK_SOURCE = ITEM6_SOURCE
ITEM6_US_NOTE_TITLE = (
    "Berkeley Lab Queued Up 2026: over 2,060 gigawatts (GW) of generation and storage "
    "seeking grid connection at end of 2025"
)

# Descriptions stored before batch 3 plain-language copy. Page improvements
# still match these on a database that has not yet applied batch 3.
PRE_B3_DESCRIPTIONS = {
    "eliminating-malaria-with-next-generation-vaccines-and-vector-control": (
        "Malaria remains one of the deadliest preventable infectious diseases, "
        "disproportionately killing young children in sub-Saharan Africa; "
        "children under five, families in endemic regions, and strained health "
        "systems benefit massively from durable transmission interruption. "
        "WHO's World Malaria Report 2026 estimated 287 million cases and "
        "634,000 deaths globally in 2025—73% of them children under five—even "
        "as over 39 million doses of RTS,S and R21 vaccines have reached 25 "
        "African countries with Gavi support. Progress means high multi-dose "
        "coverage of affordable malaria vaccines paired with next-generation "
        "insecticide nets, antimalarials overcoming artemisinin resistance, and "
        "rigorously governed vector-control innovations such as gene drives.\n\n"
        "Existing work: WHO Global Malaria Programme; Gavi malaria vaccine "
        "rollout (RTS,S and R21/Matrix-M across 25 African countries); Target "
        "Malaria gene-drive mosquito research."
    ),
    "connecting-new-clean-power-and-storage-to-the-grid-faster": (
        "Thousands of gigawatts of proposed generation and storage are waiting "
        "in interconnection queues, and projects that get built are taking "
        "longer to complete required studies; electricity users would benefit "
        "from faster access to new, often cheaper clean power. Faster "
        "interconnection processes and better use of existing lines through "
        "reconductoring and grid-enhancing technologies can add capacity sooner. "
        "Progress means shorter waits to connect new projects and more grid "
        "capacity available for growing demand."
    ),
}

# Descriptions stored before batch 4 plain-language copy. Page improvements
# still match these on a database that has not yet applied batch 4.
PRE_B4_DESCRIPTIONS = {
    "halting-deforestation-by-protecting-standing-forests": (
        "FAO reported that deforestation slowed to 10.9 million hectares per "
        "year in 2015–2025, down from 17.6 million hectares per year in "
        "1990–2000, but remained too high. Forests cover about one-third of "
        "the world's land and support food security, livelihoods, biodiversity, "
        "and the regulation of carbon and water cycles.\n\n"
        "Existing work: FAO reported in 2025 that about 20% of forests are in "
        "legally established protected areas. FAO, UNDP, and UNEP support more "
        "than 60 countries through UN-REDD to implement strategies that reduce "
        "emissions from deforestation and forest degradation, according to FAO in 2021."
    ),
    "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste": (
        "The world generates roughly 92 million metric tons of textile waste "
        "each year—projected to reach 134 million metric tons by 2030—yet "
        "almost all discarded garments are landfilled, incinerated, or "
        "downcycled rather than recycled into new fibers. Closing the loop "
        "requires automated sorting, chemical, and mechanical separation of "
        "blended cotton-polyester fabrics, and bankable commercial offtake from "
        "apparel brands.\n\n"
        "Existing work: Circulose (the Altor-backed reboot of Renewcell) plans "
        "to restart commercial-scale chemical cotton recycling in Sundsvall, "
        "Sweden; Infinited Fiber is starting with a 200 metric tons per year "
        "unit ahead of a planned 30,000 metric tons per year factory with "
        "Inditex supply agreements; Nordic Bioproducts Group and the EU-funded "
        "Pesco-Up project are developing cotton-polyester blend separation."
    ),
}

OLD_DESCRIPTIONS = {
    "halting-deforestation-by-protecting-standing-forests": (
        "Food and Agriculture Organization (FAO) reported that deforestation "
        "slowed to 10.9 million hectares per year in 2015–2025, down from "
        "17.6 million hectares per year in 1990–2000, but remained too high. "
        "Forests cover about one-third of the world's land and support food "
        "security, livelihoods, biodiversity, and the regulation of carbon and "
        "water cycles.\n\n"
        "Existing work: FAO reported in 2025 that about 20% of forests are in "
        "legally established protected areas. FAO, the United Nations Development "
        "Programme (UNDP), and the United Nations Environment Programme (UNEP) "
        "support more than 60 countries through the United Nations programme on "
        "Reducing Emissions from Deforestation and Forest Degradation (UN-REDD), "
        "to implement strategies that reduce emissions from deforestation and "
        "forest degradation, according to FAO in 2021."
    ),
    "eliminating-malaria-with-next-generation-vaccines-and-vector-control": (
        "Malaria remains one of the deadliest preventable infectious diseases, "
        "disproportionately killing young children in sub-Saharan Africa; "
        "children under five, families in endemic regions, meaning regions where "
        "malaria is regularly present, and strained health systems benefit "
        "massively from durable transmission interruption, meaning stopping "
        "spread for the long term. World Health Organization (WHO)'s World "
        "Malaria Report 2026 estimated 287 million cases and 634,000 deaths "
        "globally in 2025—73% of them children under five—even as over 39 "
        "million doses of RTS,S and R21 vaccines have reached 25 African "
        "countries with Gavi, the Vaccine Alliance support. Progress means high "
        "multi-dose coverage of affordable malaria vaccines paired with "
        "next-generation insecticide nets, antimalarials overcoming artemisinin "
        "resistance, meaning resistance to a main malaria drug, and rigorously "
        "governed vector-control innovations such as gene drives, meaning "
        "genetic changes that spread through a mosquito population.\n\n"
        "Existing work: WHO Global Malaria Programme; Gavi malaria vaccine "
        "rollout (RTS,S and R21/Matrix-M across 25 African countries); Target "
        "Malaria gene-drive mosquito research."
    ),
    "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste": (
        "The world generates roughly 92 million metric tons of textile waste "
        "each year—projected to reach 134 million metric tons by 2030—yet "
        "almost all discarded garments are landfilled, incinerated, or "
        "turned into a lower-value product, rather than recycled into new "
        "fibers. Closing the loop requires automated sorting, chemical, and "
        "mechanical separation of blended cotton-polyester fabrics, and "
        "purchase commitments from apparel brands that lenders treat as "
        "reliable.\n\n"
        "Existing work: Circulose (the Altor-backed reboot of Renewcell) plans "
        "to restart commercial-scale chemical cotton recycling in Sundsvall, "
        "Sweden; Infinited Fiber is starting with a 200 metric tons per year "
        "unit ahead of a planned 30,000 metric tons per year factory with "
        "Inditex supply agreements; Nordic Bioproducts Group and the European "
        "Union (EU)-funded Pesco-Up project are developing cotton-polyester "
        "blend separation."
    ),
    "connecting-new-clean-power-and-storage-to-the-grid-faster": (
        "Thousands of gigawatts of proposed generation and storage are waiting "
        "in interconnection queues, meaning waiting lists to connect to the "
        "grid, and projects that get built are taking longer to complete "
        "required studies; electricity users would benefit from faster access "
        "to new, often cheaper clean power. Faster interconnection processes "
        "and better use of existing lines through reconductoring, meaning "
        "replacing power lines with higher-capacity wire, and grid-enhancing "
        "technologies, meaning devices that let existing power lines carry more "
        "electricity, can add capacity sooner. Progress means shorter waits to "
        "connect new projects and more grid capacity available for growing demand."
    ),
}

DESCRIPTION_APPENDS = {
    "halting-deforestation-by-protecting-standing-forests": (
        ITEM1_TEXT + " " + ITEM1_PRELIMINARY + " " + ITEM1_GLOSS
    ),
    "eliminating-malaria-with-next-generation-vaccines-and-vector-control": ITEM2_TEXT,
    "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste": ITEM3_TEXT,
    "connecting-new-clean-power-and-storage-to-the-grid-faster": ITEM6_TEXT + " " + ITEM6_GLOSS,
}

NEW_NOTES = (
    {
        "slug": "halting-deforestation-by-protecting-standing-forests",
        "title": ITEM1_TEXT + " " + ITEM1_PRELIMINARY,
        "note_type": "Research Note",
        "content": ITEM1_NOTE_CONTENT,
        "source_url": ITEM1_SOURCE,
        "author": "Brazil's National Institute for Space Research",
    },
    {
        "slug": "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
        "title": ITEM2_NOTE_TITLE,
        "note_type": "Paper",
        "content": ITEM2_NOTE_CONTENT,
        "source_url": ITEM2_DOI,
        "author": "The Lancet",
    },
    {
        "slug": "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",
        "title": ITEM3_TEXT,
        "note_type": "Research Note",
        "content": (
            "Textile Exchange Materials Market Report, September 2026, "
            "executive summary, printed page 5."
        ),
        "source_url": ITEM3_SOURCE,
        "author": "Textile Exchange",
    },
    {
        "slug": "preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills",
        "title": ITEM5_NOTE_TITLE,
        "note_type": "Research Note",
        "content": ITEM5_NOTE_CONTENT,
        "source_url": ITEM5_SOURCE,
        "author": "World Health Organization",
    },
    {
        "slug": "connecting-new-clean-power-and-storage-to-the-grid-faster",
        "title": ITEM6_TEXT,
        "note_type": "Research Note",
        "content": ITEM6_GLOSS,
        "source_url": ITEM6_SOURCE,
        "author": "International Energy Agency",
    },
)

NEW_NOTE_COUNT = len(NEW_NOTES)

# Display order: field-status first. Inserted in reverse so the page query
# ``ORDER BY created_at DESC, id DESC`` keeps this sequence. Only slug, title,
# note_type, content, source_url, and author are stored. Note text lives in
# ``app/data/malaria_gene_drive_notes.json`` so a content revision is one file.
MALARIA_GENE_DRIVE_NOTES_PATH = (
    Path(__file__).resolve().parent / "data" / "malaria_gene_drive_notes.json"
)
_NOTE_INSERT_FIELDS = ("slug", "title", "note_type", "content", "source_url", "author")
_NOTE_LOAD_FIELDS = _NOTE_INSERT_FIELDS + ("date",)


def load_malaria_gene_drive_notes(path: Path | None = None) -> tuple[dict, ...]:
    """Return insert-ready notes from the single malaria gene-drive data file."""
    payload = json.loads((path or MALARIA_GENE_DRIVE_NOTES_PATH).read_text(encoding="utf-8"))
    notes = []
    for raw in payload["research_notes"]:
        note = {field: raw[field] for field in _NOTE_INSERT_FIELDS}
        note["date"] = (raw.get("date") or MALARIA_GENE_DRIVE_DEFAULT_DATE).strip()
        notes.append(note)
    return tuple(notes)


def malaria_gene_drive_note_stamp(note, problem_updated_at=None) -> str:
    """Timestamp for a gene-drive note, using that note's own calendar date.

    The displayed date comes from ``created_at``. When the problem is already
    on the same calendar day, keep the problem timestamp so notes inserted
    together still sort by id and a later startup does not bump the problem
    date. When the problem day differs, store the note date at midnight UTC.
    """
    day = (note.get("date") or MALARIA_GENE_DRIVE_DEFAULT_DATE).strip()[:10]
    problem_stamp = str(problem_updated_at or "")
    if problem_stamp[:10] == day:
        return problem_stamp
    return f"{day}T00:00:00Z"


MALARIA_GENE_DRIVE_NOTES = load_malaria_gene_drive_notes()
MALARIA_GENE_DRIVE_NOTE_COUNT = len(MALARIA_GENE_DRIVE_NOTES)


def _with_addition(slug: str, addition: str) -> str:
    old = OLD_DESCRIPTIONS[slug]
    if "\n\n" in old:
        first, rest = old.split("\n\n", 1)
        return first + " " + addition + "\n\n" + rest
    return old + " " + addition


def v1_description(slug: str) -> str:
    """Description stored by page_improvements_research_v1."""
    if slug == "halting-deforestation-by-protecting-standing-forests":
        addition = ITEM1_TEXT + " " + ITEM1_GLOSS_V1
    elif slug == "eliminating-malaria-with-next-generation-vaccines-and-vector-control":
        addition = ITEM2_TEXT_V2
    elif slug == "connecting-new-clean-power-and-storage-to-the-grid-faster":
        addition = ITEM6_TEXT + " " + ITEM6_GLOSS_V2
    else:
        addition = DESCRIPTION_APPENDS[slug]
    return _with_addition(slug, addition)


def v3_description(slug: str) -> str:
    """Description stored by page_improvements_research_v3."""
    if slug == "halting-deforestation-by-protecting-standing-forests":
        addition = ITEM1_TEXT + " " + ITEM1_PRELIMINARY + " " + ITEM1_GLOSS_V3
    elif slug == "eliminating-malaria-with-next-generation-vaccines-and-vector-control":
        addition = ITEM2_TEXT_V3
    elif slug == "connecting-new-clean-power-and-storage-to-the-grid-faster":
        addition = ITEM6_TEXT + " " + ITEM6_GLOSS_V3
    else:
        addition = DESCRIPTION_APPENDS[slug]
    return _with_addition(slug, addition)


def v2_description(slug: str) -> str:
    """Description stored by page_improvements_research_v2."""
    if slug == "halting-deforestation-by-protecting-standing-forests":
        addition = ITEM1_TEXT + " " + ITEM1_PRELIMINARY_V2 + " " + ITEM1_GLOSS_V1
    elif slug == "eliminating-malaria-with-next-generation-vaccines-and-vector-control":
        addition = ITEM2_TEXT_V2
    elif slug == "connecting-new-clean-power-and-storage-to-the-grid-faster":
        addition = ITEM6_TEXT + " " + ITEM6_GLOSS_V2
    else:
        addition = DESCRIPTION_APPENDS[slug]
    return _with_addition(slug, addition)


def new_description(slug: str) -> str:
    """Place the accepted sentence directly under the title.

    The first paragraph is the overview readers see first. Later paragraphs,
    including an Existing work list, stay after that sentence.
    """
    old = OLD_DESCRIPTIONS[slug]
    addition = DESCRIPTION_APPENDS[slug]
    if "\n\n" in old:
        first, rest = old.split("\n\n", 1)
        return first + " " + addition + "\n\n" + rest
    return old + " " + addition


def _tables(conn) -> set[str]:
    from .db import _tables as db_tables

    return db_tables(conn)


def _meta(conn, key):
    from .db import _meta as db_meta

    return db_meta(conn, key)


def _set_meta(conn, key, value):
    from .db import _set_meta as db_set_meta

    db_set_meta(conn, key, value)


def _problem_id(conn, slug):
    row = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
    if row is None:
        return None
    return row["id"]


def _append_description(conn, slug) -> int:
    new = new_description(slug)
    updated = 0
    for old in (
        OLD_DESCRIPTIONS[slug],
        PRE_B3_DESCRIPTIONS.get(slug),
        PRE_B4_DESCRIPTIONS.get(slug),
    ):
        if not old:
            continue
        cur = conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
            (new, slug, old),
        )
        updated += int(cur.rowcount or 0)
    return updated


def _replace_bottleneck(
    conn, slug, old_title, old_content, old_source, new_title, new_content, new_source
) -> int:
    problem_id = _problem_id(conn, slug)
    if problem_id is None:
        return 0
    cur = conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, source_url = ? "
        "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
        "AND content = ? AND source_url = ?",
        (new_title, new_content, new_source, problem_id, old_title, old_content, old_source),
    )
    return int(cur.rowcount or 0)


def _rewrite_bottleneck(conn, slug, old_title, new_title, content, source_url) -> int:
    problem_id = _problem_id(conn, slug)
    if problem_id is None:
        return 0
    cur = conn.execute(
        "UPDATE research_notes SET title = ? "
        "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
        "AND content = ? AND source_url = ?",
        (new_title, problem_id, old_title, content, source_url),
    )
    return int(cur.rowcount or 0)


def _swap_media(conn) -> int:
    problem_id = _problem_id(
        conn, "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste"
    )
    if problem_id is None:
        return 0
    cur = conn.execute(
        "UPDATE problem_media SET url = ?, caption = ? "
        "WHERE problem_id = ? AND url = ? AND caption = ?",
        (ITEM4_NEW_URL, ITEM4_CAPTION, problem_id, ITEM4_OLD_URL, ITEM4_OLD_CAPTION),
    )
    return int(cur.rowcount or 0)


def _insert_note(conn, note, stamp=None) -> int:
    from .db import utcnow

    problem_id = _problem_id(conn, note["slug"])
    if problem_id is None:
        return 0
    existing = conn.execute(
        "SELECT id FROM research_notes WHERE problem_id = ? AND source_url = ?",
        (problem_id, note["source_url"]),
    ).fetchone()
    if existing is not None:
        return 0
    if stamp is None:
        problem = conn.execute(
            "SELECT updated_at FROM problems WHERE id = ?", (problem_id,)
        ).fetchone()
        # Match the problem timestamp so content review does not bump updated_at
        # on the next startup merely because a new note is newer.
        stamp = (problem["updated_at"] if problem is not None else None) or utcnow()
    conn.execute(
        "INSERT INTO research_notes "
        "(problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            problem_id,
            note["title"],
            note["note_type"],
            note["content"],
            note["source_url"],
            note["author"],
            stamp,
            stamp,
        ),
    )
    return 1


def apply_page_improvements(conn) -> list[str]:
    """Apply the accepted page improvements once, without clobbering curator edits."""
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    actions = []
    if "schema_meta" in tables and _meta(conn, PAGE_IMPROVEMENTS_KEY) is not None:
        return (
            _apply_review_wording(conn)
            + _apply_qa_wording(conn)
            + _apply_sentence_wording(conn)
            + apply_malaria_gene_drive_notes(conn)
            + apply_malaria_gene_drive_note_dates(conn)
        )
    updated = 0
    for slug in DESCRIPTION_APPENDS:
        updated += _append_description(conn, slug)
    updated += _rewrite_bottleneck(
        conn,
        "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",
        ITEM3_OLD_BOTTLENECK,
        ITEM3_BOTTLENECK,
        ITEM3_BOTTLENECK_CONTENT,
        ITEM3_BOTTLENECK_SOURCE,
    )
    updated += _rewrite_bottleneck(
        conn,
        "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",
        ITEM3_PRE_B4_BOTTLENECK,
        ITEM3_BOTTLENECK,
        ITEM3_BOTTLENECK_CONTENT,
        ITEM3_BOTTLENECK_SOURCE,
    )
    if "problem_media" in tables:
        updated += _swap_media(conn)
    inserted = 0
    for note in NEW_NOTES:
        inserted += _insert_note(conn, note)
    # Insert the IEA note before the bottleneck takes the same source URL.
    updated += _replace_bottleneck(
        conn,
        "connecting-new-clean-power-and-storage-to-the-grid-faster",
        ITEM6_OLD_BOTTLENECK,
        ITEM6_BOTTLENECK_CONTENT_V2,
        ITEM6_BOTTLENECK_SOURCE_V2,
        ITEM6_BOTTLENECK,
        ITEM6_BOTTLENECK_CONTENT,
        ITEM6_BOTTLENECK_SOURCE,
    )
    if "schema_meta" in tables:
        _set_meta(conn, PAGE_IMPROVEMENTS_KEY, "done")
    if updated:
        actions.append(f"applied research page improvements on {updated} rows")
    if inserted:
        actions.append(f"added {inserted} research page-improvement notes")
    actions += _apply_review_wording(conn)
    actions += _apply_qa_wording(conn)
    actions += _apply_sentence_wording(conn)
    actions += apply_malaria_gene_drive_notes(conn)
    actions += apply_malaria_gene_drive_note_dates(conn)
    return actions


def apply_malaria_gene_drive_notes(conn) -> list[str]:
    """Insert the eight malaria gene-drive notes once, without duplicating URLs.

    Live databases already store ``page_improvements_research_v1``, so this
    step uses its own marker. A note is skipped when that problem already has
    the same source URL. The marker is written only after the malaria problem
    exists, so an empty unseeded database does not skip the insert later.
    """
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if "schema_meta" in tables and _meta(conn, MALARIA_GENE_DRIVE_KEY) is not None:
        return []
    slug = MALARIA_GENE_DRIVE_NOTES[0]["slug"]
    problem_id = _problem_id(conn, slug)
    if problem_id is None:
        return []
    problem = conn.execute(
        "SELECT updated_at FROM problems WHERE id = ?", (problem_id,)
    ).fetchone()
    problem_stamp = problem["updated_at"] if problem is not None else None
    inserted = 0
    # Reverse insertion: later ids sort first under created_at DESC, id DESC.
    for note in reversed(MALARIA_GENE_DRIVE_NOTES):
        inserted += _insert_note(
            conn, note, stamp=malaria_gene_drive_note_stamp(note, problem_stamp)
        )
    if "schema_meta" in tables:
        _set_meta(conn, MALARIA_GENE_DRIVE_KEY, "done")
    if inserted:
        return [f"added {inserted} malaria gene-drive research notes"]
    return []


def apply_malaria_gene_drive_note_dates(conn) -> list[str]:
    """Set created_at and updated_at on the eight gene-drive notes from their dates.

    Production rows were stamped with the malaria problem's earlier update
    date. This repair matches those rows by problem, title, and source URL,
    writes the note date, and leaves every other row unchanged. All eight
    notes receive the same timestamp when they share a date, so
    ``ORDER BY created_at DESC, id DESC`` keeps field-status first.
    """
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if "schema_meta" in tables and _meta(conn, MALARIA_GENE_DRIVE_DATE_KEY) is not None:
        return []
    slug = MALARIA_GENE_DRIVE_NOTES[0]["slug"]
    problem_id = _problem_id(conn, slug)
    if problem_id is None:
        return []
    problem = conn.execute(
        "SELECT updated_at FROM problems WHERE id = ?", (problem_id,)
    ).fetchone()
    problem_stamp = problem["updated_at"] if problem is not None else None
    updated = 0
    for note in MALARIA_GENE_DRIVE_NOTES:
        stamp = malaria_gene_drive_note_stamp(note, problem_stamp)
        cur = conn.execute(
            "UPDATE research_notes SET created_at = ?, updated_at = ? "
            "WHERE problem_id = ? AND title = ? AND source_url = ? "
            "AND (created_at != ? OR updated_at != ?)",
            (
                stamp,
                stamp,
                problem_id,
                note["title"],
                note["source_url"],
                stamp,
                stamp,
            ),
        )
        updated += int(cur.rowcount or 0)
    if "schema_meta" in tables:
        _set_meta(conn, MALARIA_GENE_DRIVE_DATE_KEY, "done")
    if updated:
        return [f"dated {updated} malaria gene-drive research notes"]
    return []


def _apply_review_wording(conn) -> list[str]:
    """Revise v1 improvement rows that still match the first shipped wording."""
    tables = _tables(conn)
    if "schema_meta" in tables and _meta(conn, PAGE_IMPROVEMENTS_V2_KEY) is not None:
        return []
    slug = "halting-deforestation-by-protecting-standing-forests"
    updated = 0
    cur = conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
        (v2_description(slug), slug, v1_description(slug)),
    )
    updated += int(cur.rowcount or 0)
    problem_id = _problem_id(conn, slug)
    if problem_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET title = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Research Note'",
            (
                ITEM1_NOTE_TITLE_V2,
                problem_id,
                ITEM1_NOTE_TITLE_V1,
                ITEM1_NOTE_CONTENT_V1,
                ITEM1_SOURCE,
            ),
        )
        updated += int(cur.rowcount or 0)
    updated += _rewrite_bottleneck(
        conn,
        "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",
        ITEM3_BOTTLENECK_V1,
        ITEM3_BOTTLENECK,
        ITEM3_BOTTLENECK_CONTENT,
        ITEM3_BOTTLENECK_SOURCE,
    )
    if "schema_meta" in tables:
        _set_meta(conn, PAGE_IMPROVEMENTS_V2_KEY, "done")
    if updated:
        return [f"revised research page improvements on {updated} rows"]
    return []


def _apply_qa_wording(conn) -> list[str]:
    """Revise v2 improvement rows that still match the domain-review wording."""
    tables = _tables(conn)
    if "schema_meta" in tables and _meta(conn, PAGE_IMPROVEMENTS_V3_KEY) is not None:
        return []
    updated = 0
    for slug in (
        "halting-deforestation-by-protecting-standing-forests",
        "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
        "connecting-new-clean-power-and-storage-to-the-grid-faster",
    ):
        cur = conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
            (new_description(slug), slug, v2_description(slug)),
        )
        updated += int(cur.rowcount or 0)

    deforestation_id = _problem_id(conn, "halting-deforestation-by-protecting-standing-forests")
    if deforestation_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET title = ?, content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Research Note'",
            (
                ITEM1_TEXT + " " + ITEM1_PRELIMINARY,
                ITEM1_NOTE_CONTENT,
                deforestation_id,
                ITEM1_NOTE_TITLE_V2,
                ITEM1_NOTE_CONTENT_V1,
                ITEM1_SOURCE,
            ),
        )
        updated += int(cur.rowcount or 0)

    malaria_id = _problem_id(
        conn, "eliminating-malaria-with-next-generation-vaccines-and-vector-control"
    )
    if malaria_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Paper'",
            (
                ITEM2_NOTE_CONTENT,
                malaria_id,
                ITEM2_NOTE_TITLE,
                ITEM2_NOTE_CONTENT_V2,
                ITEM2_DOI,
            ),
        )
        updated += int(cur.rowcount or 0)

    drowning_id = _problem_id(
        conn, "preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills"
    )
    if drowning_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Research Note'",
            (
                ITEM5_NOTE_CONTENT,
                drowning_id,
                ITEM5_NOTE_TITLE,
                ITEM5_NOTE_CONTENT_V2,
                ITEM5_SOURCE,
            ),
        )
        updated += int(cur.rowcount or 0)

    grid_id = _problem_id(conn, "connecting-new-clean-power-and-storage-to-the-grid-faster")
    if grid_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Research Note'",
            (
                ITEM6_GLOSS,
                grid_id,
                ITEM6_TEXT,
                ITEM6_GLOSS_V2,
                ITEM6_SOURCE,
            ),
        )
        updated += int(cur.rowcount or 0)
        updated += _replace_bottleneck(
            conn,
            "connecting-new-clean-power-and-storage-to-the-grid-faster",
            ITEM6_BOTTLENECK_V2,
            ITEM6_BOTTLENECK_CONTENT_V2,
            ITEM6_BOTTLENECK_SOURCE_V2,
            ITEM6_BOTTLENECK,
            ITEM6_BOTTLENECK_CONTENT,
            ITEM6_BOTTLENECK_SOURCE,
        )

    if "schema_meta" in tables:
        _set_meta(conn, PAGE_IMPROVEMENTS_V3_KEY, "done")
    if updated:
        return [f"revised research page improvements on {updated} rows"]
    return []


def _apply_sentence_wording(conn) -> list[str]:
    """Revise v3 improvement rows that still match the previous QA wording."""
    tables = _tables(conn)
    if "schema_meta" in tables and _meta(conn, PAGE_IMPROVEMENTS_V4_KEY) is not None:
        return []
    updated = 0
    for slug in (
        "halting-deforestation-by-protecting-standing-forests",
        "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
        "connecting-new-clean-power-and-storage-to-the-grid-faster",
    ):
        cur = conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
            (new_description(slug), slug, v3_description(slug)),
        )
        updated += int(cur.rowcount or 0)

    deforestation_id = _problem_id(conn, "halting-deforestation-by-protecting-standing-forests")
    if deforestation_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Research Note'",
            (
                ITEM1_NOTE_CONTENT,
                deforestation_id,
                ITEM1_TEXT + " " + ITEM1_PRELIMINARY,
                ITEM1_NOTE_CONTENT_V3,
                ITEM1_SOURCE,
            ),
        )
        updated += int(cur.rowcount or 0)

    malaria_id = _problem_id(
        conn, "eliminating-malaria-with-next-generation-vaccines-and-vector-control"
    )
    if malaria_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Paper'",
            (
                ITEM2_NOTE_CONTENT,
                malaria_id,
                ITEM2_NOTE_TITLE,
                ITEM2_NOTE_CONTENT_V3,
                ITEM2_DOI,
            ),
        )
        updated += int(cur.rowcount or 0)

    drowning_id = _problem_id(
        conn, "preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills"
    )
    if drowning_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Research Note'",
            (
                ITEM5_NOTE_CONTENT,
                drowning_id,
                ITEM5_NOTE_TITLE,
                ITEM5_NOTE_CONTENT_V3,
                ITEM5_SOURCE,
            ),
        )
        updated += int(cur.rowcount or 0)

    grid_id = _problem_id(conn, "connecting-new-clean-power-and-storage-to-the-grid-faster")
    if grid_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET content = ? "
            "WHERE problem_id = ? AND title = ? AND content = ? AND source_url = ? "
            "AND note_type = 'Research Note'",
            (
                ITEM6_GLOSS,
                grid_id,
                ITEM6_TEXT,
                ITEM6_GLOSS_V3,
                ITEM6_SOURCE,
            ),
        )
        updated += int(cur.rowcount or 0)

    if "schema_meta" in tables:
        _set_meta(conn, PAGE_IMPROVEMENTS_V4_KEY, "done")
    if updated:
        return [f"revised research page improvements on {updated} rows"]
    return []


def rewind_page_improvements(conn) -> None:
    """Restore fingerprint-matching improvement rows to the pre-improvement catalog.

    Used by tests that rebuild an older database. Curator-edited rows stay.
    """
    tables = _tables(conn)
    if "problems" not in tables:
        return
    from .mustfix_copy import rewind_mustfix_copy

    rewind_mustfix_copy(conn)
    for slug, old in OLD_DESCRIPTIONS.items():
        conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
            (old, slug, new_description(slug)),
        )
    for slug, original in list(PRE_B3_DESCRIPTIONS.items()) + list(PRE_B4_DESCRIPTIONS.items()):
        addition = DESCRIPTION_APPENDS[slug]
        if "\n\n" in original:
            first, rest = original.split("\n\n", 1)
            improved = first + " " + addition + "\n\n" + rest
        else:
            improved = original + " " + addition
        conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
            (original, slug, improved),
        )
        # After batch 4, the live improved description is the glossed overview
        # plus the same research sentences. Rewind restores the pre-batch-4 seed
        # only when that improved glossed text is still stored.
        glossed = new_description(slug)
        if glossed != improved:
            conn.execute(
                "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
                (original, slug, glossed),
            )
    textile_id = _problem_id(
        conn, "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste"
    )
    if textile_id is not None:
        conn.execute(
            "UPDATE research_notes SET title = ? "
            "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
            "AND content = ? AND source_url = ?",
            (
                ITEM3_OLD_BOTTLENECK,
                textile_id,
                ITEM3_BOTTLENECK,
                ITEM3_BOTTLENECK_CONTENT,
                ITEM3_BOTTLENECK_SOURCE,
            ),
        )
        if "problem_media" in tables:
            conn.execute(
                "UPDATE problem_media SET url = ?, caption = ? "
                "WHERE problem_id = ? AND url = ? AND caption = ?",
                (ITEM4_OLD_URL, ITEM4_OLD_CAPTION, textile_id, ITEM4_NEW_URL, ITEM4_CAPTION),
            )
    grid_id = _problem_id(conn, "connecting-new-clean-power-and-storage-to-the-grid-faster")
    if grid_id is not None:
        conn.execute(
            "UPDATE research_notes SET title = ?, content = ?, source_url = ? "
            "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
            "AND content = ? AND source_url = ?",
            (
                ITEM6_OLD_BOTTLENECK,
                ITEM6_BOTTLENECK_CONTENT_V2,
                ITEM6_BOTTLENECK_SOURCE_V2,
                grid_id,
                ITEM6_BOTTLENECK,
                ITEM6_BOTTLENECK_CONTENT,
                ITEM6_BOTTLENECK_SOURCE,
            ),
        )
    if "research_notes" in tables:
        for note in NEW_NOTES + MALARIA_GENE_DRIVE_NOTES:
            problem_id = _problem_id(conn, note["slug"])
            if problem_id is None:
                continue
            conn.execute(
                "DELETE FROM research_notes WHERE problem_id = ? AND title = ? "
                "AND note_type = ? AND content = ? AND source_url = ? AND author = ?",
                (
                    problem_id,
                    note["title"],
                    note["note_type"],
                    note["content"],
                    note["source_url"],
                    note["author"],
                ),
            )
    if "schema_meta" in tables:
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_KEY,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_V2_KEY,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_V3_KEY,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_V4_KEY,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_KEY,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_DATE_KEY,))
