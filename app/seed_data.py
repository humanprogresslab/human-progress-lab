"""Starter content used when a fresh database is created, and starter research
notes for problems that do not have any yet. Keys in SAMPLE_NOTES are lower-cased
problem titles."""

SAMPLE_PROBLEMS = [
    {
        "title": "Antimicrobial resistance",
        "domain": "Health",
        "status": "Researching",
        "priority": "Critical",
        "description": (
            "Drug-resistant bacterial infections already cause well over a million deaths a year, "
            "and the pipeline of new antibiotics is thin because developing them is scientifically "
            "hard and commercially unattractive. Progress requires new drug classes, rapid "
            "diagnostics that prevent unnecessary antibiotic use, better stewardship, and funding "
            "models that reward antibiotics for being held in reserve."
        ),
    },
    {
        "title": "Long-duration energy storage",
        "domain": "Energy",
        "status": "In Progress",
        "priority": "High",
        "description": (
            "Wind and solar are now among the cheapest sources of electricity, but their output "
            "varies over hours, days, and seasons. Affordable storage that can discharge for tens "
            "to hundreds of hours would let clean power replace fossil generation reliably. "
            "Lithium-ion batteries cover short durations well; the gap is cheap, scalable storage "
            "for multi-day and seasonal needs."
        ),
    },
    {
        "title": "Foundational learning in low-income countries",
        "domain": "Education",
        "status": "Open",
        "priority": "High",
        "description": (
            "Hundreds of millions of children are in school but are not learning to read or do "
            "basic arithmetic. Evidence-backed approaches such as teaching at the right level, "
            "structured pedagogy, and targeted tutoring exist, yet scaling them with fidelity "
            "across education systems remains difficult."
        ),
    },
    {
        "title": "Safe drinking water and sanitation access",
        "domain": "Water & Sanitation",
        "status": "Open",
        "priority": "High",
        "description": (
            "Billions of people still lack safely managed drinking water or sanitation. The "
            "challenge is not only building infrastructure but keeping it working: maintenance, "
            "financing, water quality monitoring, and safe treatment of fecal waste."
        ),
    },
    {
        "title": "Carbon dioxide removal at scale",
        "domain": "Climate",
        "status": "Researching",
        "priority": "Medium",
        "description": (
            "Limiting warming is likely to require removing carbon dioxide from the atmosphere in "
            "addition to cutting emissions. Open questions include cost, energy use, durability of "
            "storage, land and resource footprints, and reliable measurement, reporting, and "
            "verification."
        ),
    },
    {
        "title": "Pandemic early detection and rapid response",
        "domain": "Biosecurity",
        "status": "Open",
        "priority": "Critical",
        "description": (
            "Detecting a novel outbreak within days, and responding with tests, vaccines, and "
            "protective equipment within weeks, would sharply reduce the human and economic cost "
            "of pandemics. Gaps include global wastewater and genomic surveillance coverage, data "
            "sharing, and surge manufacturing capacity."
        ),
    },
]

