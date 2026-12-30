"""Idempotent catalog copy fixes from the Dec 27–28 content reviews.

Fresh databases seed the historical catalog text, then this module rewrites
matching rows. Existing production databases get the same replacements on
startup. Updates match the current stored text so curator edits are left
alone. Compatible with SQLite and PostgreSQL.
"""
from __future__ import annotations

import re

CONTENT_REVIEW_KEY = "content_review_fixes_v1"
CONTENT_REVIEW_V2_KEY = "content_review_fixes_v2"
MERGED_FRAGMENT_NOTES = 2

# Exact replacements keyed by problem slug. Each item matches the current
# title (and optional content) so a curator rewrite is not overwritten.
NOTE_REWRITES = [
    {
        "slug": "helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes",
        "old_title": "AgroCares SoilCares handheld nutrient scanner with smartphone app",
        "new_title": "AgroCares SoilCares handheld nutrient scanner with smartphone app",
        "new_content": "Used by farmers and agri-service providers in Africa and elsewhere.",
    },
    {
        "slug": "making-animal-free-dairy-proteins-at-scale-through-precision-fermentation",
        "old_title": (
            "Perfect Day (precision-fermented beta-lactoglobulin, ProFerm) with "
            "its joint plant with Zydus Lifesciences in Gujarat, India"
        ),
        "new_title": (
            "Perfect Day (precision-fermented beta-lactoglobulin, ProFerm) expects "
            "commercial deliveries in Q1 2027 from its joint plant with Zydus "
            "Lifesciences in Gujarat, India"
        ),
        "new_content": (
            "Perfect Day (precision-fermented beta-lactoglobulin, ProFerm) expects "
            "commercial deliveries in Q1 2027 from its joint plant with Zydus "
            "Lifesciences in Gujarat, India."
        ),
    },
    {
        "slug": "recovering-critical-battery-minerals-through-large-scale-battery-recycling",
        "old_title": "South Carolina campus adding 20,000 metric tons of initial annual capacity",
        "new_title": "Redwood Materials: South Carolina campus adding 20,000 metric tons of initial annual capacity",
        "new_content": "Redwood Materials: South Carolina campus adding 20,000 metric tons of initial annual capacity.",
    },
    {
        "slug": "screening-people-with-diabetes-for-eye-disease-in-primary-care-with-autonomous-a",
        "old_title": "primary-care deployment programs such as Johns Hopkins Medicine's",
        "new_title": "Primary-care deployment programs such as Johns Hopkins Medicine's",
        "new_content": "Primary-care deployment programs such as Johns Hopkins Medicine's.",
    },
    {
        "slug": "detecting-sepsis-early-enough-to-treat-it-in-hospitals",
        "old_title": (
            "external validation studies such as the 2025 emergency-department "
            "evaluation in the American Journal of Emergency Medicine"
        ),
        "new_title": (
            "External validation studies such as the 2025 emergency-department "
            "evaluation in the American Journal of Emergency Medicine"
        ),
        "new_content": (
            "External validation studies such as the 2025 emergency-department "
            "evaluation in the American Journal of Emergency Medicine."
        ),
    },
    {
        "slug": "preventing-post-harvest-losses-with-affordable-cold-storage-for-smallholder-farm",
        "old_title": "research on decentralized solar cooling for fruits and vegetables",
        "new_title": "Research on decentralized solar cooling for fruits and vegetables",
        "new_content": "Research on decentralized solar cooling for fruits and vegetables.",
    },
    {
        "slug": "building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy",
        "old_title": "other advanced reactor developers such as TerraPower",
        "new_title": "Other advanced reactor developers such as TerraPower",
        "new_content": "Other advanced reactor developers such as TerraPower.",
    },
    {
        "slug": "producing-low-emissions-hydrogen-cheaply-enough-to-decarbonize-industry",
        "old_title": "large electrolyzer projects in China and Europe",
        "new_title": "Large electrolyzer projects in China and Europe",
        "new_content": "Large electrolyzer projects in China and Europe.",
    },
    {
        "slug": "recycling-treated-wastewater-into-safe-drinking-water",
        "old_title": "potable reuse projects in Southern California such as Orange County",
        "new_title": "Potable reuse projects in Southern California, such as those in Orange County",
        "new_content": "Potable reuse projects in Southern California, such as those in Orange County.",
    },
    {
        "slug": "giving-rain-fed-smallholder-farmers-affordable-irrigation",
        "old_title": "only about 15% of Kenya's irrigation potential is developed",
        "new_title": "Only about 15% of Kenya's irrigation potential is developed.",
        "new_content": "Only about 15% of Kenya's irrigation potential is developed.",
    },
    {
        "slug": "warning-vulnerable-people-about-dangerous-heat-before-it-strikes",
        "old_title": (
            "research showing heat-health emergencies can be forecast at least a "
            "week ahead (Nature Medicine, 2025)"
        ),
        "new_title": (
            "Research showing heat-health emergencies can be forecast at least a "
            "week ahead (Nature Medicine, 2025)"
        ),
        "new_content": (
            "Research showing heat-health emergencies can be forecast at least a "
            "week ahead (Nature Medicine, 2025)."
        ),
    },
    {
        "slug": "cutting-methane-emissions-from-cattle-with-feed-additives",
        "old_title": "recent approvals in China, India and Indonesia",
        "new_title": "Recent approvals of methane-reducing feed additives in China, India, and Indonesia",
        "new_content": "Recent approvals of methane-reducing feed additives in China, India, and Indonesia.",
    },
    {
        "slug": "restoring-mobility-for-people-with-paralysis-using-wearable-robotic-exoskeletons",
        "old_title": "personal exoskeletons from ReWalk/Lifeward and Wandercraft",
        "new_title": "Personal exoskeletons from ReWalk/Lifeward and Wandercraft",
        "new_content": "Personal exoskeletons from ReWalk/Lifeward and Wandercraft.",
    },
    {
        "slug": "making-speech-technology-work-for-low-resource-languages",
        "old_title": "research on speech-based assessment of children's reading",
        "new_title": "Research on speech-based assessment of children's reading",
        "new_content": "Research on speech-based assessment of children's reading.",
    },
    {
        "slug": "inspecting-aging-bridges-and-roads-faster-and-more-consistently",
        "old_title": "autonomous UAV inspection research for steel railway bridges",
        "new_title": "Autonomous UAV inspection research for steel railway bridges",
        "new_content": "Autonomous UAV inspection research for steel railway bridges.",
    },
    {
        "slug": "building-affordable-housing-faster-and-at-lower-cost",
        "old_title": (
            "modular apartment projects, which with panelized construction were "
            "about 3% of US multifamily buildings completed in 2025"
        ),
        "new_title": (
            "Modular and panelized construction accounted for about "
            "3% of U.S. multifamily buildings completed in 2025"
        ),
        "new_content": (
            "Modular and panelized construction accounted for about "
            "3% of U.S. multifamily buildings completed in 2025."
        ),
    },
    {
        "slug": "diagnosing-crop-pests-and-diseases-for-smallholder-farmers-with-smartphone-ai",
        "old_title": (
            "PlantVillage (Penn State) PlantVillage+ / Nuru apps used by "
            "smallholders in Kenya and elsewhere in Africa"
        ),
        "new_title": (
            "PlantVillage (Penn State): PlantVillage+ / Nuru apps used by "
            "smallholders in Kenya and elsewhere in Africa"
        ),
        "new_content": (
            "PlantVillage (Penn State): PlantVillage+ / Nuru apps used by "
            "smallholders in Kenya and elsewhere in Africa."
        ),
    },
    {
        "slug": "helping-blind-and-low-vision-people-understand-the-visual-world-with-ai",
        "old_title": "Be My Eyes Be My AI",
        "new_title": "Be My Eyes: Be My AI",
        "new_content": "Be My Eyes: Be My AI.",
    },
    {
        "slug": "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits",
        "old_title": "Additional source for this problem",
        "new_title": "Global Road Safety Facility road safety management guidelines",
        "new_content": "World Bank Global Road Safety Facility road safety management guidelines (2026).",
    },
    {
        "slug": "replacing-wild-caught-fishmeal-in-aquaculture-with-insect-algal-and-microbial-feed-proteins",
        "old_title": "Peer-reviewed review of alternative protein sources in aquafeed (PMC 2024)",
        "new_title": "Peer-reviewed review of alternative protein sources in aquafeed (Veterinary and Animal Science, 2024)",
        "new_content": None,
        "new_author": "Veterinary and Animal Science",
    },
]

