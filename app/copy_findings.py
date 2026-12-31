"""Dated, sourced copy fixes for five existing problem pages.

Fresh databases seed the updated catalog text. Existing production databases
still hold the previous wording, so this module rewrites matching rows once.
``copy_shareable_findings_v4`` is checked first: if the marker exists, the
migration returns immediately and does not run again on startup.

Each of the five problems is handled on its own. A missing problem is skipped
and the others still update. The marker is written after that pass.

Notes are replaced, rewritten, or deleted only when the title, text, source
URL, author, and type all equal the original seeded values. Content review
cleared the duplicate care-robot bodies to an empty string, so an otherwise
exact original care-robot note with that cleared empty body is treated as the
same original note. Edited notes and curator-added notes are left untouched.

When an exact original note is deleted, corrections that pointed at it are
repointed to the replacement note so ``note_id`` is not left NULL. If no
replacement note exists, the original note is kept.

Compatible with SQLite and PostgreSQL.
"""
from __future__ import annotations

COPY_FINDINGS_KEY = "copy_shareable_findings_v4"
COPY_FINDINGS_V1_KEY = "copy_shareable_findings_v1"
COPY_FINDINGS_V2_KEY = "copy_shareable_findings_v2"
COPY_FINDINGS_V3_KEY = "copy_shareable_findings_v3"

ROAD_SLUG = (
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits"
)
CARE_SLUG = "supporting-overstretched-elder-care-workers-with-care-robots"
CERVICAL_SLUG = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
CORAL_SLUG = "restoring-heat-resilient-coral-reefs-at-scale-to-protect-coastal-communities"
ELECTRICITY_SLUG = "bringing-affordable-electricity-to-people-without-power"

TARGET_SLUGS = (ROAD_SLUG, CARE_SLUG, CERVICAL_SLUG, CORAL_SLUG, ELECTRICITY_SLUG)

WHO_ROAD_2026_URL = (
    "https://www.who.int/news/item/20-07-2026-road-deaths-fall-by-21--globally-but-stronger-action-is-needed-to-save-lives"
)
CARE_ROBOT_DOI_URL = "https://doi.org/10.3934/har.2026001"
LANCET_CERVICAL_DOI_URL = "https://doi.org/10.1016/S0140-6736(26)00918-9"
WHO_CERVICAL_SCREENING_URL = (
    "https://www.who.int/news/item/17-11-2026-countries-expand-cervical-cancer-screening-and-treatment--bringing-elimination-closer"
)
NOAA_CORAL_URL = (
    "https://www.nesdis.noaa.gov/news/worlds-fourth-mass-coral-bleaching-event-likely-ended-2025"
)
MISSION_300_URL = (
    "https://www.worldbank.org/en/news/press-release/2026/06/16/under-mission-300-a-new-way-of-doing-business-connects-over-50-million-people-to-electricity-across-africa"
)
STANFORD_CARE_URL = (
    "https://news.stanford.edu/stories/2026/08/care-robots-japan-employment-labor-shortage-research"
)
LANCET_CERVICAL_EUROPEPMC_URL = "https://europepmc.org/article/MED/42309117"

ROAD_OLD_OPENING = (
    "Road traffic crashes kill roughly 1.19 million people every year and remain the "
    "leading cause of death for children and young adults aged 5–29"
)
ROAD_V1_OPENING = (
    "WHO reported 1.16 million deaths in 2025 (WHO, Jul 2026). The global road death "
    "rate fell 21% from 2011 to 2025. Road crashes remain the leading cause of death "
    "for children and young adults aged 5–29"
)
ROAD_NEW_OPENING = (
    "Road crashes killed 1.16 million people in 2025, the World Health Organization "
    "(WHO) reported in July 2026. The global road death rate fell 21% from 2011 to "
    "2025. Road crashes remain the leading cause of death for children and young "
    "adults aged 5–29"
)
ROAD_OLD_EXISTING = (
    "WHO Global Status Report on Road Safety (2023) & SaveLIVES technical package"
)
ROAD_V1_EXISTING = (
    "WHO road-safety reporting, including 1.16 million deaths in 2025 (WHO, Jul 2026) "
    "and a 21% fall in the global road death rate from 2011 to 2025, plus the "
    "SaveLIVES technical package"
)
ROAD_V2_EXISTING = (
    "WHO road-safety reporting, including that road crashes killed 1.16 million "
    "people in 2025 (WHO, July 2026) and that the global road death rate fell 21% "
    "from 2011 to 2025, plus WHO's Save LIVES package of proven road-safety measures"
)
ROAD_OLD_TOOLS = (
    "AI-powered road-safety assessment platforms such as iRAP's AiRAP combine "
    "street-level imagery, computer vision, LIDAR, and telematics to star-rate "
    "road corridors rapidly and pinpoint high-return engineering fixes like "
    "pedestrian crossings, medians, and safe speeds."
)
ROAD_NEW_TOOLS = (
    "Road-safety tools from the International Road Assessment Programme (iRAP) "
    "use artificial intelligence, cameras, and sensors to rate how safe roads "
    "are and to pinpoint fixes such as pedestrian crossings, medians, and safe speeds."
)
ROAD_OLD_PROGRESS = (
    "Progress means national and city road agencies routinely embedding automated "
    "safety audits and proven low-cost road retrofits into every road investment cycle."
)
ROAD_NEW_PROGRESS = (
    "Progress means national and city road agencies routinely checking road safety "
    "and fixing dangerous roads in every road investment cycle."
)
ROAD_OLD_EXISTING_TOOLS = (
    "iRAP & AiRAP (AI-accelerated road star-rating using computer vision, LIDAR, "
    "and telematics across >100 countries)"
)
ROAD_NEW_EXISTING_TOOLS = (
    "The International Road Assessment Programme (iRAP) uses artificial intelligence, "
    "cameras, and sensors to rate how safe roads are in more than 100 countries"
)
ROAD_NEW_EXISTING = (
    ROAD_NEW_EXISTING_TOOLS + "; " + ROAD_V2_EXISTING
)
ROAD_OLD_TITLE = (
    "Cutting road traffic deaths in low- and middle-income countries with AI road-safety audits"
)
ROAD_V2_TITLE = (
    "Cutting road traffic deaths in low- and middle-income countries with artificial "
    "intelligence (AI) road-safety audits"
)
ROAD_NEW_TITLE = ROAD_OLD_TITLE
ROAD_OLD_CAPTION = (
    "Illustration of a city street accompanying iRAP's coverage of the WHO "
    "Global Status Report on Road Safety."
)
ROAD_NEW_CAPTION = (
    "Illustration of a city street accompanying the International Road Assessment "
    "Programme's coverage of the World Health Organization Global Status Report on Road Safety."
)
ROAD_NOTE_REWRITES = (
    {
        "title": "iRAP scales AI-accelerated road safety assessments (AiRAP) across global networks",
        "content": (
            "iRAP's AiRAP initiative applies computer vision, machine learning, LIDAR, "
            "and telematics to automate road-attribute coding and Star Ratings; iRAP "
            "tools have supported assessments across more than 1.3 million km of roads "
            "in over 100 countries."
        ),
        "source_url": "https://irap.org/airap/",
        "author": "International Road Assessment Programme (iRAP)",
        "note_type": "Organization",
        "new_title": (
            "The International Road Assessment Programme uses cameras and sensors to "
            "rate road safety across global networks"
        ),
        "new_content": (
            "The International Road Assessment Programme (iRAP) uses artificial "
            "intelligence, cameras, and sensors to record road features and rate how "
            "safe roads are. Its tools have supported assessments across more than "
            "1.3 million km of roads in over 100 countries."
        ),
        "new_author": "International Road Assessment Programme (iRAP)",
    },
    {
        "title": "iRAP analysis links road infrastructure upgrades and speed management to fatality reductions",
        "content": (
            "iRAP highlights that proven low-cost engineering interventions—such as "
            "sidewalks, safe crossings, traffic calming, and roadside barriers—"
            "consistently deliver high benefit-to-cost ratios when guided by Star Rating data."
        ),
        "source_url": "https://irap.org/global-status-report-underlines-need-for-investment-in-safe-roads-and-speeds/",
        "author": "iRAP",
        "note_type": "Research Note",
        "new_title": (
            "Road Assessment Programme analysis links safer road design and speed "
            "management to fewer deaths"
        ),
        "new_content": (
            "The International Road Assessment Programme (iRAP) highlights that proven "
            "low-cost engineering interventions—such as sidewalks, safe crossings, "
            "traffic calming, and roadside barriers—consistently deliver high "
            "benefit-to-cost ratios when guided by road-safety ratings."
        ),
        "new_author": "International Road Assessment Programme (iRAP)",
    },
)
ROAD_OLD_NOTE_TITLE = (
    "WHO Global Status Report on Road Safety documents 1.19M annual deaths and slow progress"
)
ROAD_OLD_NOTE_CONTENT = (
    "WHO's Global Status Report on Road Safety 2023 found that annual global road "
    "fatalities declined 5% between 2010 and 2021 to 1.19 million deaths per year, "
    "leaving the world far behind the UN target to halve road deaths by 2030."
)
ROAD_OLD_NOTE_SOURCE = "https://www.who.int/publications/i/item/9789240086517"
ROAD_OLD_NOTE_AUTHOR = "World Health Organization (WHO)"
ROAD_OLD_NOTE_TYPE = "Research Note"
ROAD_2026_NOTE_TITLE = (
    "WHO reports a 21% decline in the global road traffic death rate between "
    "2011 and 2025"
)