SAMPLE_NOTES = {
    "antimicrobial resistance": [
        {
            "title": "WHO bacterial priority pathogens list",
            "note_type": "Existing Work",
            "content": "WHO prioritizes drug-resistant bacteria to guide research and development and public-health action. Useful for choosing which pathogens a new program should target.",
            "source_url": "https://www.who.int/publications/i/item/9789240093461",
            "author": "World Health Organization",
        },
        {
            "title": "CARB-X funds early-stage antibiotic and diagnostic development",
            "note_type": "Organization",
            "content": "A global non-profit partnership that funds preclinical and early clinical development of antibiotics, vaccines, and diagnostics against drug-resistant bacteria.",
            "source_url": "https://carb-x.org/",
            "author": "CARB-X",
        },
        {
            "title": "Market failure: antibiotics are most valuable when used least",
            "note_type": "Bottleneck",
            "content": "New antibiotics are deliberately reserved, so sales volumes are low and developers struggle to recoup costs. Subscription-style 'pull' incentives are being piloted to fix this.",
            "source_url": None,
            "author": "Human Progress Lab",
        },
    ],
    "long-duration energy storage": [
        {
            "title": "LDES Council on multi-day storage technologies",
            "note_type": "Organization",
            "content": "Industry council tracking long-duration energy storage technologies (thermal, mechanical, electrochemical, chemical) and deployment pathways.",
            "source_url": "https://www.ldescouncil.com/",
            "author": "LDES Council",
        },
        {
            "title": "Cost per kWh of capacity matters more than efficiency for long durations",
            "note_type": "Research Note",
            "content": "Because multi-day storage cycles infrequently, the capital cost of the energy reservoir dominates. Technologies with cheap storage media (heat, compressed gas, hydrogen) may win even at lower round-trip efficiency.",
            "source_url": None,
            "author": "Human Progress Lab",
        },
    ],
    "foundational learning in low-income countries": [
        {
            "title": "Teaching at the Right Level (TaRL)",
            "note_type": "Existing Work",
            "content": "Approach developed by Pratham and J-PAL that groups children by learning level rather than age or grade. Multiple randomized evaluations show large gains in reading and arithmetic.",
            "source_url": "https://www.teachingattherightlevel.org/",
            "author": "Pratham / J-PAL",
        },
        {
            "title": "Global Education Evidence Advisory Panel smart buys",
            "note_type": "Paper",
            "content": "Synthesis ranking education interventions by cost-effectiveness; structured pedagogy and TaRL rank among the 'great buys'.",
            "source_url": "https://www.worldbank.org/en/topic/teachingandlearning/brief/global-education-evidence-advisory-panel",
            "author": "GEEAP",
        },
        {
            "title": "Scaling with fidelity inside government systems",
            "note_type": "Bottleneck",
            "content": "Programs that work in pilots often lose effectiveness when delivered at national scale. Understanding delivery, teacher support, and monitoring is the key open problem.",
            "source_url": None,
            "author": "Human Progress Lab",
        },
    ],
    "safe drinking water and sanitation access": [
        {
            "title": "WHO/UNICEF Joint Monitoring Programme",
            "note_type": "Existing Work",
            "content": "The official source for global estimates of progress on drinking water, sanitation, and hygiene, including the 'safely managed' service ladder.",
            "source_url": "https://washdata.org/",
            "author": "WHO/UNICEF JMP",
        },
        {
            "title": "Rural water point functionality",
            "note_type": "Bottleneck",
            "content": "A significant share of rural water points in sub-Saharan Africa are non-functional at any given time. Maintenance models and financing for repairs may matter as much as new construction.",
            "source_url": None,
            "author": "Human Progress Lab",
        },
    ],
    "carbon dioxide removal at scale": [
        {
            "title": "The State of Carbon Dioxide Removal report",
            "note_type": "Paper",
            "content": "Independent assessment of how much CDR is happening today, how much is proposed, and the gap to scenarios that limit warming.",
            "source_url": "https://www.stateofcdr.org/",
            "author": "State of CDR initiative",
        },
        {
            "title": "Measurement, reporting, and verification",
            "note_type": "Bottleneck",
            "content": "Buyers and regulators need confidence that removed carbon is additional and stays stored. MRV methods differ widely across pathways (forests, biochar, direct air capture, enhanced weathering).",
            "source_url": None,
            "author": "Human Progress Lab",
        },
    ],
    "pandemic early detection and rapid response": [
        {
            "title": "Wastewater surveillance as an early-warning layer",
            "note_type": "Research Note",
            "content": "Wastewater monitoring detected community transmission of SARS-CoV-2 and polio independently of clinical testing. Expanding coverage and sequencing in low-resource settings is a promising direction.",
            "source_url": None,
            "author": "Human Progress Lab",
        },
        {
            "title": "Coalition for Epidemic Preparedness Innovations (CEPI)",
            "note_type": "Organization",
            "content": "Funds vaccine development against epidemic threats and pursues a '100 Days Mission' to compress vaccine development timelines.",
            "source_url": "https://cepi.net/",
            "author": "CEPI",
        },
    ],
}

# ---------------------------------------------------------------- Phase 1 community seed
# Starter accounts exist only to give seeded threads an author. The password is a
# public demo credential; change or remove these accounts before a real launch.
SAMPLE_PASSWORD = "hpl-demo-password"

SAMPLE_USERS = [
    {"email": "maya.chen@example.org", "handle": "maya_chen", "display_name": "Maya Chen",
     "role_type": "researcher", "affiliation": "Institute for Progress Studies"},
    {"email": "diego.alvarez@example.org", "handle": "diego_builds", "display_name": "Diego Alvarez",
     "role_type": "builder", "affiliation": "Open Climate Hardware"},
    {"email": "priya.nair@example.org", "handle": "priya_funds", "display_name": "Priya Nair",
     "role_type": "funder", "affiliation": "Progress Ventures"},
    {"email": "sam.okafor@example.org", "handle": "sam_curious", "display_name": "Sam Okafor",
     "role_type": "curious", "affiliation": None},
    {"email": "lena.fischer@example.org", "handle": "lena_reports", "display_name": "Lena Fischer",
     "role_type": "journalist", "affiliation": "The Progress Review"},
]