# Dec 28 Field Atlas review: complete-sentence titles and the AgroCares body.
# Matches current production text (including the Dec 27–28 rewrite) so a
# curator edit is left alone. Safe to run on every startup.
NOTE_REWRITES_V2 = [
    {
        "slug": "building-affordable-housing-faster-and-at-lower-cost",
        "old_titles": (
            "Modular and panelized apartment projects, which accounted for about "
            "3% of U.S. multifamily buildings completed in 2025",
            "modular apartment projects, which with panelized construction were "
            "about 3% of US multifamily buildings completed in 2025",
            "modular apartment projects, which with panelized construction were "
            "about 3% of U.S. multifamily buildings completed in 2025",
        ),
        "new_title": (
            "Modular and panelized construction accounted for about "
            "3% of U.S. multifamily buildings completed in 2025"
        ),
        "new_content": (
            "Modular and panelized construction accounted for about "
            "3% of U.S. multifamily buildings completed in 2025."
        ),
    },
    {
        "slug": "decarbonizing-heating-with-heat-pumps-and-cleaner-district-heating",
        "old_titles": (
            "Helen's Eiranranta heat pump plant in Helsinki, which began operating "
            "in 2026 and produces about 300 GWh of district heating a year from "
            "treated wastewater",
        ),
        "new_title": (
            "Helen's Eiranranta heat pump plant in Helsinki began operating in 2026 "
            "and produces about 300 GWh of district heating a year from treated wastewater"
        ),
        "new_content": (
            "Helen's Eiranranta heat pump plant in Helsinki began operating in 2026 "
            "and produces about 300 GWh of district heating a year from treated wastewater."
        ),
    },
    {
        "slug": "recycling-treated-wastewater-into-safe-drinking-water",
        "old_titles": (
            "Singapore PUB NEWater, which supplies about 40% of Singapore's water demand",
        ),
        "new_title": "Singapore PUB NEWater supplies about 40% of Singapore's water demand",
        "new_content": "Singapore PUB NEWater supplies about 40% of Singapore's water demand.",
    },
    {
        "slug": "removing-weeds-without-herbicides-or-hand-labor-using-ai-laser-weeding-robots",
        "old_titles": (
            "Carbon Robotics LaserWeeder, which the company says is used by more "
            "than 100 growers across North America, Europe, and Australia",
            "Carbon Robotics LaserWeeder, which the company says is used by more "
            "than 100 growers across North America, Europe and Australia",
        ),
        "new_title": (
            "Carbon Robotics says its LaserWeeder is used by more than 100 growers "
            "across North America, Europe, and Australia"
        ),
        "new_content": (
            "Carbon Robotics says its LaserWeeder is used by more than 100 growers "
            "across North America, Europe, and Australia."
        ),
    },
]

