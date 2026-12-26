"""One-time catalog quality updates: missing media, link-audit fixes, Biosecurity.

These payloads are applied by ``db.backfill_missing_problem_media``,
``db.fix_catalog_link_audit``, and ``db.seed_biosecurity_expansion``. Each step
is tracked in ``schema_meta`` and matches problems by slug so curator edits
are never overwritten. Schema version stays at 6.
"""
from __future__ import annotations

MEDIA_BACKFILL_KEY = "backfill_missing_problem_media_v1"
LINK_AUDIT_KEY = "fix_catalog_link_audit_v1"
BIOSECURITY_SEED_KEY = "seed_biosecurity_expansion_v1"

WORLD_BANK_OLD_URL = (
    "https://www.worldbank.org/en/topic/teachingandlearning/brief/"
    "global-education-evidence-advisory-panel"
)
WORLD_BANK_NEW_URL = (
    "https://www.worldbank.org/en/brief/2021/10/15/"
    "global-education-evidence-advisory-panel"
)
WORLD_BANK_NOTE_TITLE = "Global Education Evidence Advisory Panel smart buys"
WORLD_BANK_SLUG = "foundational-learning-in-low-income-countries"

ID30_SLUG = "detecting-methane-super-emitters-from-space-so-leaks-can-be-fixed"
ID30_OLD_TITLE = (
    "a May 2026 Tanager-1 detection led to repair of a leaking gas pipeline "
    "in Texas. MethaneSAT was lost in 2025"
)
ID30_OLD_URL = (
    "https://www.methanesat.org/project-updates/"
    "results-anomaly-investigation-loss-communication-methanesat"
)
ID30_TEXAS_NOTE = {
    "title": "May 2026 Tanager-1 detection led to repair of a leaking gas pipeline in Texas",
    "note_type": "Existing Work",
    "content": "A May 2026 Tanager-1 detection led to repair of a leaking gas pipeline in Texas.",
    "source_url": (
        "https://www.prnewswire.com/news-releases/"
        "tanager-2-launch-to-scale-up-carbon-mappers-methane-impact-302896690.html"
    ),
    "author": "Human Progress Lab",
}
ID30_METHANESAT_NOTE = {
    "title": "MethaneSAT was lost in 2025",
    "note_type": "Existing Work",
    "content": "MethaneSAT was lost in 2025.",
    "source_url": ID30_OLD_URL,
    "author": "Human Progress Lab",
}

# Local files bundled under app/static/media/. Stored as /static/media/<filename>.
LOCAL_IMAGES_TO_BUNDLE = (
    "/static/media/antibiotic-susceptibility-test.jpg",
    "/static/media/kruonis-pumped-storage-plant.jpg",
    "/static/media/school-reading-time-laos.jpg",
    "/static/media/water-handpump-rural-ghana.jpg",
    "/static/media/direct-air-capture-diagram.jpg",
    "/static/media/wastewater-samples.jpg",
    "/static/media/grocery-produce-section.jpg",
    "/static/media/water-main-repair.jpg",
    "/static/media/dairy-cattle.jpg",
    "/static/media/autonomous-lab-robot-arm.jpg",
    "/static/media/teacher-classroom-laos.jpg",
    "/static/media/speech-waveform-spectrogram.png",
    "/static/media/ghana-satellite-terminal.jpg",
    "/static/media/dna-synthesis-screening-overview.jpg",
    "/static/media/medicinal-chemistry-lab.jpg",
    "/static/media/far-uvc-light-array.jpg",
    "/static/media/nanopore-minion-flow-cell.jpg",
    "/static/media/transdermal-microneedles.png",
)

