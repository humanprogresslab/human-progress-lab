"""Curated Open roles pilot mapping.

Twelve problem pages, fifteen organization boards. Tokens were identity-checked
against public Greenhouse, Lever, and Ashby boards. Filters are plain keyword
lists: exclusions always win.
"""
from __future__ import annotations

# defaults_v2 exclusion list. The v3 migration upgrades only rows that still
# match this exact list, so later curator edits stay in place.
LEGACY_EXCLUDE_KEYWORDS_V2 = (
    "general application",
    "talent pool",
    "talent community",
    "don't see the job",
    "future opportunities",
    "sales",
    "marketing",
    "recruiter",
    "talent acquisition",
    "people operations",
    "hr",
    "administrative assistant",
    "admin assistant",
    "executive assistant",
    "finance",
    "legal",
    "counsel",
    "legal counsel",
    "account executive",
    "accounting",
    "accountant",
    "tax",
    "purchasing operations",
    "buyer",
    "contract administrator",
    "contract specialist",
    "contracts manager",
    "procurement",
    "payroll",
    "business development",
)

# Default exclusions for every mapping. Matching uses whole words or full
# phrases, not raw substrings. Bare "procurement" from defaults_v2 is omitted
# so Procurement Engineer stays listed. Supply chain, support, and business
# systems are excluded only in leadership or corporate phrases.
DEFAULT_EXCLUDE_KEYWORDS = tuple(
    keyword for keyword in LEGACY_EXCLUDE_KEYWORDS_V2 if keyword != "procurement"
) + (
    "customer success",
    "customer support",
    "technical support manager",
    "manager, technical support",
    "it support specialist",
    "facilities operations",
    "facilities manager",
    "director of supply chain",
    "director, supply chain",
    "director, global supply chain",
    "vp of supply chain",
    "vp, supply chain",
    "head of supply chain",
    "chief of supply chain",
    "supply chain director",
    "strategic sourcing",
    "procurement manager",
    "procurement director",
    "procurement lead",
    "director of procurement",
    "director, procurement",
    "vp of procurement",
    "head of procurement",
    "origination",
    "enterprise applications",
    "business systems manager",
    "business systems director",
    "director of business systems",
    "director, business systems",
    "recruiting",
    "human resources",
    "people partner",
    "people business partner",
    "vp, people",
    "vp of people",
    "head of people",
    "chief of staff",
    "financial",
    "fp&a",
    "attorney",
    "paralegal",
)

# Exact exclusion lists shipped at 8449a07 and 0ceacfc. Used only to upgrade
# rows that still match those defaults.
LEGACY_EXCLUDE_KEYWORDS_8449A07 = (
    "general application",
    "talent pool",
    "talent community",
    "don't see the job",
    "future opportunities",
    "sales",
    "marketing",
    "recruit",
    "finance",
    "legal",
    "counsel",
    "account executive",
    "accounting",
    "accountant",
    "business development",
)
LEGACY_EXCLUDE_KEYWORDS_0CEACFC = (
    "general application",
    "talent pool",
    "talent community",
    "don't see the job",
    "future opportunities",
    "sales",
    "marketing",
    "recruit",
    "recruiter",
    "talent acquisition",
    "people operations",
    "hr",
    "administrative assistant",
    "admin assistant",
    "executive assistant",
    "finance",
    "legal",
    "counsel",
    "legal counsel",
    "account executive",
    "accounting",
    "accountant",
    "tax",
    "purchasing",
    "buyer",
    "contract",
    "procurement",
    "payroll",
    "business development",
)
FORM_ENERGY_LEGACY_BOARD_URL = "https://jobs.ashbyhq.com/formenergy"
FORM_ENERGY_BOARD_URL = "https://formenergy.com/careers/open-jobs/"