AGROCARES_SLUG = "helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes"
AGROCARES_TITLE = "AgroCares SoilCares handheld nutrient scanner with smartphone app"
AGROCARES_OLD_BODIES = (
    "AgroCares SoilCares handheld nutrient scanner with smartphone app, "
    "used by farmers and agri-service providers in Africa and elsewhere.",
    "AgroCares SoilCares handheld nutrient scanner with smartphone app.",
    "AgroCares SoilCares handheld nutrient scanner with smartphone app",
)
AGROCARES_NEW_BODY = "Used by farmers and agri-service providers in Africa and elsewhere."

FRAGMENT_DELETES = [
    {
        "slug": "helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes",
        "title": "used by farmers and agri-service providers in Africa and elsewhere",
    },
    {
        "slug": "making-animal-free-dairy-proteins-at-scale-through-precision-fermentation",
        "title": "commercial deliveries expected in Q1 2027",
    },
]

# Substring replacements applied to catalog text fields. Longer keys first.
TEXT_REPLACEMENTS = [
    (
        "Thermal energy storage ('thermal batteries') from companies like Rondo Energy and Antora Energy charge",
        "Thermal energy storage systems ('thermal batteries') from companies like Rondo Energy and Antora Energy charge",
    ),
    (
        "the U.S. EPA's Final Lead and Copper Rule Improvements requires most U.S. public water systems",
        "the U.S. EPA's final Lead and Copper Rule Improvements require most U.S. public water systems",
    ),
    (
        "exposing children and families to neurotoxic lead with no safe blood level.",
        "exposing children and families to neurotoxic lead; no level of lead in blood is considered safe.",
    ),
    (
        "almost no AI-designed drugs have yet completed Phase III approval.",
        "almost no AI-designed drugs have yet completed Phase III trials and received approval.",
    ),
    (
        "most drug failures still happen in human Phase II/III efficacy and toxicity trials that models cannot yet predict.",
        "most drug failures still happen in human Phase II and III trials, where models cannot yet predict efficacy or toxicity.",
    ),
    (
        "AI speeds up hit generation, but most drug failures still happen in human Phase II/III efficacy and toxicity trials that models cannot yet predict.",
        "AI speeds up hit generation, but most drug failures still happen in human Phase II and III trials, where models cannot yet predict efficacy or toxicity.",
    ),
    (
        "identify the families most likely to cause the next outbreak with nothing ready.",
        "identify the families most likely to cause the next outbreak for which no antiviral is ready.",
    ),
    (
        "methods carry complicated, poorly documented effectiveness records across different water-body types, unintended ecological consequences, and strong dependence on whether nutrient loads are external or internal.",
        "the effectiveness of these methods is poorly documented across different water-body types, they can have unintended ecological consequences, and their success depends strongly on whether nutrient loads are external or internal.",
    ),
    (
        "estimated 2025 global SAF production at 1.9 million tonnes (0.6% of jet fuel demand), projected to slow in growth rate to 2.4 million tonnes (0.8%) in 2026.",
        "estimated 2025 global SAF production at 1.9 million metric tons (0.6% of jet fuel demand). It projected slower growth to 2.4 million metric tons (0.8%) in 2026.",
    ),
    (
        "only about 50-70% of people with diabetes get recommended annual eye exams, especially in underserved communities.",
        "only about 50–70% of people with diabetes get recommended annual eye exams, and rates are lower in underserved communities.",
    ),
    (
        "electricity users and climate goals would benefit from faster, cheaper firm clean power.",
        "faster, cheaper firm clean power would benefit electricity users and help meet climate goals.",
    ),
    (
        "it remains more expensive and made up only about 1% of global production.",
        "it remains more expensive and accounted for only about 1% of global production.",
    ),
    ("Freeport, Bahamas-based Coral Vita", "Coral Vita, based in Freeport, Bahamas,"),
    ("deep-sea subsea reverse osmosis", "deep-sea reverse osmosis"),
    ("Target Malaria is developing genetic gene-drive approaches", "Target Malaria is developing gene-drive approaches"),
    (
        "European Dyslexia Association maps wide cross-country gaps in early dyslexia identification across Europe (June 2025)",
        "European Dyslexia Association maps wide gaps in early dyslexia identification across Europe (June 2025)",
    ),
    (
        "Fishing vessel operating at sea in the North Sea (Wikimedia Commons, CC BY 2.0).",
        "Fishing vessel operating in the North Sea (Wikimedia Commons, CC BY 2.0).",
    ),
    (
        "AI image-recognition apps on smartphones diagnose crop problems in seconds and suggest treatments",
        "AI image-recognition apps on smartphones can identify crop problems in seconds and suggest treatments",
    ),
    (
        "75% of the world's industrial fishing vessels are hidden from public tracking systems",
        "75% of the world's industrial fishing vessels were not publicly tracked",
    ),
    (
        "Satellite AI study finds 75% of industrial fishing vessels are hidden from public tracking",
        "Satellite AI study finds 75% of industrial fishing vessels were not publicly tracked",
    ),
    (
        "(Environmental Research Letters, 2022: https://iopscience.iop.org/article/10.1088/1748-9326/ac54cb)",
        "(Environmental Research Letters, 2022)",
    ),
    (
        "PLOS Computational Biology: https://europepmc.org/article/PMC/PMC12061118. Frontiers in Microbiology: https://europepmc.org/article/PMC/PMC12872745.",
        "Sources: PLOS Computational Biology (May 2025) and Frontiers in Microbiology (Jan 2026).",
    ),
    ("A 2025 PMC review of AI early warning systems", "A 2025 iScience review of AI early warning systems"),
    (
        "A June 2025 PMC field comparison of deep-learning laser weeding against herbicides",
        "A June 2025 Pest Management Science field comparison of deep-learning laser weeding against herbicides",
    ),
    (
        "An October 2025 PMC review of robotic rehabilitation for spinal cord injury",
        "An October 2025 Korean Journal of Neurotrauma review of robotic rehabilitation for spinal cord injury",
    ),
    (
        "a 2024 PMC geriatric-care review",
        "a 2024 peer-reviewed geriatric-care review",
    ),
    (
        "A 2025 PMC study of visually impaired smartphone users interacting with multimodal LLMs",
        "A 2025 CHI study of visually impaired smartphone users interacting with multimodal LLMs",
    ),
    (
        "A multidisciplinary analysis in PMC highlights",
        "A multidisciplinary analysis in Toxicon: X highlights",
    ),
    ("(PMC6156023)", "(PLOS ONE, 2018)"),
    ("(PMC13110362)", "(Nature Communications, 2026)"),
    ("(PMC11375782)", "(Environmental Science & Technology, 2024)"),
    ("Imperial College London, PMC12591040", "Imperial College London"),
    ("Medecins Sans Frontieres", "Médecins Sans Frontières"),
    ("Sao Paulo", "São Paulo"),
    ("5,600 Amps", "5,600 amperes"),
    ("nonrevenue water", "non-revenue water"),
    ("acclimatisation", "acclimatization"),
    ("electrolyser", "electrolyzer"),
    ("litres", "liters"),
    ("Sept ", "Sep "),
    ("stage 3-4", "stage 3–4"),
    ("50-70%", "50–70%"),
    ("200 t/yr", "200 metric tons per year"),
    ("30,000 t/yr", "30,000 metric tons per year"),
    ("250,000 tons/year", "250,000 metric tons per year"),
    ("multi-million-tonne", "multi-million-metric-ton"),
    ("million tonnes", "million metric tons"),
    ("per tonne", "per metric ton"),
    ("a tonne of", "a metric ton of"),
    ("What does a tonne of", "What does a metric ton of"),
    ("billions of tons", "billions of metric tons"),
    ("billion tons", "billion metric tons"),
    ("millions of tons", "millions of metric tons"),
    (
        "in FQHCs and rural clinics",
        "in federally qualified health centers (FQHCs) and rural clinics",
    ),
    ("Strict NBIS inspection rules", "Strict National Bridge Inspection Standards (NBIS) inspection rules"),
    ("189 kt of RFNBO hydrogen", "189 kt of renewable fuels of non-biological origin (RFNBO) hydrogen"),
    ("smaller and mid-sized MRFs", "smaller and mid-sized material recovery facilities (MRFs)"),
    ("high MRF retrofit capex", "high material recovery facility (MRF) retrofit capex"),
    ("Heat, drought, salinity and water scarcity", "Heat, drought, salinity, and water scarcity"),
    ("consumers, food producers and the climate", "consumers, food producers, and the climate"),
    ("drinking water, biosolids and industrial waste", "drinking water, biosolids, and industrial waste"),
    ("farmers, the dairy and beef sectors and the climate", "farmers, the dairy and beef sectors, and the climate"),
    ("farmers, farm workers and surrounding ecosystems", "farmers, farm workers, and surrounding ecosystems"),
    ("China, India and Indonesia", "China, India, and Indonesia"),
    ("America, Europe and Australia", "America, Europe, and Australia"),
    ("storage, land and resource", "storage, land, and resource"),
    ("consumers, retailers and the", "consumers, retailers, and the"),
    ("durable, affordable and produced", "durable, affordable, and produced"),
    ("consumers, utilities and manufacturers", "consumers, utilities, and manufacturers"),
    ("refining, fertilizers and chemicals", "refining, fertilizers, and chemicals"),
    ("oil, gas and waste", "oil, gas, and waste"),
    ("builders, cities and the", "builders, cities, and the"),
    ("communities, brands and ecosystems", "communities, brands, and ecosystems"),
    ("cobalt, nickel and copper", "cobalt, nickel, and copper"),
    ("manufacturers, consumers and communities", "manufacturers, consumers, and communities"),
    ("batteries, catalysts and carbon", "batteries, catalysts, and carbon"),
    ("researchers, industry and the", "researchers, industry, and the"),
    ("construction, manufacturing and the", "construction, manufacturing, and the"),
    ("injury, stroke and other", "injury, stroke, and other"),
    ("people, caregivers and care", "people, caregivers, and care"),
    ("accurate, affordable and trusted", "accurate, affordable, and trusted"),
    ("labor-intensive, subjective and sometimes", "labor-intensive, subjective, and sometimes"),
    ("drivers, communities and infrastructure", "drivers, communities, and infrastructure"),
    ("faster, safer and more", "faster, safer, and more"),
    ("Solar, storage and microgrids", "Solar, storage, and microgrids"),
    ("households, cities and the", "households, cities, and the"),
    ("sorting, chemical and mechanical", "sorting, chemical, and mechanical"),
    ("virus, surveillance and contact", "virus, surveillance, and contact"),
    ("influenza, measles and rubella", "influenza, measles, and rubella"),
    ("energy, enzyme and caustic", "energy, enzyme, and caustic"),
    ("Lithium, cobalt, nickel and copper", "Lithium, cobalt, nickel, and copper"),
    ("the US requirement", "the U.S. requirement"),
    ("US 2026 National Policy", "U.S. 2026 National Policy"),
    ("western US states", "western U.S. states"),
    ("US DOE SPARK", "U.S. DOE SPARK"),
    ("of US multifamily", "of U.S. multifamily"),
    ("November 2026 US National Policy", "November 2026 U.S. National Policy"),
    ("customers in the US,", "customers in the U.S.,"),
    ("in the US,", "in the U.S.,"),
]