CARE_OLD_NOTES = (
    {
        "title": "Care robots in Japanese nursing homes",
        "content": "Care robots in Japanese nursing homes.",
        "source_url": STANFORD_CARE_URL,
        "author": "Human Progress Lab",
        "note_type": "Existing Work",
    },
    {
        "title": (
            "Stanford-led study (2026) found robot adoption raised care worker "
            "employment by 28% and eased retention problems"
        ),
        "content": (
            "Stanford-led study (2026) found robot adoption raised care worker "
            "employment by 28% and eased retention problems."
        ),
        "source_url": STANFORD_CARE_URL,
        "author": "Human Progress Lab",
        "note_type": "Existing Work",
    },
)
CARE_OLD_TITLES = tuple(note["title"] for note in CARE_OLD_NOTES)
CARE_V1_NOTE_CONTENT = (
    "This is one study using 2017 data. Eggleston, Iizuka, Lee, and Xi estimated "
    "that robot adoption in Japanese nursing homes was associated with 28% more "
    "care workers and 39% more nurses. Those staffing increases were entirely "
    "among non-regular employees."
)
CARE_NEW_NOTE = {
    "title": (
        "One 2026 study of Japanese nursing homes linked care robots to 28% more "
        "care workers and 39% more nurses"
    ),
    "note_type": "Paper",
    "content": (
        "This is one study using 2017 data. Eggleston, Iizuka, Lee, and Xi estimated "
        "that robot adoption in Japanese nursing homes was associated with 28% more "
        "care workers and 39% more nurses. Those staffing increases were entirely "
        "among part-time or temporary staff."
    ),
    "source_url": CARE_ROBOT_DOI_URL,
    "author": "Eggleston, Iizuka, Lee, and Xi (Health Affairs Review)",
}