MEDIA_BACKFILL_13 = [
    {
        "slug": "antimicrobial-resistance",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/antibiotic-susceptibility-test.jpg",
                "caption": (
                    "Antibiotic susceptibility test: bacteria on the left are sensitive "
                    "to the antibiotic discs, while bacteria on the right resist most of "
                    "them (Wikimedia Commons, CC BY-SA 4.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=0LMGQWBdPsI",
                "caption": "WHO: Antimicrobial resistance - World AMR Awareness Week 2024",
            },
        ],
    },
    {
        "slug": "long-duration-energy-storage",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/kruonis-pumped-storage-plant.jpg",
                "caption": (
                    "Kruonis Pumped Storage Plant, Lithuania, a large-scale form of grid "
                    "energy storage (Wikimedia Commons, public domain)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=59nfKYVTzwg",
                "caption": "Long Duration Energy Storage Council: Long Duration Energy Storage 101",
            },
        ],
    },
    {
        "slug": "foundational-learning-in-low-income-countries",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/school-reading-time-laos.jpg",
                "caption": (
                    "Reading time at a primary school in rural Laos, part of an effort to "
                    "improve literacy where many children still struggle to read a sentence "
                    "(Wikimedia Commons, CC BY-SA 3.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=MBZQo7IeseE",
                "caption": "Pratham Education Foundation: Teaching at the Right Level",
            },
        ],
    },
    {
        "slug": "safe-drinking-water-and-sanitation-access",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/water-handpump-rural-ghana.jpg",
                "caption": (
                    "Villagers collecting water from a handpump in rural Ghana "
                    "(Wikimedia Commons, CC BY-SA 4.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=fEQ0pDMN3ow",
                "caption": "UNICEF: Unsafe water, hygiene and sanitation",
            },
        ],
    },
    {
        "slug": "carbon-dioxide-removal-at-scale",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/direct-air-capture-diagram.jpg",
                "caption": (
                    "Diagram of how direct air capture draws in air, captures CO2 on "
                    "filters, and stores it or turns it into other products "
                    "(Wikimedia Commons, CC BY 4.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=1rAR7PSLUHY",
                "caption": "Climeworks: How does direct air capture remove CO2?",
            },
        ],
    },
    {
        "slug": "pandemic-early-detection-and-rapid-response",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/wastewater-samples.jpg",
                "caption": (
                    "Collecting wastewater samples for laboratory analysis, the basis of "
                    "wastewater surveillance (Wikimedia Commons, CC BY 2.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=G4PN7rXHEWY",
                "caption": "CDC: How Wastewater (Sewage) Monitoring Works",
            },
        ],
    },
    {
        "slug": "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/grocery-produce-section.jpg",
                "caption": (
                    "Fresh produce displays in a grocery store, where demand forecasting "
                    "can reduce fresh-food waste (Wikimedia Commons, CC0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=V3DUHj2fpnM",
                "caption": "Afresh: How AI Will Improve Perimeter Profits & Reduce Food Waste",
            },
        ],
    },
    {
        "slug": "finding-and-fixing-hidden-leaks-in-urban-water-networks",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/water-main-repair.jpg",
                "caption": (
                    "Excavation to repair a water main (NPS / Jacob W. Frank, public "
                    "domain, via Wikimedia Commons)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=DG2g7LAgvss",
                "caption": "Sydney Water: Acoustic sensors helping Sydney Water detect leaks",
            },
        ],
    },
    {
        "slug": "cutting-methane-emissions-from-cattle-with-feed-additives",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/dairy-cattle.jpg",
                "caption": (
                    "Dairy cattle on a small farm in western Maryland "
                    "(Wikimedia Commons, public domain)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=92oQ-S5XkAY",
                "caption": "dsm-firmenich: Bovaer - The proven solution for methane reduction",
            },
        ],
    },
    {
        "slug": "discovering-useful-new-materials-faster-with-ai-and-autonomous-labs",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/autonomous-lab-robot-arm.jpg",
                "caption": (
                    "Robot arm handling powders in the sample-preparation station of an "
                    "autonomous laboratory for synthesizing novel materials (still from "
                    "Wikimedia Commons video, CC BY 4.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=RLO4sfK37w4",
                "caption": "Berkeley Lab: Robots and AI hunt for new materials at A-Lab",
            },
        ],
    },
    {
        "slug": "reducing-teacher-workload-with-ai-lesson-planning-assistants",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/teacher-classroom-laos.jpg",
                "caption": (
                    "Teacher with pupils in a primary school classroom in northern Laos "
                    "(Wikimedia Commons, public domain)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=e6klHkAY2OA",
                "caption": "Oak National Academy: How Oak National Academy helps teachers",
            },
        ],
    },
    {
        "slug": "making-speech-technology-work-for-low-resource-languages",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/speech-waveform-spectrogram.png",
                "caption": (
                    "Speech waveform, spectrogram and phonetic transcription, the signals "
                    "speech recognition models learn from (Wikimedia Commons, LGPL)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=rPGPRMRkyZ4",
                "caption": "Microsoft Research: Paza - Speech Recognition in African Languages",
            },
        ],
    },
    {
        "slug": "connecting-remote-schools-and-communities-to-reliable-internet",
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/ghana-satellite-terminal.jpg",
                "caption": (
                    "VSAT satellite terminal installed by the SEND foundation to improve "
                    "connectivity in Salaga, Ghana (Wikimedia Commons, CC BY 2.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=2j6vOw2y4y8",
                "caption": (
                    "Department of ICT Philippines: Internet Access Via Low Earth Orbit "
                    "Satellites (PIALEOS) for Remote Public Schools"
                ),
            },
        ],
    },
]