PERFECT_DAY_FRAGMENT_TITLE = "commercial deliveries expected in Q1 2027"
PERFECT_DAY_MERGED_TITLE = (
    "Perfect Day (precision-fermented beta-lactoglobulin, ProFerm) expects "
    "commercial deliveries in Q1 2027 from its joint plant with Zydus "
    "Lifesciences in Gujarat, India"
)


def note_title_aliases(slug: str, title: str) -> list[str]:
    """Return stored titles that may refer to the same catalog note after review."""
    titles: list[str] = []
    for candidate in (title, polish_text(title)):
        if candidate and candidate not in titles:
            titles.append(candidate)
    for item in NOTE_REWRITES:
        if item["slug"] == slug and item["old_title"] == title:
            new_title = item.get("new_title")
            if new_title and new_title not in titles:
                titles.append(new_title)
    for item in NOTE_REWRITES_V2:
        if item["slug"] != slug:
            continue
        old_titles = item.get("old_titles") or ()
        if title in old_titles or title == item.get("new_title"):
            new_title = item.get("new_title")
            if new_title and new_title not in titles:
                titles.append(new_title)
            for old in old_titles:
                if old not in titles:
                    titles.append(old)
    if title == PERFECT_DAY_FRAGMENT_TITLE and PERFECT_DAY_MERGED_TITLE not in titles:
        titles.append(PERFECT_DAY_MERGED_TITLE)
    return titles