PILOT_PAGES = (
    {
        "slug": "long-duration-energy-storage",
        "orgs": (
            {
                "organization": "Form Energy",
                "adapter": "ashby",
                "token": "formenergy",
                "board_url": FORM_ENERGY_BOARD_URL,
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "finding-many-cancers-early-with-a-single-blood-test",
        "orgs": (
            {
                "organization": "GRAIL",
                "adapter": "lever",
                "token": "grailbio",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting",
        "orgs": (
            {
                "organization": "Afresh",
                "adapter": "greenhouse",
                "token": "afresh",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "demonstrating-net-energy-fusion-power-for-clean-firm-electricity",
        "orgs": (
            {
                "organization": "Commonwealth Fusion Systems",
                "adapter": "lever",
                "token": "cfsenergy",
                "evidence_note": "Named in Existing work on this problem.",
            },
            {
                "organization": "Helion",
                "adapter": "ashby",
                "token": "helion",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "making-clean-firm-power-widely-available-with-enhanced-geothermal-systems",
        "orgs": (
            {
                "organization": "Fervo Energy",
                "adapter": "greenhouse",
                "token": "fervoenergy",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy",
        "orgs": (
            {
                "organization": "Kairos Power",
                "adapter": "greenhouse",
                "token": "kairospower",
                "evidence_note": "Named in Existing work on this problem.",
            },
            {
                "organization": "TerraPower",
                "adapter": "greenhouse",
                "token": "terrapowerllc",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "detecting-methane-super-emitters-from-space-so-leaks-can-be-fixed",
        "orgs": (
            {
                "organization": "Planet",
                "adapter": "greenhouse",
                "token": "planetlabs",
                "include_keywords": (
                    "methane",
                    "geospatial",
                    "spacecraft",
                    "remote sensing",
                    "satellite",
                ),
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "recovering-critical-battery-minerals-through-large-scale-battery-recycling",
        "orgs": (
            {
                "organization": "Redwood Materials",
                "adapter": "greenhouse",
                "token": "redwoodmaterials",
                "include_keywords": ("recycl",),
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "removing-weeds-without-herbicides-or-hand-labor-using-ai-laser-weeding-robots",
        "orgs": (
            {
                "organization": "Carbon Robotics",
                "adapter": "ashby",
                "token": "carbon-robotics",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "automating-recycling-sorting-at-material-recovery-facilities-with-ai-vision-robots",
        "orgs": (
            {
                "organization": "AMP Robotics",
                "adapter": "greenhouse",
                "token": "ampsortation",
                "evidence_note": "Named in Existing work on this problem.",
            },
            {
                "organization": "Glacier",
                "adapter": "ashby",
                "token": "glacier",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
    {
        "slug": "scaling-sustainable-aviation-fuel-beyond-waste-oils-with-e-fuels-and-atj",
        "orgs": (
            {
                "organization": "Twelve",
                "adapter": "ashby",
                "token": "twelve",
                "evidence_note": "Named in the Existing work description on this problem.",
            },
        ),
    },
    {
        "slug": "electrifying-industrial-process-heat-with-thermal-batteries-and-high-temperature-heat-pumps",
        "orgs": (
            {
                "organization": "Rondo Energy",
                "adapter": "greenhouse",
                "token": "rondoenergy",
                "evidence_note": "Named in Existing work on this problem.",
            },
        ),
    },
)

PILOT_SLUGS = tuple(page["slug"] for page in PILOT_PAGES)

BOARD_URLS = {
    "greenhouse": "https://job-boards.greenhouse.io/{token}",
    "lever": "https://jobs.lever.co/{token}",
    "ashby": "https://jobs.ashbyhq.com/{token}",
}


def mapping_filters(org: dict, exclude_keywords=None) -> dict:
    defaults = DEFAULT_EXCLUDE_KEYWORDS if exclude_keywords is None else exclude_keywords
    return {
        "include_keywords": list(org.get("include_keywords") or ()),
        "exclude_keywords": list(org.get("exclude_keywords") or defaults),
        "include_departments": list(org.get("include_departments") or ()),
        "exclude_departments": list(org.get("exclude_departments") or ()),
    }


def filters_json_for(org: dict, exclude_keywords=None) -> str:
    import json

    return json.dumps(mapping_filters(org, exclude_keywords), sort_keys=True)