CERVICAL_OLD_OPENING = (
    "There were around 604,000 new cases of cervical cancer and around 280,000 deaths "
    "from the disease in 2024."
)
CERVICAL_V1_OPENING = (
    "England recorded 0 deaths among women aged 20–24 from 2020 to 2024 "
    "(Lancet 2026, observational). That compares with 23.1 deaths expected from "
    "historical rates. WHO reported in November 2026 that three in five women aged "
    "30–49 have never been screened for cervical cancer. There were around 604,000 "
    "new cases of cervical cancer and around 280,000 deaths from the disease in 2024."
)
CERVICAL_V2_OPENING = (
    "England recorded zero cervical cancer deaths among women aged 20–24 from 2020 "
    "to 2024, against 23.1 expected (The Lancet, 2026). WHO reported in November "
    "2026 that three in five women aged 30–49 have never been screened for cervical "
    "cancer. There were around 604,000 new cases of cervical cancer and around "
    "280,000 deaths from the disease in 2024."
)
CERVICAL_PREV_OPENING = (
    "England recorded zero cervical cancer deaths among women aged 20–24 from 2020 "
    "to 2024, against 23.1 deaths expected from historical rates, the number "
    "expected without vaccination (The Lancet, 2026). The World Health Organization "
    "(WHO) reported in November 2026 that three in five women aged 30–49 have never "
    "been screened for cervical cancer. There were around 604,000 new cases of "
    "cervical cancer and around 280,000 deaths from the disease in 2024."
)
CERVICAL_V3_OPENING = (
    "England recorded zero cervical cancer deaths among women aged 20–24 from 2020 "
    "to 2024, compared with 23.1 deaths expected if the 2000–2014 death rate had "
    "continued (The Lancet, 2026). The World Health Organization "
    "(WHO) reported in November 2026 that three in five women aged 30–49 have never "
    "been screened for cervical cancer. There were around 604,000 new cases of "
    "cervical cancer and around 280,000 deaths from the disease in 2024."
)
CERVICAL_NEW_OPENING = (
    "England recorded zero cervical cancer deaths among women aged 20–24 from 2020 "
    "to 2024, compared with 23.1 deaths expected without vaccination, based on past "
    "death rates (The Lancet, 2026). The World Health Organization "
    "(WHO) reported in November 2026 that three in five women aged 30–49 have never "
    "been screened for cervical cancer. There were around 604,000 new cases of "
    "cervical cancer and around 280,000 deaths from the disease in 2024."
)
CERVICAL_OLD_TITLE = (
    "Eliminating cervical cancer through HPV vaccination, screening, and "
    "treatment of precancer"
)
CERVICAL_V2_TITLE = (
    "Eliminating cervical cancer through human papillomavirus (HPV) vaccination, "
    "screening, and treatment of early cell changes that can become cancer"
)
CERVICAL_NEW_TITLE = (
    "Eliminating cervical cancer with HPV vaccination, screening, and early treatment"
)
CERVICAL_OLD_BURDEN = (
    "The disease is largely preventable, but the highest incidence and mortality "
    "are in low- and middle-income countries, where access to vaccination, "
    "screening, and treatment is limited."
)
CERVICAL_V2_BURDEN = (
    "The disease is largely preventable, but the highest numbers of new cases and "
    "deaths are in low- and middle-income countries, where access to vaccination, "
    "screening, and treatment is limited."
)
CERVICAL_NEW_BURDEN = (
    "The disease is largely preventable, but the highest rates of new cases and "
    "deaths are in low- and middle-income countries, where access to vaccination, "
    "screening, and treatment is limited."
)
CERVICAL_OLD_EXISTING = (
    "WHO's global strategy targets vaccinating 90% of girls by age 15, screening "
    "70% of women by ages 35 and 45, and treating 90% of women with precancer or "
    "invasive cancer. Countries including Brazil, El Salvador, and Sierra Leone "
    "are expanding HPV-based screening."
)
CERVICAL_V2_EXISTING = (
    "The World Health Organization (WHO) global strategy targets vaccinating 90% "
    "of girls by age 15, screening 70% of women by ages 35 and 45, and treating "
    "90% of women with early cell changes that can become cancer, or with invasive "
    "cancer. Countries including Brazil, El Salvador, and Sierra Leone are expanding "
    "screening based on human papillomavirus (HPV) tests."
)
CERVICAL_NEW_EXISTING = (
    "The World Health Organization (WHO) global strategy targets vaccinating 90% "
    "of girls by age 15, screening 70% of women by ages 35 and 45, and treating "
    "90% of women with early cell changes that can become cancer, or with cancer "
    "that has spread into nearby tissue. Countries including Brazil, El Salvador, "
    "and Sierra Leone are expanding screening based on human papillomavirus (HPV) tests."
)
CERVICAL_NOTE_TITLE = (
    "HPV vaccination in England was followed by a sharp fall in cervical cancer "
    "deaths among young women"
)
CERVICAL_OLD_NOTE_CONTENT = (
    "A 2026 Lancet analysis of population data from England found no cervical cancer "
    "deaths among women aged 20–24 between 2020 and 2024, compared with 23.1 "
    "expected deaths based on historical rates. Around 88–90% of this group had "
    "been vaccinated at ages 12–13. The authors describe the findings as "
    "observational."
)
CERVICAL_V2_NOTE_CONTENT = (
    "A 2026 Lancet analysis of population data from England found no cervical cancer "
    "deaths among women aged 20–24 between 2020 and 2024, compared with 23.1 "
    "expected deaths based on historical rates. Around 88–90% of this group had "
    "been vaccinated at ages 12–13. The authors describe this as an observational "
    "study, so it shows a link, not proof of cause."
)
CERVICAL_V2_NOTE_PLAIN = (
    "A 2026 Lancet analysis of population data from England found no cervical cancer "
    "deaths among women aged 20–24 between 2020 and 2024, compared with 23.1 "
    "deaths expected from historical rates, the number expected without vaccination. "
    "Around 88–90% of this group had been vaccinated at ages 12–13. The authors "
    "describe this as an observational study, so it shows a link, not proof of cause."
)
CERVICAL_V3_NOTE_CONTENT = (
    "A 2026 Lancet analysis of population data from England found no cervical cancer "
    "deaths among women aged 20–24 between 2020 and 2024, compared with 23.1 "
    "deaths expected if the 2000–2014 death rate had continued. "
    "Around 88–90% of this group had been vaccinated at ages 12–13. The authors "
    "describe this as an observational study, so it shows a link, not proof of cause."
)
CERVICAL_NEW_NOTE_CONTENT = (
    "A 2026 Lancet analysis of population data from England found no cervical cancer "
    "deaths among women aged 20–24 between 2020 and 2024, compared with 23.1 "
    "deaths expected without vaccination, based on past death rates. "
    "Around 88–90% of this group had been vaccinated at ages 12–13. The authors "
    "describe this as an observational study, so it shows a link, not proof of cause."
)
CERVICAL_NOTE_REWRITES = (
    {
        "title": "WHO sets 90–70–90 targets for eliminating cervical cancer",
        "content": (
            "WHO defines elimination of cervical cancer as a public health problem as "
            "reducing incidence to 4 or fewer new cases per 100,000 women per year. "
            "Its 2030 targets are 90% of girls vaccinated against HPV by age 15, 70% "
            "of women screened with a high-performance test, and 90% of women with "
            "precancer or invasive cancer treated. Self-collected samples for HPV "
            "testing are as reliable as samples collected by health-care providers."
        ),
        "source_url": "https://www.who.int/news-room/fact-sheets/detail/cervical-cancer",
        "author": "World Health Organization",
        "note_type": "Existing Work",
        "new_title": (
            "The World Health Organization (WHO) sets 90–70–90 targets for eliminating "
            "cervical cancer"
        ),
        "new_content": (
            "The World Health Organization (WHO) defines elimination of cervical cancer "
            "as a public health problem as reducing new cases to 4 or fewer per 100,000 "
            "women per year. Its 2030 targets are 90% of girls vaccinated against human "
            "papillomavirus (HPV) by age 15, 70% of women screened with a test that "
            "reliably finds the virus that can cause cervical cancer, and 90% of women "
            "with early cell changes that can become cancer, or with cancer that has "
            "spread into nearby tissue, treated. Self-collected samples for HPV testing "
            "are as reliable as samples collected by health-care providers."
        ),
        "new_author": "World Health Organization",
        "also_titles": (
            "The World Health Organization (WHO) sets 90–70–90 targets for eliminating "
            "cervical cancer",
        ),
        "also_contents": (
            "The World Health Organization (WHO) defines elimination of cervical cancer "
            "as a public health problem as reducing new cases to 4 or fewer per 100,000 "
            "women per year. Its 2030 targets are 90% of girls vaccinated against human "
            "papillomavirus (HPV) by age 15, 70% of women screened with a high-performance "
            "test, and 90% of women with early cell changes that can become cancer, or "
            "with invasive cancer, treated. Self-collected samples for HPV testing are "
            "as reliable as samples collected by health-care providers.",
        ),
    },
    {
        "title": (
            "WHO reports expanding cervical cancer screening while three in five women "
            "aged 30–49 remain unscreened"
        ),
        "content": (
            "In November 2026, WHO reported that three in five women aged 30–49 have "
            "never been screened for cervical cancer. Only 2% of women in low- and "
            "middle-income countries had been screened with an HPV test in the preceding "
            "five years, compared with 32% in high-income countries. WHO urged countries "
            "to reach unscreened women and ensure timely treatment after a positive result."
        ),
        "source_url": WHO_CERVICAL_SCREENING_URL,
        "author": "World Health Organization",
        "note_type": "Research Note",
        "new_title": (
            "The World Health Organization (WHO) reports expanding cervical cancer "
            "screening while three in five women aged 30–49 remain unscreened"
        ),
        "new_content": (
            "In November 2026, the World Health Organization (WHO) reported that three "
            "in five women aged 30–49 have never been screened for cervical cancer. "
            "Only 2% of women in low- and middle-income countries had been screened "
            "with an HPV test in the preceding five years, compared with 32% in "
            "high-income countries. The World Health Organization urged countries to "
            "reach unscreened women and ensure timely treatment after a positive result."
        ),
        "new_author": "World Health Organization",
        "also_titles": (
            "The World Health Organization (WHO) reports expanding cervical cancer "
            "screening while three in five women aged 30–49 remain unscreened",
        ),
        "also_contents": (
            "In November 2026, the World Health Organization (WHO) reported that three "
            "in five women aged 30–49 have never been screened for cervical cancer. "
            "Only 2% of women in low- and middle-income countries had been screened "
            "with an HPV test in the preceding five years, compared with 32% in "
            "high-income countries. The World Health Organization urged countries to "
            "reach unscreened women and ensure timely treatment after a positive result.",
        ),
    },
)