def _norm_note(text: str | None) -> str:
    value = re.sub(r"\s+", " ", text or "").strip()
    return value.rstrip(".").strip().lower()


def note_body_duplicates_heading(title: str | None, content: str | None) -> bool:
    body = (content or "").strip()
    if not body:
        return False
    return _norm_note(title) == _norm_note(body)


def _protect_urls(text: str) -> tuple[str, list[str]]:
    urls: list[str] = []

    def stash(match):
        urls.append(match.group(0))
        return f"\x00URL{len(urls) - 1}\x00"

    return re.sub(r"https?://[^\s)]+", stash, text), urls


def _restore_urls(text: str, urls: list[str]) -> str:
    for i, url in enumerate(urls):
        text = text.replace(f"\x00URL{i}\x00", url)
    return text


# Research's accepted textile bottleneck keeps "tonnes", the unit in the source.
_KEEP_EXACT = frozenset({
    "Old textiles supplied less than 1% of the global fiber market in 2025, "
    "while total fiber production hit a record 139 million tonnes.",
    "Chemical textile recyclers remain stuck between pilot and commercial "
    "scale; recycled textiles supplied less than 1% of the global fiber market "
    "in 2025, while total fiber production hit a record 139 million tonnes "
    "(Textile Exchange, September 2026).",
})