# URL replacements keyed by problem slug and the exact current note title + URL.
# Swaps list both directions; each UPDATE matches the old URL so a half-applied
# swap cannot clobber the other row.
LINK_AUDIT_URL_FIXES = [
    {
        "slug": "making-animal-free-dairy-proteins-at-scale-through-precision-fermentation",
        "title": "commercial deliveries expected in Q1 2027",
        "old_url": (
            "https://agfundernews.com/perfect-day-says-gujarat-facility-on-track-for-2026-start-2027-ramp-up-for-recombinant-whey-protein"
        ),
        "new_url": (
            "https://www.greenqueen.com.hk/perfect-day-precision-fermentation-animal-free-dairy-whey-protein/"
        ),
    },
    {
        "slug": "breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing",
        "title": (
            "Indian Council of Agricultural Research (ICAR): genome-edited rice "
            "varieties DRR Dhan 100 (Kamala) and Pusa Rice DST1"
        ),
        "old_url": (
            "https://www.thehindubusinessline.com/blexplainer/"
            "indias-gene-edited-rice-is-ready-for-the-fields-what-you-need-to-know/"
            "article71359368.ece"
        ),
        "new_url": "https://iari.res.in/files/Latest-News/ICAR_Genome_Edited_Rice_04052025.pdf",
    },
    {
        "slug": "breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing",
        "title": "Pusa Rice DST1 was set for commercial production in the 2026 rabi season",
        "old_url": "https://iari.res.in/files/Latest-News/ICAR_Genome_Edited_Rice_04052025.pdf",
        "new_url": (
            "https://www.thehindubusinessline.com/blexplainer/"
            "indias-gene-edited-rice-is-ready-for-the-fields-what-you-need-to-know/"
            "article71359368.ece"
        ),
    },
    {
        "slug": "diagnosing-crop-pests-and-diseases-for-smallholder-farmers-with-smartphone-ai",
        "title": "Virtual Agronomist",
        "old_url": "https://plantvillage.psu.edu/",
        "new_url": "https://www.isda-africa.com/virtual-agronomist/",
    },
    {
        "slug": "demonstrating-net-energy-fusion-power-for-clean-firm-electricity",
        "title": "ITER and national fusion programs",
        "old_url": "https://blog.cfs.energy/how-cfs-will-rev-up-our-sparc-tokamak-for-its-q1-fusion-moment/",
        "new_url": "https://www.iter.org/",
    },
    {
        "slug": "making-clean-firm-power-widely-available-with-enhanced-geothermal-systems",
        "title": "Google power purchase agreements with Fervo",
        "old_url": (
            "https://fervoenergy.com/fervo-energy-declares-commercial-operation-at-cape-station-ahead-of-schedule-leading-the-race-for-next-generation-geothermal-energy/"
        ),
        "new_url": "https://ir.fervoenergy.com/news-releases/news-release-details/fervo-energy-and-google-sign-396-mw-ppa",
    },
    {
        "slug": "building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy",
        "title": "other advanced reactor developers such as TerraPower",
        "old_url": "https://www.kairospower.com/updates/kairos-power-breaks-ground-on-hermes-2-demonstration-plant",
        "new_url": "https://www.terrapower.com/",
    },
    {
        "slug": "detecting-wildfires-early-enough-to-stop-them-from-spreading",
        "title": "ALERTCalifornia camera network (UC San Diego)",
        "old_url": "https://apnews.com/article/ai-wildfire-detection-cameras-194656fe63ea89dbc4661eaf8b79f6bb",
        "new_url": "https://alertcalifornia.org/technology/",
    },
    {
        "slug": "detecting-wildfires-early-enough-to-stop-them-from-spreading",
        "title": "Pano AI camera systems used by western US states and communities",
        "old_url": "https://alertcalifornia.org/technology/",
        "new_url": "https://apnews.com/article/ai-wildfire-detection-cameras-194656fe63ea89dbc4661eaf8b79f6bb",
    },
    {
        "slug": "warning-vulnerable-people-about-dangerous-heat-before-it-strikes",
        "title": (
            "research showing heat-health emergencies can be forecast at least a "
            "week ahead (Nature Medicine, 2025)"
        ),
        "old_url": "https://wmo.int/themes/extreme-heat",
        "new_url": "https://www.nature.com/articles/s41591-025-04123-6",
    },
    {
        "slug": "producing-low-carbon-cement-and-concrete-at-commercial-scale",
        "title": "Brimstone had its $189M DOE award reinstated in Dec 2026 for a phased scale-up",
        "old_url": (
            "https://www.energy.gov/cmei/oced/industrial-demonstrations-program-selected-and-awarded-projects-cement-and-concrete"
        ),
        "new_url": (
            "https://www.morningstar.com/news/business-wire/20261220860017/"
            "brimstone-announces-that-doe-restored-189m-award"
        ),
    },
    {
        "slug": "producing-low-carbon-cement-and-concrete-at-commercial-scale",
        "title": "DOE-backed calcined clay project at Roanoke Cement",
        "old_url": (
            "https://www.morningstar.com/news/business-wire/20261220860017/"
            "brimstone-announces-that-doe-restored-189m-award"
        ),
        "new_url": (
            "https://www.energy.gov/cmei/oced/industrial-demonstrations-program-selected-and-awarded-projects-cement-and-concrete"
        ),
    },
    {
        "slug": "discovering-useful-new-materials-faster-with-ai-and-autonomous-labs",
        "title": "Google DeepMind GNoME",
        "old_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC11044265/",
        "new_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC10700131/",
    },
    {
        "slug": "making-steel-without-coal-using-green-hydrogen",
        "title": "SSAB/HYBRIT fossil-free steel",
        "old_url": "https://ourclimate.org/stegra-green-steel-boden-plant-status/",
        "new_url": "https://www.hybritdevelopment.se/en/",
    },
    {
        "slug": "producing-nitrogen-fertilizer-with-low-carbon-ammonia",
        "title": "UNIDO green ammonia for low-carbon fertilizer report (2026)",
        "old_url": "https://www.agora-industry.org/data-tools/global-green-fertiliser-tracker-1",
        "new_url": (
            "https://hydrogen.unido.org/publication/"
            "green-ammonia-low-carbon-fertilizer-production-case-studies-north-africa"
        ),
    },
    {
        "slug": "inspecting-aging-bridges-and-roads-faster-and-more-consistently",
        "title": "autonomous UAV inspection research for steel railway bridges",
        "old_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC13809203/",
        "new_url": "https://www.nature.com/articles/s41598-026-68249-4",
    },
    {
        "slug": "decarbonizing-heating-with-heat-pumps-and-cleaner-district-heating",
        "title": "IEA Heat Pump Monitor 2026",
        "old_url": (
            "https://www.helen.fi/en/news/2026/"
            "eiranrannassa-kaynnistyi-uuden-teknologian-lampopumppulaitos--lampoa-talteen-jopa-5-asteisesta-vedesta"
        ),
        "new_url": "https://www.iea.org/reports/heat-pump-monitor-2026",
    },
]