CERVICAL_BOTTLENECK_REWRITE = {
    "title": (
        "Too few trained staff, few screening services, and "
        "long travel distances limit cervical screening in "
        "sub-Saharan Africa"
    ),
    "content": (
        "A January 2026 systematic review of seven "
        "qualitative studies in sub-Saharan Africa found that "
        "the most frequent health-system barriers to cervical "
        "cancer screening were a lack of appropriately "
        "trained personnel, a lack of screening services in "
        "health facilities, and long distances to screening "
        "centres. High consultation costs were also reported."
    ),
    "source_url": "https://europepmc.org/article/PMC/PMC12911285",
    "author": "Human Progress Lab",
    "note_type": "Bottleneck",
    "new_title": (
        "Too few trained staff, few screening services, and "
        "long travel distances limit cervical screening in "
        "sub-Saharan Africa"
    ),
    "new_content": (
        "A January 2026 review of seven studies of women's experiences "
        "in sub-Saharan Africa found that the most frequent "
        "health-system barriers to cervical cancer screening were a "
        "lack of appropriately trained personnel, a lack of screening "
        "services in health facilities, and long distances to screening "
        "centres. High consultation costs were also reported."
    ),
    "new_author": "Human Progress Lab",
}

ROAD_PIARC_REWRITE = {
    "title": (
        "In low- and middle-income countries, road safety audit "
        "recommendations are not always implemented, and audits rarely "
        "cover domestically funded roads."
    ),
    "content": (
        "The 2018 Practical Guide for Road Safety Auditors and "
        "Inspectors, prepared with PIARC support, says there is little "
        "systematic application or acceptance of road safety audits in "
        "low- and middle-income countries. Audits that are done are "
        "mostly required by international financial institutions and "
        "cover only about 5% of the road network. Even when those audits "
        "happen, road authorities do not always implement the "
        "recommendations, and audits are usually not done at all on the "
        "roughly 95% of the network funded domestically."
    ),
    "source_url": "https://sarsa.net/wp-content/uploads/2020/03/Practical-Guide-for-Road-Safety-Auditors-and-Inspectors-EN.pdf",
    "author": "Human Progress Lab",
    "note_type": "Bottleneck",
    "new_title": (
        "In low- and middle-income countries, road safety audit "
        "recommendations are not always implemented, and audits rarely "
        "cover domestically funded roads."
    ),
    "new_content": (
        "The 2018 Practical Guide for Road Safety Auditors and "
        "Inspectors, prepared with support from the World Road "
        "Association, says there is little systematic application or "
        "acceptance of road safety audits in low- and middle-income "
        "countries. Audits that are done are mostly required by "
        "international financial institutions and cover only about 5% "
        "of the road network. Even when those audits happen, road "
        "authorities do not always implement the recommendations, and "
        "audits are usually not done at all on the roughly 95% of the "
        "network funded domestically."
    ),
    "new_author": "Human Progress Lab",
}

ELECTRICITY_NOTE_REWRITES = (
    {
        "title": "Tracking SDG7 2026: 655 million people lacked electricity in 2024",
        "content": (
            "The Tracking SDG7 Energy Progress Report 2026 states "
            "that 655 million people lacked electricity in 2024. "
            "Nigeria, the Democratic Republic of Congo, and "
            "Ethiopia account for about one-third of the global "
            "deficit. The report says investment in electricity "
            "access remains far below what is needed for "
            "universal access by 2030."
        ),
        "source_url": "https://www.iea.org/files/5e20ffbb-fdb0-4bc4-98ea-41add3575f2f/TrackingSDG7TheEnergyProgressReport,2026.pdf",
        "author": (
            "International Energy Agency, International Renewable "
            "Energy Agency, United Nations Statistics Division, "
            "World Bank, and World Health Organization"
        ),
        "note_type": "Research Note",
        "new_title": (
            "2026 report on progress toward electricity for all: "
            "655 million people lacked electricity in 2024"
        ),
        "new_content": (
            "The 2026 report on progress toward electricity for all "
            "states that 655 million people lacked electricity in 2024. "
            "Nigeria, the Democratic Republic of Congo, and Ethiopia "
            "account for about one-third of the global deficit. The "
            "report says investment in electricity access remains far "
            "below what is needed for universal access by 2030."
        ),
        "new_author": (
            "International Energy Agency, International Renewable "
            "Energy Agency, United Nations Statistics Division, "
            "World Bank, and World Health Organization"
        ),
    },
    {
        "title": (
            "Globally, only 22% of households without electricity "
            "earn enough to pay for basic service"
        ),
        "content": (
            "The Tracking SDG7 Energy Progress Report 2026 "
            "identifies affordability as the primary barrier to "
            "electricity access: globally, only 22% of households "
            "without access earn enough to meet the monthly "
            "payment required for basic services. It calls for "
            "measures such as lifeline tariffs, cross-subsidies, "
            "and targeted social protection."
        ),
        "source_url": "https://www.iea.org/files/5e20ffbb-fdb0-4bc4-98ea-41add3575f2f/TrackingSDG7TheEnergyProgressReport,2026.pdf",
        "author": "Human Progress Lab",
        "note_type": "Bottleneck",
        "new_title": (
            "Globally, only 22% of households without electricity "
            "earn enough to pay for basic service"
        ),
        "new_content": (
            "The 2026 report on progress toward electricity for all "
            "identifies affordability as the primary barrier to "
            "electricity access: globally, only 22% of households "
            "without access earn enough to meet the monthly payment "
            "required for basic services. It calls for lower prices "
            "on a basic amount of electricity, help from other "
            "customers' bills, and support aimed at households that "
            "cannot afford service."
        ),
        "new_author": "Human Progress Lab",
    },
)