def polish_text(text: str | None) -> str:
    """Apply mechanical copy fixes without rewriting URLs."""
    if not text:
        return text or ""
    if text in _KEEP_EXACT:
        return text
    # Apply URL-bearing replacements before protecting links, then polish the rest.
    for old, new in TEXT_REPLACEMENTS:
        if "http://" in old or "https://" in old:
            if old in text:
                text = text.replace(old, new)
    protected, urls = _protect_urls(text)
    for old, new in TEXT_REPLACEMENTS:
        if "http://" in old or "https://" in old:
            continue
        if old in protected:
            protected = protected.replace(old, new)
    protected = protected.replace("CO2e", "CO₂e").replace("CO2", "CO₂")
    protected = re.sub(r"\btonnes\b", "metric tons", protected)
    protected = re.sub(r"\btonne\b", "metric ton", protected)
    return _restore_urls(protected, urls)


def _tables(conn) -> set[str]:
    from .db import _tables as db_tables

    return db_tables(conn)


def _problem_id(conn, slug: str):
    row = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
    return row[0] if row else None


def _rewrite_notes(conn) -> int:
    updated = 0
    for item in NOTE_REWRITES:
        problem_id = _problem_id(conn, item["slug"])
        if problem_id is None:
            continue
        row = conn.execute(
            "SELECT id, title, content, author FROM research_notes WHERE problem_id = ? AND title = ?",
            (problem_id, item["old_title"]),
        ).fetchone()
        if row is None:
            continue
        new_title = item.get("new_title") or row["title"]
        new_content = item["new_content"] if item.get("new_content") is not None else row["content"]
        new_author = item.get("new_author") or row["author"]
        if (row["title"], row["content"], row["author"]) == (new_title, new_content, new_author):
            continue
        conn.execute(
            "UPDATE research_notes SET title = ?, content = ?, author = ? WHERE id = ?",
            (new_title, new_content, new_author, row["id"]),
        )
        updated += 1
    return updated