def biosecurity_description(problem: dict) -> str:
    """Keep the catalog description crisp and append existing work once."""
    description = (problem.get("description") or "").strip()
    existing = (problem.get("existing_work") or "").strip()
    if not existing:
        return description
    paragraph = "Existing work: " + existing.rstrip(".") + "."
    if paragraph in description or existing in description:
        return description
    if description:
        return description + "\n\n" + paragraph
    return paragraph


BIOSECURITY_EXPANSION_5 = [
    {
        "title": "Screening synthetic DNA orders to prevent the misuse of dangerous pathogens",
        "slug": "screening-synthetic-dna-orders-to-prevent-the-misuse-of-dangerous-pathogens",
        "description": (
            "DNA synthesis lets scientists build vaccines, diagnostics, and medicines quickly, "
            "but the same service could be misused to recreate dangerous pathogens; everyone "
            "benefits if orders are checked without slowing legitimate research. Free screening "
            "tools such as IBBIS's Common Mechanism and SecureDNA exist, yet the Global DNA "
            "Synthesis Map found that only about 10% of custom nucleic acid providers could be "
            "confirmed to screen, and the US requirement for federally funded buyers to use "
            "certified suppliers does not take effect until 2027. Progress means verifiable "
            "customer and sequence screening becoming the default for commercial synthesis and "
            "benchtop synthesizers worldwide, including for AI-designed sequences that list-based "
            "checks may miss."
        ),
        "existing_work": (
            "IBBIS Common Mechanism (Commec) open-source screening tool; SecureDNA free "
            "privacy-preserving screening; International Gene Synthesis Consortium Harmonized "
            "Screening Protocol; US 2026 National Policy for Nucleic Acid Synthesis Screening "
            "(NSTM-6); Global DNA Synthesis Map (IBBIS)"
        ),
        "domain": "Biosecurity",
        "status": "In Progress",
        "priority": "High",
        "stage": "Piloting",
        "progress": 30,
        "research_notes": [
            {
                "title": "Screening adoption is low and hard to verify across a global industry",
                "note_type": "Research Note",
                "content": (
                    "The Global DNA Synthesis Map estimates around 600 companies worldwide provide "
                    "customized nucleic acids. It found that approximately 10% of custom nucleic "
                    "acid providers were confirmed to conduct some form of customer or sequence "
                    "screening; the authors stress this measures confirmed adoption, not proof that "
                    "the rest do not screen. It also reports that no country had enacted a standalone "
                    "legal requirement for commercial providers to screen all domestic orders, and "
                    "that awareness of screening among providers and users is low-to-moderate in "
                    "several country studies. Caveat: unverified does not mean absent, so the real "
                    "adoption rate is uncertain."
                ),
                "source_url": "https://globalsynthesismap.bio/report2026",
                "author": "IBBIS (Global DNA Synthesis Map)",
            },
            {
                "title": "US moves from self-attestation to verified screening, phased in during 2027",
                "note_type": "Existing Work",
                "content": (
                    "The November 2026 US National Policy for Nucleic Acid Synthesis Screening "
                    "(NSTM-6) requires recipients of federal life sciences funding to buy synthetic "
                    "nucleic acids and benchtop synthesis equipment only from suppliers that use "
                    "screeners verified against NIST standards. Suppliers must pass orders of "
                    "sequences 50 nucleotides or longer to a verified screener, and adherent benchtop "
                    "equipment must not start synthesis without a valid screener authorization. The "
                    "memo sets NIST standards within 90 days and an HHS list of adherent suppliers "
                    "within 160 days, with procurement requirements at 250 days (nucleic acids) and "
                    "340 days (benchtop equipment). Until full implementation, the earlier frameworks "
                    "remain in effect. The policy applies to federally funded customers in the US, so "
                    "global coverage still depends on other countries and voluntary adoption."
                ),
                "source_url": "https://whitehouse.gov/wp-content/uploads/2026/11/NSTM-6-NASS-Policy.pdf",
                "author": "The White House (OSTP)",
            },
            {
                "title": "Free, open-source screening tools lower the cost of checking orders",
                "note_type": "Organization",
                "content": (
                    "IBBIS built the Common Mechanism (Commec), a free, open-source tool meant as a "
                    "global baseline for synthesis screening. IBBIS says it supports compliance with "
                    "requirements in over 50 countries, screens each sequence in under a second, runs "
                    "locally so customer sequences are not sent to IBBIS, and is designed to be more "
                    "resilient to AI-generated and chimeric sequences. SecureDNA separately offers "
                    "free, cryptographically privacy-preserving screening. Open tools make screening "
                    "feasible for smaller providers, but adoption and independent performance testing "
                    "remain the bottleneck."
                ),
                "source_url": "https://ibbis.bio/our-work/common-mechanism/",
                "author": "IBBIS",
            },
        ],
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/dna-synthesis-screening-overview.jpg",
                "caption": (
                    "The three parts of DNA synthesis screening: customer screening, sequence "
                    "screening, and follow-up screening (Wikimedia Commons, CC BY 4.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=_ykml6nmXmQ",
                "caption": (
                    "Nuclear Threat Initiative: IBBIS & the International Common Mechanism for "
                    "DNA Synthesis Screening"
                ),
            },
        ],
    },
    {
        "title": "Developing broad-spectrum antivirals ready for the next viral outbreak",
        "slug": "developing-broad-spectrum-antivirals-ready-for-the-next-viral-outbreak",
        "description": (
            "When a new virus emerges, vaccines take months, and most approved antivirals work "
            "against only one virus, such as SARS-CoV-2, influenza, or HIV; patients and health "
            "systems need oral drugs that work across whole viral families and can be stockpiled "
            "in advance. The INTREPID Alliance's January 2026 landscape found ongoing clinical "
            "antiviral evaluations for only 6 of 14 priority viral families, and three families "
            "had no clinical or preclinical candidates at all. Progress means safe, oral, broadly "
            "active antivirals that are clinically tested and stockpiled before an outbreak, "
            "covering the viral families most likely to cause epidemics."
        ),
        "existing_work": (
            "NIAID Antiviral Drug Discovery (AViDD) Centers; READDI (Rapidly Emerging Antiviral "
            "Drug Development Initiative); INTREPID Alliance antiviral landscape; BARDA Smart "
            "Antiviral Prize"
        ),
        "domain": "Biosecurity",
        "status": "Researching",
        "priority": "High",
        "stage": "Researching",
        "progress": 25,
        "research_notes": [
            {
                "title": "Most priority viral families still lack clinical-stage antivirals",
                "note_type": "Research Note",
                "content": (
                    "The INTREPID Alliance's 5th edition antiviral landscape (data as of January 2026) "
                    "reports that only 6 of 14 priority viral families had ongoing clinical evaluations, "
                    "covering 8 viral disease indications, while 11 of 14 had preclinical evaluations. "
                    "Adenoviridae, Hantaviridae, and Peribunyaviridae had no clinical or preclinical "
                    "evaluations. There were 3 new influenza antiviral approvals and none for COVID-19, "
                    "and the report notes a continuing gap in phase-2-ready antivirals outside COVID-19 "
                    "and influenza. It also notes growing efforts to test existing compounds for activity "
                    "against additional viruses."
                ),
                "source_url": (
                    "https://www.intrepidalliance.org/wp-content/uploads/2026/05/"
                    "Antiviral-Clinical-and-Preclinical-Development-Landscape-5th-Edition_5.12.26.pdf"
                ),
                "author": "INTREPID Alliance",
            },
            {
                "title": "AViDD Centers produced mostly preclinical candidates",
                "note_type": "Existing Work",
                "content": (
                    "In May 2022 NIAID awarded $577 million to establish nine Antiviral Drug Discovery "
                    "(AViDD) Centers for Pathogens of Pandemic Concern. INTREPID Alliance's July 2026 "
                    "assessment, based on public information and center input as of September 2025, "
                    "counted 21 AViDD compounds: 20 preclinical and 1 clinical (Phase 1). Most targeted "
                    "coronaviruses, with a few for Ebola, dengue, Zika, Crimean-Congo hemorrhagic fever, "
                    "measles, and enteroviruses. INTREPID notes the count likely underestimates output "
                    "because some candidates are undisclosed, and says sustained investment is needed to "
                    "reach the 100 Days Mission."
                ),
                "source_url": (
                    "https://www.intrepidalliance.org/wp-content/uploads/2026/07/"
                    "IA-AViDD-Center_Deep-Dive-Summary_7.16.26.pdf"
                ),
                "author": "INTREPID Alliance",
            },
            {
                "title": "READDI is pursuing host-directed drugs against whole coronavirus families",
                "note_type": "Organization",
                "content": (
                    "READDI, based in North Carolina's Research Triangle, develops small-molecule "
                    "antivirals intended to work against entire virus families. As of August 2025 its "
                    "Forethought team, with UNC-Chapel Hill, Duke, NC Central, and RTI International, "
                    "was optimizing a hit compound against a validated host-cell target for coronaviruses "
                    "and had started a second campaign on a backup target that may apply to other virus "
                    "families. Both campaigns were being driven toward investigational new drug (IND) "
                    "status, so these candidates are still preclinical."
                ),
                "source_url": "https://readdi.org/stories/readdi-forethought-team-advances-drug-discovery-campaigns/",
                "author": "READDI",
            },
        ],
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/medicinal-chemistry-lab.jpg",
                "caption": (
                    "A chemist at work in the medicinal chemistry lab at NIH's National Center for "
                    "Advancing Translational Sciences (Wikimedia Commons, public domain)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=5jtNHFv7fiA",
                "caption": (
                    "Scripps Research: Panel Discussion: Pandemic Preparedness: Antiviral Medicines "
                    "for the Next Big Threat"
                ),
            },
        ],
    },
    {
        "title": "Making indoor air safer with far-UVC light that inactivates airborne pathogens",
        "slug": "making-indoor-air-safer-with-far-uvc-light-that-inactivates-airborne-pathogens",
        "description": (
            "Many respiratory infections, including influenza, tuberculosis, and COVID-19, spread "
            "through indoor air, and measures like masks and ventilation depend on people and "
            "buildings; occupants of schools, care homes, clinics, and transit would benefit from "
            "protection that works continuously in the background. Far-UVC light at 222 nm "
            "inactivates airborne microbes and is strongly absorbed by the outer layers of skin "
            "and eyes, and a room-sized chamber study measured large reductions in airborne "
            "bacteria, but high-quality trials showing fewer infections in real occupied spaces "
            "are still lacking. Progress means well-designed randomized trials showing fewer "
            "infections, agreed safety and ozone standards, and affordable installations in "
            "high-risk indoor spaces."
        ),
        "existing_work": (
            "Blueprint Biosecurity Far-UVC Blueprint (2025); room-scale chamber studies of 222 nm "
            "inactivation; six-month nonrandomized far-UVC trial in Danish long-term care "
            "facilities (2026); cluster-randomized PRiVII trial in long-term care"
        ),
        "domain": "Biosecurity",
        "status": "In Progress",
        "priority": "Medium",
        "stage": "Piloting",
        "progress": 30,
        "research_notes": [
            {
                "title": "Room-scale chamber data show strong airborne inactivation",
                "note_type": "Paper",
                "content": (
                    "In a room-sized chamber ventilated at 3 air changes per hour, five filtered 222 nm "
                    "KrCl sources reduced steady-state aerosolized Staphylococcus aureus by 98.4%, "
                    "equivalent to about 184 additional air changes per hour. This was achieved at "
                    "irradiances within ACGIH threshold limit values for skin over an 8-hour exposure. "
                    "The authors note far-UVC is likely more effective against common airborne viruses "
                    "such as SARS-CoV-2 than against bacteria. Chamber results do not by themselves show "
                    "fewer infections in real buildings."
                ),
                "source_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC8943125/",
                "author": "Ewan Eadie and colleagues, Scientific Reports (2022)",
            },
            {
                "title": "Blueprint Biosecurity sets out what is needed before wide adoption",
                "note_type": "Organization",
                "content": (
                    "Blueprint Biosecurity's Far-UVC Blueprint lists four urgent priorities: establish "
                    "how installations must be designed to suppress airborne transmission, identify "
                    "biological effects that differ from solar UV and conventional germicidal UV, "
                    "understand unintended air-quality impacts such as ozone and how to mitigate them, "
                    "and obtain high-quality evidence of real-world effectiveness, ideally from "
                    "cluster-randomized trials. The report frames far-UVC as a passive, always-on layer "
                    "that could be deployed before an outbreak."
                ),
                "source_url": (
                    "https://blueprintbiosecurity.org/wp-content/uploads/2026/03/"
                    "Blueprint-for-Far-UVC-V1.0-9.22.25-1-4.pdf"
                ),
                "author": "Blueprint Biosecurity",
            },
            {
                "title": "Early care-home trial is encouraging but not randomized",
                "note_type": "Paper",
                "content": (
                    "A six-month, nonrandomized, controlled phase II trial in 12 Danish long-term care "
                    "facilities (635 residents, November 2024 to April 2025) compared usual care with "
                    "far-UVC. Facilities with far-UVC in common rooms had an adjusted incidence rate "
                    "ratio of 0.12 (95% CI 0.04-0.34) for hospital-treated infections, while facilities "
                    "with lamps in both common and residents' rooms had 0.69 (95% CI 0.23-2.07), a "
                    "result that was not statistically significant. The authors call the findings "
                    "preliminary until confirmed by a randomized controlled trial. The inconsistent "
                    "results between the two intervention arms are a reason for caution."
                ),
                "source_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC13237172/",
                "author": "Antimicrobial Stewardship & Healthcare Epidemiology (2026)",
            },
        ],
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/far-uvc-light-array.jpg",
                "caption": (
                    "An array of four far-UVC lights installed in an indoor event space in Cambridge, "
                    "Massachusetts (Wikimedia Commons, CC BY-SA 4.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=TWNDl336EZo",
                "caption": "CBS Evening News: How Far-UVC light could be key in curbing the next airborne pandemic",
            },
        ],
    },
    {
        "title": "Diagnosing unknown infections fast with pathogen-agnostic tests near the patient",
        "slug": "diagnosing-unknown-infections-fast-with-pathogen-agnostic-tests-near-the-patient",
        "description": (
            "Many patients with fever or severe infection never get a clear diagnosis because "
            "standard tests only look for pathogens clinicians already suspect, which delays the "
            "right treatment and can hide a new pathogen; patients, clinicians, and outbreak "
            "responders would benefit from tests that can detect any pathogen. CRISPR-based tests "
            "such as SHERLOCK and DETECTR showed rapid detection is possible, and metagenomic "
            "sequencing can identify unexpected organisms, but sequencing is still mostly confined "
            "to specialized labs because of cost, turnaround time, and hard-to-interpret results. "
            "Progress means affordable, validated tests usable near the patient that identify known "
            "and novel pathogens within hours and reliably separate the cause of illness from "
            "incidental findings."
        ),
        "existing_work": (
            "CRISPR diagnostics SHERLOCK (Sherlock Biosciences) and DETECTR (Mammoth Biosciences), "
            "both authorized for SARS-CoV-2 under FDA emergency use; clinical metagenomic sequencing "
            "in reference and hospital labs; portable nanopore sequencing; FDA Microbiology Devices "
            "Panel review of pathogen-agnostic sequencing (November 2026); FIND/WHO target product "
            "profiles for multiplex febrile illness tests"
        ),
        "domain": "Biosecurity",
        "status": "In Progress",
        "priority": "High",
        "stage": "Prototyping",
        "progress": 30,
        "research_notes": [
            {
                "title": "FDA advisers back pathogen-agnostic sequencing, with caveats",
                "note_type": "Existing Work",
                "content": (
                    "On November 19, 2026, FDA's Microbiology Devices Panel discussed pathogen-agnostic "
                    "sequencing (PAS), which sequences genetic material in a specimen without targeting "
                    "a suspected pathogen, for emergency preparedness and response. Healio reported that "
                    "the panel supported further implementation with appropriate safeguards and saw value "
                    "for early identification of outbreaks. Panelists and agency staff also flagged "
                    "drawbacks: false positives or negatives, long turnaround times, complex results, "
                    "limited taxonomic resolution, cost for resource-limited labs, and validation methods "
                    "built for targeted assays. This is advisory input, not an approval of any specific test."
                ),
                "source_url": (
                    "https://www.healio.com/news/infectious-disease/20261120/"
                    "fda-advisors-support-pathogenagnostic-sequencing-to-detect-emerging-infectious-diseases"
                ),
                "author": "Healio",
            },
            {
                "title": "CRISPR diagnostics are promising but not yet widely adopted in clinics",
                "note_type": "Paper",
                "content": (
                    "A 2025 perspective in ACS Synthetic Biology notes that PCR and sequencing transformed "
                    "diagnostics but remain limited by cost, sophisticated equipment, and trained personnel. "
                    "It describes CRISPR/Cas sensing, including SHERLOCK and DETECTR, which detected "
                    "SARS-CoV-2 with high sensitivity and specificity during the pandemic, as a promising "
                    "new approach, while noting that widespread clinical adoption remains limited and that "
                    "technological and regulatory hurdles must still be addressed. CRISPR tests are "
                    "programmable but still targeted, so they complement rather than replace truly "
                    "pathogen-agnostic sequencing."
                ),
                "source_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC11854988/",
                "author": "ACS Synthetic Biology (2025)",
            },
            {
                "title": "Severe fever without a known cause is a common diagnostic gap",
                "note_type": "Research Note",
                "content": (
                    "WHO and FIND's target product profile for a multiplex multi-analyte diagnostic "
                    "platform notes that fever is one of the most common reasons for hospital admission "
                    "in low-resource settings, and that among the millions of patients Medecins Sans "
                    "Frontieres sees each year, severe febrile illness without a known source is frequent. "
                    "The profile sets requirements for tests intended to guide management of individual "
                    "patients with fever, including use by minimally skilled health workers in the optimal "
                    "case."
                ),
                "source_url": "https://www.who.int/publications/m/item/TPP_20180327",
                "author": "World Health Organization / FIND",
            },
        ],
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/nanopore-minion-flow-cell.jpg",
                "caption": (
                    "Loading a sample onto the flow cell of a portable Oxford Nanopore MinION sequencer, "
                    "a device used for field and clinical sequencing (Wikimedia Commons, CC BY-SA 4.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=Zq9At7E6PnM",
                "caption": (
                    "UCSF Department of Medicine: Metagenomic Next-Generation Sequencing: Updates on "
                    "A Cutting-Edge Diagnostic Tool"
                ),
            },
        ],
    },
    {
        "title": "Getting outbreak vaccines to people faster with heat-stable, needle-free, and mucosal vaccines",
        "slug": "getting-outbreak-vaccines-to-people-faster-with-heat-stable-needle-free-vaccines",
        "description": (
            "Even when an outbreak vaccine is designed quickly, cold-chain storage, needles, and "
            "trained staff slow delivery, especially in remote or low-resource areas; people at risk "
            "in outbreaks would benefit from vaccines that are stable without freezers, easy to "
            "administer, and ideally able to block infection at the airway. CEPI's 100 Days Mission "
            "aims for vaccines ready for initial authorization within 100 days of a pathogen being "
            "identified, and in the 2026 Bundibugyo ebolavirus outbreak vaccine candidates entered "
            "Phase 1 trials 80 days after the first reported case, yet no Bundibugyo vaccine was "
            "approved by day 100. Progress means outbreak vaccines that can be authorized within 100 "
            "days and delivered without ultra-cold storage or needles, with mucosal vaccines shown "
            "to reduce infection and transmission."
        ),
        "existing_work": (
            "CEPI 100 Days Mission; Vaxxas high-density microarray patch with CEPI and SK bioscience "
            "for thermostable mRNA vaccines; intranasal and inhaled COVID-19 vaccines licensed in "
            "some countries"
        ),
        "domain": "Biosecurity",
        "status": "In Progress",
        "priority": "High",
        "stage": "Prototyping",
        "progress": 30,
        "research_notes": [
            {
                "title": "Bundibugyo response was faster than ever, but no vaccine was approved by day 100",
                "note_type": "Existing Work",
                "content": (
                    "CEPI reported in August 2026 that, in the Bundibugyo ebolavirus outbreak in the DRC, "
                    "it issued first vaccine-development contracts within two weeks and funded three "
                    "partners using different vaccine technologies. The first participants in Phase 1 "
                    "trials were dosed 80 days after the first Bundibugyo case was reported, compared "
                    "with more than twice as long in the 2014-16 West Africa Ebola epidemic. At the "
                    "100-day mark there was still no approved vaccine specifically against Bundibugyo "
                    "virus, surveillance and contact tracing were not robust enough to support rollout, "
                    "and CEPI said it needed US$128 million in emergency funding to keep late-stage "
                    "trials on track."
                ),
                "source_url": "https://cepi.net/100-days-bundibugyo-emergency-unprecedented-speed-still-not-enough",
                "author": "CEPI",
            },
            {
                "title": "Microarray patches kept an mRNA vaccine stable outside the fridge in preclinical tests",
                "note_type": "Organization",
                "content": (
                    "CEPI has worked with Vaxxas since January 2023 on needle-free high-density microarray "
                    "patches that carry dried vaccine into the skin. In an extension with SK bioscience, a "
                    "patch version of an mRNA vaccine candidate stayed stable and immunogenic in preclinical "
                    "studies for 12 months at up to 25 degrees Celsius and three months at 40 degrees Celsius, "
                    "beating the original goal of 12 months at fridge temperature. These results still need "
                    "to hold up in human trials. Vaxxas has completed six early-stage clinical studies of "
                    "patch vaccines against seasonal and pandemic influenza, measles and rubella, and COVID-19."
                ),
                "source_url": (
                    "https://cepi.net/innovations-for-impact/"
                    "making-vaccines-anyone-anywhere-heat-stable-needle-free-patch"
                ),
                "author": "CEPI",
            },
            {
                "title": "Licensed intranasal COVID-19 vaccines have not yet shown strong mucosal protection",
                "note_type": "Paper",
                "content": (
                    "A 2026 review in npj Vaccines reports that four vector-based and one adjuvanted "
                    "protein-based intranasal or inhaled COVID-19 vaccines have been licensed and shown to "
                    "be safe, but their ability to induce strong protective mucosal immunity in humans "
                    "remains to be improved. It points to diversifying platforms, improving delivery, and "
                    "defining mucosal correlates of protection as priorities. So mucosal vaccines are a "
                    "promising route to blocking infection and transmission, but that benefit is not yet "
                    "demonstrated."
                ),
                "source_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC13350952/",
                "author": "npj Vaccines (2026)",
            },
        ],
        "media": [
            {
                "media_type": "image",
                "url": "/static/media/transdermal-microneedles.png",
                "caption": (
                    "How a microneedle patch delivers into the upper skin layers compared with a "
                    "conventional syringe needle (Wikimedia Commons, CC BY-SA 3.0)."
                ),
            },
            {
                "media_type": "video",
                "url": "https://www.youtube.com/watch?v=dG22kR6eQbo",
                "caption": (
                    "International Society for Vaccines: Vaxxas' High Density Micro-Projection Array "
                    "Patch - Delivering the Future of Needle-Free Vaccination"
                ),
            },
        ],
    },
]