CORAL_OLD_SENTENCE = (
    "NOAA reported in June 2026 that the fourth global coral bleaching event "
    "(early 2023 to mid-2025) subjected 84% of the world's coral reef area across "
    "at least 83 countries and territories to bleaching-level heat stress."
)
CORAL_V1_SENTENCE = (
    "NOAA reported in June 2026 that the fourth global coral bleaching event "
    "(early 2023 to mid-2025) exposed 84% of the world's coral reef area across "
    "at least 83 countries and territories to bleaching-level heat stress. That "
    "84% figure measures exposure to heat stress, not coral death."
)
CORAL_NEW_SENTENCE = (
    "The US National Oceanic and Atmospheric Administration (NOAA) reported in "
    "June 2026 that the fourth global coral bleaching event (early 2023 to "
    "mid-2025) exposed 84% of the world's coral reef area to bleaching-level heat "
    "stress. Mass bleaching was documented in at least 83 countries and "
    "territories. That 84% figure measures exposure to heat stress, not coral death."
)
CORAL_OLD_PROGRESS = (
    "Progress means scalable land- and ocean-based coral propagation, selective "
    "breeding for thermal tolerance, and automated outplanting that can restore "
    "kilometer-scale reef ecosystems at viable cost alongside emissions reductions."
)
CORAL_NEW_PROGRESS = (
    "Progress means growing new coral at scale on land and in the ocean, breeding "
    "coral that can handle hotter water, and using machines to plant it on reefs, "
    "so restoration can rebuild large reef areas at a workable cost alongside "
    "emissions reductions."
)
CORAL_OLD_EXISTING = (
    "NOAA Coral Reef Watch; Australian Institute of Marine Science (AIMS) Reef "
    "Restoration and Adaptation Program (RRAP) & Pilot Deployments Program; Coral "
    "Vita land-based microfragmentation farms"
)
CORAL_V2_EXISTING = (
    "US National Oceanic and Atmospheric Administration (NOAA) Coral Reef Watch; "
    "Australian Institute of Marine Science (AIMS) Reef Restoration and Adaptation "
    "Program and its pilot deployments; Coral Vita land-based farms that grow "
    "small pieces of coral"
)
CORAL_NEW_EXISTING = (
    "US National Oceanic and Atmospheric Administration (NOAA) Coral Reef Watch; "
    "Australian Institute of Marine Science Reef Restoration and Adaptation "
    "Program and its pilot deployments; Coral Vita land-based farms that grow "
    "small pieces of coral"
)
CORAL_OLD_AUTHOR = "NOAA NESDIS"
CORAL_NEW_AUTHOR = "US National Oceanic and Atmospheric Administration (NOAA)"
# Kept for tests that restore the live pre-fix clause.
CORAL_OLD_CLAUSE = (
    "subjected 84% of the world's coral reef area across at least 83 countries and "
    "territories to bleaching-level heat stress."
)
CORAL_NEW_CLAUSE = (
    "exposed 84% of the world's coral reef area to bleaching-level heat stress. "
    "Mass bleaching was documented in at least 83 countries and territories. That "
    "84% figure measures exposure to heat stress, not coral death."
)
CORAL_OLD_NOTE_TITLE = (
    "Fourth global coral bleaching event impacted 84% of the world's reef area"
)
CORAL_V1_NOTE_TITLE = (
    "Fourth global coral bleaching event exposed 84% of the world's reef area to "
    "bleaching-level heat stress"
)
CORAL_NEW_NOTE_TITLE = CORAL_V1_NOTE_TITLE
CORAL_OLD_NOTE_CONTENT = (
    "In a June 2, 2026 update, NOAA confirmed that the fourth global coral bleaching "
    "event likely ended in mid-2025 after subjecting 84% of global coral reef area "
    "across the Pacific, Atlantic, and Indian Oceans to bleaching-level heat stress, "
    "with mass bleaching documented in at least 83 countries and territories."
)
CORAL_V1_NOTE_CONTENT = (
    "In a June 2, 2026 update, NOAA confirmed that the fourth global coral bleaching "
    "event likely ended in mid-2025 after 84% of global coral reef area across the "
    "Pacific, Atlantic, and Indian Oceans faced bleaching-level heat stress, with "
    "mass bleaching documented in at least 83 countries and territories. The 84% "
    "figure measures exposure to heat stress, not coral death."
)
CORAL_NEW_NOTE_CONTENT = (
    "In a June 2, 2026 update, the US National Oceanic and Atmospheric Administration "
    "(NOAA) confirmed that the fourth global coral bleaching event likely ended in "
    "mid-2025 after 84% of global coral reef area across the Pacific, Atlantic, and "
    "Indian Oceans faced bleaching-level heat stress. Mass bleaching was documented "
    "in at least 83 countries and territories. The 84% figure measures exposure to "
    "heat stress, not coral death."
)
CORAL_RRAP_URL = "https://www.aims.gov.au/research/reef-recovery/RRAP"
CORAL_VITA_URL = (
    "https://www.globenewswire.com/news-release/2025/07/24/3121012/0/en/"
    "coral-vita-raises-8-million-in-series-a-funding-to-scale-global-coral-reef-restoration.html"
)
CORAL_BOTTLENECK_URL = "https://pmc.ncbi.nlm.nih.gov/articles/PMC9545251/"
CORAL_NOTE_REWRITES = (
    {
        "title": "Australia's RRAP transitions from R&D into Pilot Deployments Program in 2026",
        "content": (
            "The Reef Restoration and Adaptation Program (RRAP), led with the "
            "Australian Institute of Marine Science (AIMS), concluded its "
            "foundational R&D phase in 2026—including assisted evolution work "
            "on selectively bred coral hosts and heat-tolerant algal "
            "symbionts—and moved into the Reef Trust-funded Pilot Deployments "
            "Program."
        ),
        "source_url": CORAL_RRAP_URL,
        "author": "Australian Institute of Marine Science (AIMS)",
        "note_type": "Organization",
        "new_title": (
            "Australia's Reef Restoration and Adaptation Program moves from "
            "research into pilot deployments in 2026"
        ),
        "new_content": (
            "Australia's Reef Restoration and Adaptation Program, led with the "
            "Australian Institute of Marine Science, finished its first research "
            "phase in 2026. That work included breeding coral, and the algae that "
            "live inside coral, so they can better handle heat. The program then "
            "moved into early field projects paid for by the Reef Trust."
        ),
        "new_author": "Australian Institute of Marine Science",
        "also_titles": (
            "Australia's Reef Restoration and Adaptation Program moves from "
            "research into pilot deployments in 2026",
        ),
        "also_contents": (
            "The Reef Restoration and Adaptation Program (RRAP), led with the "
            "Australian Institute of Marine Science (AIMS), concluded its "
            "foundational R&D phase in 2026—including assisted evolution work "
            "on selectively bred coral hosts and heat-tolerant algal "
            "symbionts—and moved into the Reef Trust-funded Pilot Deployments "
            "Program.",
        ),
    },
    {
        "title": "Coral Vita raises $8M+ Series A to scale land-based resilient coral farming",
        "content": (
            "In July 2025, Freeport, Bahamas-based Coral Vita raised over $8 "
            "million in Series A funding led by Builders Vision to expand "
            "commercial land-based coral farms using microfragmentation and "
            "assisted evolution techniques that accelerate coral growth and "
            "heat resilience."
        ),
        "source_url": CORAL_VITA_URL,
        "author": "Coral Vita / GlobeNewswire",
        "note_type": "Existing Work",
        "new_title": "Coral Vita raises more than $8 million to grow coral on land",
        "new_content": (
            "In July 2025, Coral Vita, based in Freeport, Bahamas, raised over $8 "
            "million in a funding round led by Builders Vision to expand "
            "commercial coral farms on land that grow small pieces of "
            "coral and breed coral that can better handle heat."
        ),
        "new_author": "Coral Vita / GlobeNewswire",
        "also_titles": (
            "Coral Vita raises $8M+ Series A to scale land-based resilient coral farming",
        ),
        "also_contents": (
            "In July 2025, Coral Vita, based in Freeport, Bahamas, raised over $8 "
            "million in Series A funding led by Builders Vision to expand "
            "commercial land-based coral farms that grow small pieces of "
            "coral and breed coral that can better handle heat.",
            "In July 2025, Coral Vita, based in Freeport, Bahamas, raised over $8 "
            "million in Series A funding led by Builders Vision to expand "
            "commercial land-based coral farms using microfragmentation and "
            "assisted evolution techniques that accelerate coral growth and "
            "heat resilience.",
        ),
    },
    {
        "title": (
            "Recurring marine heatwaves kill outplanted corals faster than "
            "manual nurseries can scale, and most projects omit heat "
            "resilience."
        ),
        "content": (
            "A Global Change Biology roadmap on coral restoration resilience "
            "(Shaver et al., 2022) warns that while restoration efforts are "
            "proliferating, most programs still do not integrate climate "
            "resilience into coral and site selection—leaving labor-intensive "
            "outplants vulnerable to recurring mass bleaching events."
        ),
        "source_url": CORAL_BOTTLENECK_URL,
        "author": "Human Progress Lab",
        "note_type": "Bottleneck",
        "new_title": (
            "Recurring marine heatwaves kill newly planted corals faster than "
            "manual nurseries can scale, and most projects omit heat "
            "resilience."
        ),
        "new_content": (
            "A Global Change Biology roadmap on coral restoration resilience "
            "(Shaver et al., 2022) warns that while restoration efforts are "
            "proliferating, most programs still do not integrate climate "
            "resilience into coral and site selection, leaving newly planted "
            "corals vulnerable to recurring mass bleaching events."
        ),
        "new_author": "Human Progress Lab",
    },
)