def _rewrite_notes_v2(conn) -> int:
    updated = 0
    for item in NOTE_REWRITES_V2:
        problem_id = _problem_id(conn, item["slug"])
        if problem_id is None:
            continue
        row = None
        for old_title in item["old_titles"]:
            row = conn.execute(
                "SELECT id, title, content, author FROM research_notes WHERE problem_id = ? AND title = ?",
                (problem_id, old_title),
            ).fetchone()
            if row is not None:
                break
        if row is None:
            continue
        new_title = item["new_title"]
        new_content = item["new_content"]
        if (row["title"], row["content"]) == (new_title, new_content):
            continue
        conn.execute(
            "UPDATE research_notes SET title = ?, content = ? WHERE id = ?",
            (new_title, new_content, row["id"]),
        )
        updated += 1

    problem_id = _problem_id(conn, AGROCARES_SLUG)
    if problem_id is not None:
        row = conn.execute(
            "SELECT id, title, content FROM research_notes WHERE problem_id = ? AND title = ?",
            (problem_id, AGROCARES_TITLE),
        ).fetchone()
        if row is not None and (row["content"] or "").strip() in AGROCARES_OLD_BODIES:
            conn.execute(
                "UPDATE research_notes SET content = ? WHERE id = ?",
                (AGROCARES_NEW_BODY, row["id"]),
            )
            updated += 1
        elif row is not None and not (row["content"] or "").strip():
            conn.execute(
                "UPDATE research_notes SET content = ? WHERE id = ?",
                (AGROCARES_NEW_BODY, row["id"]),
            )
            updated += 1
    return updated