SAMPLE_THREADS = [
    {
        "problem": "Antimicrobial resistance",
        "author": "maya_chen", "type": "existing_work",
        "title": "What the AMR pipeline looks like right now",
        "body": "Most candidates in clinical development are modifications of existing classes. The gap is genuinely new mechanisms, especially against Gram-negative bacteria. CARB-X and GARDP are the main early-stage funders to watch.",
        "source_url": "https://carb-x.org/",
        "comments": [
            {"author": "priya_funds", "body": "Agreed. Pull incentives like subscription payments seem to be the missing piece on the commercial side."},
            {"author": "sam_curious", "body": "Is there a public tracker of antibiotics in clinical trials that gets updated regularly?"},
        ],
        "upvotes": ["diego_builds", "priya_funds", "lena_reports"],
    },
    {
        "problem": "Antimicrobial resistance",
        "author": "lena_reports", "type": "discussion",
        "title": "How should we measure progress on AMR?",
        "body": "Deaths attributable to resistance, the number of new drug classes approved, and antibiotic consumption per capita all tell different stories. Which metric should this page track?",
        "comments": [{"author": "maya_chen", "body": "I'd track both burden (deaths) and pipeline novelty. They move on different timescales."}],
        "upvotes": ["sam_curious"],
    },
    {
        "problem": "Long-duration energy storage",
        "author": "diego_builds", "type": "working_on_it",
        "title": "Testing a low-cost thermal storage prototype",
        "body": "Our team is building a small thermal storage unit using abundant materials. Early goal: show round-trip cost per kWh of capacity well below lithium-ion for 100-hour discharge.",
        "comments": [{"author": "maya_chen", "body": "Would love to see the capacity cost assumptions. Are you including the power conversion equipment?"}],
        "upvotes": ["maya_chen", "priya_funds"],
    },
    {
        "problem": "Long-duration energy storage",
        "author": "priya_funds", "type": "blocker",
        "title": "Revenue models for multi-day storage are unclear",
        "body": "Storage that discharges a few times a year struggles to earn enough in today's electricity markets. Without market reforms or contracts, financing first-of-a-kind projects is hard.",
        "comments": [],
        "upvotes": ["diego_builds"],
    },
    {
        "problem": "Foundational learning in low-income countries",
        "author": "maya_chen", "type": "progress_update",
        "title": "More systems adopting teaching at the right level",
        "body": "Several education systems have adapted Teaching at the Right Level within government schools. The open question is whether gains hold when programs scale nationally.",
        "source_url": "https://www.teachingattherightlevel.org/",
        "comments": [{"author": "lena_reports", "body": "Are there independent evaluations of the government-led versions, not just NGO pilots?"}],
        "upvotes": ["sam_curious", "priya_funds", "diego_builds", "lena_reports"],
    },
    {
        "problem": "Safe drinking water and sanitation access",
        "author": "sam_curious", "type": "discussion",
        "title": "Should maintenance funding count as progress?",
        "body": "New wells and pipes are easy to count, but many stop working within a few years. Maybe the progress metric should be functioning services, not installations.",
        "comments": [{"author": "priya_funds", "body": "Yes. Some funders are moving to paying for verified uptime instead of construction."}],
        "upvotes": ["maya_chen"],
    },
    {
        "problem": "Carbon dioxide removal at scale",
        "author": "diego_builds", "type": "progress_update",
        "title": "Direct air capture costs are falling, slowly",
        "body": "New plants are coming online, but costs per tonne remain far above what most buyers will pay without subsidies or premium credits.",
        "source_url": "https://www.stateofcdr.org/",
        "comments": [],
        "upvotes": ["lena_reports", "sam_curious"],
    },
    {
        "problem": "Pandemic early detection and rapid response",
        "author": "lena_reports", "type": "blocker",
        "title": "Surveillance coverage is thinnest where risk is high",
        "body": "Genomic and wastewater surveillance capacity is concentrated in high-income countries. Expanding coverage elsewhere is mostly a funding and training problem, not a technical one.",
        "comments": [{"author": "maya_chen", "body": "Regional sequencing hubs have helped, but sustained funding between outbreaks is the hard part."}],
        "upvotes": ["diego_builds", "priya_funds"],
    },
]