ELECTRICITY_OLD_EXISTING = (
    "The World Bank Group and African Development Bank Group lead Mission 300, which "
    "aims to connect 300 million people in Africa to electricity by 2030 through both "
    "on-grid and off-grid connections."
)
ELECTRICITY_V1_EXISTING = (
    "Mission 300, led by the World Bank Group and African Development Bank Group, "
    "connected more than 50 million people in Africa to electricity by June 2026. "
    "That figure is progress for this initiative toward its goal of connecting 300 "
    "million people by 2030, through both on-grid and off-grid connections. It is "
    "not a measure of global electricity access."
)
ELECTRICITY_NEW_EXISTING = (
    "Mission 300, led by the World Bank Group and African Development Bank Group, "
    "connected more than 50 million people in Africa to electricity by June 2026, "
    "through both on-grid and off-grid connections. That figure is progress for this "
    "initiative toward its goal of connecting 300 million people by 2030. It is not "
    "a measure of global electricity access."
)
ELECTRICITY_NOTE_TITLE = (
    "Mission 300 connects over 50 million people to electricity across 40 countries"
)
ELECTRICITY_OLD_NOTE_CONTENT = (
    "On June 16, 2026, the World Bank Group and the African Development Bank Group "
    "announced that Mission 300 had connected over 50 million people to electricity "
    "across 40 countries. The initiative combines government reforms with grants, "
    "guarantees, and concessional loans. In Ethiopia, 4.6 million people were "
    "connected, supported by reforms that made grid connections more affordable."
)
ELECTRICITY_V1_NOTE_CONTENT = (
    "On June 16, 2026, the World Bank Group and the African Development Bank Group "
    "announced that Mission 300 had connected over 50 million people to electricity "
    "across 40 countries in Africa. That figure is progress for this initiative "
    "toward its goal of connecting 300 million people by 2030. It is not a measure "
    "of global electricity access. The initiative combines government reforms with "
    "grants, guarantees, and concessional loans. In Ethiopia, 4.6 million people "
    "were connected, supported by reforms that made grid connections more affordable."
)
ELECTRICITY_NEW_NOTE_CONTENT = (
    "On June 16, 2026, the World Bank Group and the African Development Bank Group "
    "announced that Mission 300 had connected over 50 million people to electricity "
    "across 40 countries in Africa. That figure is progress for this initiative "
    "toward its goal of connecting 300 million people by 2030. It is not a measure "
    "of global electricity access. The initiative combines government reforms with "
    "grants, guarantees, and concessional loans, meaning loans offered on "
    "better-than-market terms. In Ethiopia, 4.6 million people were connected, "
    "supported by reforms that made grid connections more affordable."
)


def _tables(conn) -> set[str]:
    from .db import _tables as db_tables

    return db_tables(conn)


def _meta(conn, key):
    from .db import _meta as db_meta

    return db_meta(conn, key)


def _set_meta(conn, key, value):
    from .db import _set_meta as db_set_meta

    db_set_meta(conn, key, value)


def _utcnow() -> str:
    from .db import utcnow

    return utcnow()


def _problem_row(conn, slug: str):
    return conn.execute(
        "SELECT id, description, updated_at FROM problems WHERE slug = ?",
        (slug,),
    ).fetchone()


def _touch_problem(conn, problem_id, now: str) -> None:
    conn.execute(
        "UPDATE problems SET updated_at = ? WHERE id = ?",
        (now, problem_id),
    )


def _replace_in_description(conn, slug: str, old: str, new: str, now: str) -> int:
    row = _problem_row(conn, slug)
    if row is None:
        return 0
    description = row["description"] or ""
    if old not in description or new in description:
        return 0
    # A later opening can still contain the original trailing sentence.
    # Replace that original sentence only when it is still the page lead.
    if old == CERVICAL_OLD_OPENING and not description.startswith(CERVICAL_OLD_OPENING):
        return 0
    conn.execute(
        "UPDATE problems SET description = ?, updated_at = ? WHERE id = ?",
        (description.replace(old, new, 1), now, row["id"]),
    )
    return 1


def _replace_any_in_description(conn, slug: str, olds: tuple[str, ...], new: str, now: str) -> int:
    updated = 0
    for old in olds:
        updated += _replace_in_description(conn, slug, old, new, now)
        if updated:
            break
    return updated


def _note_by_title(conn, problem_id, title: str):
    return conn.execute(
        "SELECT id, title, content, source_url, author, note_type FROM research_notes "
        "WHERE problem_id = ? AND title = ?",
        (problem_id, title),
    ).fetchone()


def _notes_for_problem(conn, problem_id):
    return conn.execute(
        "SELECT id, title, content, source_url, author, note_type FROM research_notes "
        "WHERE problem_id = ? ORDER BY id",
        (problem_id,),
    ).fetchall()


def _note_fingerprint_matches(note, expected, *, allow_empty_content=False) -> bool:
    """True only when title, text, source, author, and type match the original."""
    if (note["title"] or "") != expected["title"]:
        return False
    body = note["content"] or ""
    if body != expected["content"] and not (allow_empty_content and body == ""):
        return False
    if (note["source_url"] or "") != expected["source_url"]:
        return False
    if (note["author"] or "") != expected["author"]:
        return False
    if (note["note_type"] or "") != expected["note_type"]:
        return False
    return True


def _rewrite_matching_note(conn, problem_id, expected, now: str) -> int:
    updated = 0
    allowed_titles = {expected["title"], *expected.get("also_titles", ())}
    allowed_bodies = {expected["content"], *expected.get("also_contents", ())}
    if expected.get("also_content"):
        allowed_bodies.add(expected["also_content"])
    for note in _notes_for_problem(conn, problem_id):
        title = note["title"] or ""
        body = note["content"] or ""
        if title not in allowed_titles or body not in allowed_bodies:
            continue
        candidate = dict(expected)
        candidate["title"] = title
        candidate["content"] = body
        if not _note_fingerprint_matches(note, candidate):
            continue
        conn.execute(
            "UPDATE research_notes SET title = ?, content = ?, author = ?, updated_at = ? "
            "WHERE id = ?",
            (
                expected["new_title"],
                expected["new_content"],
                expected.get("new_author", note["author"]),
                now,
                note["id"],
            ),
        )
        updated += 1
    return updated


def _replace_title(conn, slug: str, old: str, new: str, now: str) -> int:
    row = conn.execute(
        "SELECT id, title FROM problems WHERE slug = ?",
        (slug,),
    ).fetchone()
    if row is None or (row["title"] or "") != old:
        return 0
    conn.execute(
        "UPDATE problems SET title = ?, updated_at = ? WHERE id = ?",
        (new, now, row["id"]),
    )
    return 1


def _update_note(conn, note_id, *, title, content, source_url, author, note_type, now) -> None:
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, source_url = ?, author = ?, "
        "note_type = ?, updated_at = ? WHERE id = ?",
        (title, content, source_url, author, note_type, now, note_id),
    )


def _repoint_corrections(conn, old_note_id, new_note_id, new_title: str) -> None:
    """Keep corrections attached when an exact original note is deleted."""
    if "note_correction_submissions" not in _tables(conn):
        return
    conn.execute(
        "UPDATE note_correction_submissions SET note_id = ?, note_title = ? WHERE note_id = ?",
        (new_note_id, new_title, old_note_id),
    )


def _delete_note(conn, note_id, *, replacement_id=None, replacement_title: str | None = None) -> bool:
    """Delete a note after repointing its corrections. Return False if unsafe."""
    if replacement_id is None:
        pending = None
        if "note_correction_submissions" in _tables(conn):
            pending = conn.execute(
                "SELECT id FROM note_correction_submissions WHERE note_id = ?",
                (note_id,),
            ).fetchone()
        if pending is not None:
            return False
    else:
        _repoint_corrections(conn, note_id, replacement_id, replacement_title or "")
    conn.execute("DELETE FROM research_notes WHERE id = ?", (note_id,))
    return True