def _delete_fragments(conn) -> int:
    deleted = 0
    for item in FRAGMENT_DELETES:
        problem_id = _problem_id(conn, item["slug"])
        if problem_id is None:
            continue
        cur = conn.execute(
            "DELETE FROM research_notes WHERE problem_id = ? AND title = ?",
            (problem_id, item["title"]),
        )
        deleted += int(cur.rowcount or 0)
    return deleted


def _polish_table(conn, table: str, columns: tuple[str, ...], id_col: str = "id") -> int:
    if table not in _tables(conn):
        return 0
    updated = 0
    rows = conn.execute(f"SELECT {id_col}, {', '.join(columns)} FROM {table}").fetchall()
    for row in rows:
        changes = {}
        for col in columns:
            old = row[col]
            if old is None:
                continue
            new = polish_text(old)
            if new != old:
                changes[col] = new
        if not changes:
            continue
        assignments = ", ".join(f"{col} = ?" for col in changes)
        conn.execute(
            f"UPDATE {table} SET {assignments} WHERE {id_col} = ?",
            (*changes.values(), row[id_col]),
        )
        updated += 1
    return updated


def _clear_duplicate_bodies(conn) -> int:
    cleared = 0
    rows = conn.execute("SELECT id, title, content FROM research_notes").fetchall()
    for row in rows:
        if note_body_duplicates_heading(row["title"], row["content"]):
            conn.execute("UPDATE research_notes SET content = '' WHERE id = ?", (row["id"],))
            cleared += 1
    return cleared


def _bump_problem_dates(conn) -> int:
    bumped = 0
    problems = conn.execute("SELECT id, updated_at FROM problems").fetchall()
    for problem in problems:
        latest = conn.execute(
            "SELECT MAX(updated_at) AS u, MAX(created_at) AS c FROM research_notes WHERE problem_id = ?",
            (problem["id"],),
        ).fetchone()
        candidates = [problem["updated_at"] or ""]
        if latest:
            candidates.extend([latest["u"] or "", latest["c"] or ""])
        newest = max(candidates)
        if newest and newest > (problem["updated_at"] or ""):
            conn.execute(
                "UPDATE problems SET updated_at = ? WHERE id = ?",
                (newest, problem["id"]),
            )
            bumped += 1
    return bumped


def apply_content_review_fixes(conn) -> list[str]:
    """Rewrite catalog copy and dates in place. Safe to run on every startup."""
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []

    rewritten = _rewrite_notes(conn)
    rewritten += _rewrite_notes_v2(conn)
    deleted = _delete_fragments(conn)
    polished = 0
    polished += _polish_table(conn, "problems", ("title", "description"))
    polished += _polish_table(conn, "research_notes", ("title", "content", "author"))
    if "problem_media" in tables:
        polished += _polish_table(conn, "problem_media", ("caption",))
    if "open_calls" in tables:
        polished += _polish_table(conn, "open_calls", ("title", "brief_hint"))
    cleared = _clear_duplicate_bodies(conn)
    bumped = _bump_problem_dates(conn)

    from .db import _set_meta

    _set_meta(conn, CONTENT_REVIEW_KEY, "done")
    _set_meta(conn, CONTENT_REVIEW_V2_KEY, "done")
    total = rewritten + deleted + polished + cleared + bumped
    if not total:
        return []
    return [
        f"applied content review fixes ({rewritten} notes rewritten, {deleted} fragments merged, "
        f"{polished} rows polished, {cleared} duplicate bodies cleared, {bumped} dates updated)"
    ]


def effective_updated_at(conn, problem) -> str:
    """Latest problem or note timestamp, so the displayed date is never stale."""
    latest = problem["updated_at"] or ""
    row = conn.execute(
        "SELECT MAX(updated_at) AS u, MAX(created_at) AS c FROM research_notes WHERE problem_id = ?",
        (problem["id"],),
    ).fetchone()
    if row:
        for value in (row["u"], row["c"]):
            if value and value > latest:
                latest = value
    return latest