def _care_old_notes(conn, problem_id):
    """Return care-robot notes that still match the original seeded fingerprint.

    A note matches only when title, text, source URL, author, and type equal the
    original seed. Content review cleared those duplicate bodies to "", so an
    otherwise exact original note with empty text is treated as the same note.
    A curator note that reuses an original title, or that changes source, author,
    type, or text, is left out.
    """
    matched = []
    for row in _notes_for_problem(conn, problem_id):
        for original in CARE_OLD_NOTES:
            if _note_fingerprint_matches(row, original, allow_empty_content=True):
                matched.append(row)
                break
    return matched


def _fix_road(conn, now: str) -> int:
    updated = 0
    updated += _replace_title(conn, ROAD_SLUG, ROAD_V2_TITLE, ROAD_OLD_TITLE, now)
    updated += _replace_any_in_description(
        conn, ROAD_SLUG, (ROAD_V1_OPENING, ROAD_OLD_OPENING), ROAD_NEW_OPENING, now
    )
    updated += _replace_in_description(conn, ROAD_SLUG, ROAD_OLD_TOOLS, ROAD_NEW_TOOLS, now)
    updated += _replace_in_description(conn, ROAD_SLUG, ROAD_OLD_PROGRESS, ROAD_NEW_PROGRESS, now)
    updated += _replace_in_description(
        conn, ROAD_SLUG, ROAD_OLD_EXISTING_TOOLS, ROAD_NEW_EXISTING_TOOLS, now
    )
    updated += _replace_any_in_description(
        conn, ROAD_SLUG, (ROAD_V2_EXISTING, ROAD_V1_EXISTING, ROAD_OLD_EXISTING), ROAD_V2_EXISTING, now
    )
    row = _problem_row(conn, ROAD_SLUG)
    if row is None:
        return updated
    for expected in (*ROAD_NOTE_REWRITES, ROAD_PIARC_REWRITE):
        changed = _rewrite_matching_note(conn, row["id"], expected, now)
        if changed:
            _touch_problem(conn, row["id"], now)
            updated += changed
    if "problem_media" in _tables(conn):
        caption = conn.execute(
            "UPDATE problem_media SET caption = ? WHERE problem_id = ? AND caption = ?",
            (ROAD_NEW_CAPTION, row["id"], ROAD_OLD_CAPTION),
        )
        if caption.rowcount:
            _touch_problem(conn, row["id"], now)
            updated += 1
    expected_old = {
        "title": ROAD_OLD_NOTE_TITLE,
        "content": ROAD_OLD_NOTE_CONTENT,
        "source_url": ROAD_OLD_NOTE_SOURCE,
        "author": ROAD_OLD_NOTE_AUTHOR,
        "note_type": ROAD_OLD_NOTE_TYPE,
    }
    note = None
    for candidate in _notes_for_problem(conn, row["id"]):
        if _note_fingerprint_matches(candidate, expected_old):
            note = candidate
            break
    if note is None:
        return updated
    replacement = _note_by_title(conn, row["id"], ROAD_2026_NOTE_TITLE)
    replacement_id = replacement["id"] if replacement is not None else None
    if _delete_note(
        conn,
        note["id"],
        replacement_id=replacement_id,
        replacement_title=ROAD_2026_NOTE_TITLE if replacement is not None else None,
    ):
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def _fix_care(conn, now: str) -> int:
    row = _problem_row(conn, CARE_SLUG)
    if row is None:
        return 0
    problem_id = row["id"]
    existing_new = _note_by_title(conn, problem_id, CARE_NEW_NOTE["title"])
    old_notes = _care_old_notes(conn, problem_id)
    updated = 0
    if existing_new is None and old_notes:
        keeper = old_notes[0]
        _update_note(
            conn,
            keeper["id"],
            title=CARE_NEW_NOTE["title"],
            content=CARE_NEW_NOTE["content"],
            source_url=CARE_NEW_NOTE["source_url"],
            author=CARE_NEW_NOTE["author"],
            note_type=CARE_NEW_NOTE["note_type"],
            now=now,
        )
        updated += 1
        for extra in old_notes[1:]:
            if _delete_note(
                conn,
                extra["id"],
                replacement_id=keeper["id"],
                replacement_title=CARE_NEW_NOTE["title"],
            ):
                updated += 1
        _touch_problem(conn, problem_id, now)
    elif existing_new is not None and old_notes:
        for extra in old_notes:
            if _delete_note(
                conn,
                extra["id"],
                replacement_id=existing_new["id"],
                replacement_title=CARE_NEW_NOTE["title"],
            ):
                updated += 1
        if updated:
            _touch_problem(conn, problem_id, now)
    v1_note = {
        "title": CARE_NEW_NOTE["title"],
        "content": CARE_V1_NOTE_CONTENT,
        "source_url": CARE_NEW_NOTE["source_url"],
        "author": CARE_NEW_NOTE["author"],
        "note_type": CARE_NEW_NOTE["note_type"],
    }
    if existing_new is not None and _note_fingerprint_matches(existing_new, v1_note):
        conn.execute(
            "UPDATE research_notes SET content = ?, updated_at = ? WHERE id = ?",
            (CARE_NEW_NOTE["content"], now, existing_new["id"]),
        )
        _touch_problem(conn, problem_id, now)
        updated += 1
    return updated


def _fix_cervical(conn, now: str) -> int:
    updated = 0
    updated += _replace_title(conn, CERVICAL_SLUG, CERVICAL_OLD_TITLE, CERVICAL_NEW_TITLE, now)
    updated += _replace_title(conn, CERVICAL_SLUG, CERVICAL_V2_TITLE, CERVICAL_NEW_TITLE, now)
    updated += _replace_any_in_description(
        conn,
        CERVICAL_SLUG,
        (
            CERVICAL_V3_OPENING,
            CERVICAL_PREV_OPENING,
            CERVICAL_V2_OPENING,
            CERVICAL_V1_OPENING,
            CERVICAL_OLD_OPENING,
        ),
        CERVICAL_NEW_OPENING,
        now,
    )
    updated += _replace_in_description(
        conn, CERVICAL_SLUG, CERVICAL_OLD_BURDEN, CERVICAL_NEW_BURDEN, now
    )
    updated += _replace_in_description(
        conn, CERVICAL_SLUG, CERVICAL_V2_BURDEN, CERVICAL_NEW_BURDEN, now
    )
    updated += _replace_in_description(
        conn, CERVICAL_SLUG, CERVICAL_OLD_EXISTING, CERVICAL_NEW_EXISTING, now
    )
    updated += _replace_in_description(
        conn, CERVICAL_SLUG, CERVICAL_V2_EXISTING, CERVICAL_NEW_EXISTING, now
    )
    row = _problem_row(conn, CERVICAL_SLUG)
    if row is None:
        return updated
    for expected in (*CERVICAL_NOTE_REWRITES, CERVICAL_BOTTLENECK_REWRITE):
        changed = _rewrite_matching_note(conn, row["id"], expected, now)
        if changed:
            _touch_problem(conn, row["id"], now)
            updated += changed
    note = _note_by_title(conn, row["id"], CERVICAL_NOTE_TITLE)
    if note is None:
        # Batch 4 may already have rewritten the Lancet note title.
        for candidate in _notes_for_problem(conn, row["id"]):
            if (
                (candidate["source_url"] or "")
                in (LANCET_CERVICAL_DOI_URL, LANCET_CERVICAL_EUROPEPMC_URL)
                and (candidate["author"] or "") == "Sasieni P, Falcaro M (The Lancet)"
                and (candidate["note_type"] or "") == "Paper"
            ):
                note = candidate
                break
    if note is None:
        return updated
    content = note["content"] or ""
    source = note["source_url"] or ""
    author = note["author"] or ""
    note_type = note["note_type"] or ""
    if author != "Sasieni P, Falcaro M (The Lancet)" or note_type != "Paper":
        return updated
    if content not in (
        CERVICAL_OLD_NOTE_CONTENT,
        CERVICAL_V2_NOTE_CONTENT,
        CERVICAL_V2_NOTE_PLAIN,
        CERVICAL_V3_NOTE_CONTENT,
    ):
        return updated
    if source not in (LANCET_CERVICAL_DOI_URL, LANCET_CERVICAL_EUROPEPMC_URL):
        return updated
    new_source = LANCET_CERVICAL_DOI_URL if source == LANCET_CERVICAL_EUROPEPMC_URL else source
    conn.execute(
        "UPDATE research_notes SET content = ?, source_url = ?, updated_at = ? WHERE id = ?",
        (CERVICAL_NEW_NOTE_CONTENT, new_source, now, note["id"]),
    )
    _touch_problem(conn, row["id"], now)
    updated += 1
    return updated


def _fix_coral(conn, now: str) -> int:
    updated = 0
    updated += _replace_any_in_description(
        conn,
        CORAL_SLUG,
        (CORAL_V1_SENTENCE, CORAL_OLD_SENTENCE),
        CORAL_NEW_SENTENCE,
        now,
    )
    updated += _replace_in_description(
        conn, CORAL_SLUG, CORAL_OLD_PROGRESS, CORAL_NEW_PROGRESS, now
    )
    updated += _replace_in_description(
        conn, CORAL_SLUG, CORAL_OLD_EXISTING, CORAL_NEW_EXISTING, now
    )
    updated += _replace_in_description(
        conn, CORAL_SLUG, CORAL_V2_EXISTING, CORAL_NEW_EXISTING, now
    )
    row = _problem_row(conn, CORAL_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], CORAL_OLD_NOTE_TITLE)
    if (
        note is not None
        and (note["content"] or "") == CORAL_OLD_NOTE_CONTENT
        and (note["source_url"] or "") == NOAA_CORAL_URL
        and (note["author"] or "") == CORAL_OLD_AUTHOR
        and (note["note_type"] or "") == "Research Note"
    ):
        _update_note(
            conn,
            note["id"],
            title=CORAL_NEW_NOTE_TITLE,
            content=CORAL_NEW_NOTE_CONTENT,
            source_url=NOAA_CORAL_URL,
            author=CORAL_NEW_AUTHOR,
            note_type=note["note_type"],
            now=now,
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    else:
        note = _note_by_title(conn, row["id"], CORAL_V1_NOTE_TITLE)
        if (
            note is not None
            and (note["content"] or "") in (CORAL_V1_NOTE_CONTENT, CORAL_NEW_NOTE_CONTENT)
            and (note["author"] or "") == CORAL_OLD_AUTHOR
            and (note["note_type"] or "") == "Research Note"
            and (note["source_url"] or "") == NOAA_CORAL_URL
        ):
            conn.execute(
                "UPDATE research_notes SET content = ?, author = ?, updated_at = ? WHERE id = ?",
                (CORAL_NEW_NOTE_CONTENT, CORAL_NEW_AUTHOR, now, note["id"]),
            )
            _touch_problem(conn, row["id"], now)
            updated += 1
    for expected in CORAL_NOTE_REWRITES:
        changed = _rewrite_matching_note(conn, row["id"], expected, now)
        if changed:
            _touch_problem(conn, row["id"], now)
            updated += changed
    return updated


def _fix_electricity(conn, now: str) -> int:
    updated = 0
    updated += _replace_any_in_description(
        conn,
        ELECTRICITY_SLUG,
        (ELECTRICITY_V1_EXISTING, ELECTRICITY_OLD_EXISTING),
        ELECTRICITY_NEW_EXISTING,
        now,
    )
    row = _problem_row(conn, ELECTRICITY_SLUG)
    if row is None:
        return updated
    for expected in ELECTRICITY_NOTE_REWRITES:
        changed = _rewrite_matching_note(conn, row["id"], expected, now)
        if changed:
            _touch_problem(conn, row["id"], now)
            updated += changed
    note = _note_by_title(conn, row["id"], ELECTRICITY_NOTE_TITLE)
    if note is None:
        return updated
    content = note["content"] or ""
    if (
        content in (ELECTRICITY_OLD_NOTE_CONTENT, ELECTRICITY_V1_NOTE_CONTENT)
        and (note["source_url"] or "") == MISSION_300_URL
        and (note["author"] or "") == "World Bank Group"
        and (note["note_type"] or "") == "Existing Work"
    ):
        conn.execute(
            "UPDATE research_notes SET content = ?, updated_at = ? WHERE id = ?",
            (ELECTRICITY_NEW_NOTE_CONTENT, now, note["id"]),
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


OPEN_CALL_REWRITES = (
    (
        "Which road-safety audit or iRAP programs are missing from our map?",
        "Which road-safety audit or International Road Assessment Programme (iRAP) programs are missing from our map?",
        None,
        None,
    ),
    (
        "Which reef restoration programs are missing from our map?",
        None,
        "Name groups breeding or outplanting heat-tolerant corals, with sources.",
        "Name groups breeding heat-tolerant corals or planting them on reefs, with sources.",
    ),
    (
        "Which HPV vaccination or cervical screening programs are missing from our map?",
        "Which human papillomavirus (HPV) vaccination or cervical screening programs are missing from our map?",
        "Name country programs expanding vaccination, screening, or precancer treatment, with sources.",
        "Name country programs expanding vaccination, screening, or treatment of early cell changes that can become cancer, with sources.",
    ),
)


def _fix_open_call_jargon(conn) -> int:
    if "open_calls" not in _tables(conn):
        return 0
    updated = 0
    for old_title, new_title, old_hint, new_hint in OPEN_CALL_REWRITES:
        if new_title:
            cur = conn.execute(
                "UPDATE open_calls SET title = ? WHERE title = ?",
                (new_title, old_title),
            )
            updated += cur.rowcount or 0
        if old_hint and new_hint:
            cur = conn.execute(
                "UPDATE open_calls SET brief_hint = ? WHERE title = ? AND brief_hint = ?",
                (new_hint, new_title or old_title, old_hint),
            )
            updated += cur.rowcount or 0
    return updated


def apply_copy_findings(conn) -> list[str]:
    """Rewrite five problem pages in place, once.

    Returns immediately when ``copy_shareable_findings_v4`` is already set.
    A missing target problem is skipped; the others still update. The marker
    is written after that pass so later startups do not re-run the migration.
    """
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if "schema_meta" in tables and _meta(conn, COPY_FINDINGS_KEY) is not None:
        return []

    now = _utcnow()
    updated = 0
    updated += _fix_road(conn, now)
    updated += _fix_care(conn, now)
    updated += _fix_cervical(conn, now)
    updated += _fix_coral(conn, now)
    updated += _fix_electricity(conn, now)
    updated += _fix_open_call_jargon(conn)
    if "schema_meta" in tables:
        _set_meta(conn, COPY_FINDINGS_KEY, "done")
    if not updated:
        return []
    return [f"updated sourced copy on {updated} catalog rows"]
