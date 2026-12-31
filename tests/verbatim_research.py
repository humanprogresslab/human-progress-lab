"""Exact Research strings that stay on the page and are skipped by catalog jargon checks.

Each entry is verbatim Research text. The surrounding section, header, and footer
stay in scope.
"""

import html as html_lib

# reason: verbatim Research text
VERBATIM_RESEARCH = (
    "Afresh, a US grocery AI company",
    "ReFED, a US nonprofit focused on food waste",
    "In April 2026, Afresh said its platform was live in more than 12,500 departments across 40 US states.",
    "It reported up to a 25% reduction in shrink, the grocery term for losses such as spoilage, and over 200 million pounds of food waste prevented, though these are the company's own figures.",
    "DOE Fusion Data Platform (DIII-D and MAST/MAST-U data)",
    "U.S. Department of Energy, DOE news",
    "The US Department of Energy's fusion roadmap lists remaining technical gaps across materials, plasma systems, fuel cycles and plant engineering.",
    "In this prospective, observational diagnostic accuracy study, AVE found 60.1% of women with confirmed precancer or worse, compared with 36.6% for health workers looking by eye and 90.4% for the HPV test.",
    "Among 1,832 HPV-positive participants, both the HPV group and the AI reading strongly predicted precancer.",
    "The AI reading added finer prediction of precancer within each HPV group.",
    "Build and report results for automated road safety data capture in low- and middle-income countries, advancing early pilots such as iRAP's AiRAP initiative whose pilot outcomes have not yet been published.",
)


def strip_verbatim_research(html: str) -> str:
    html = html_lib.unescape(html)
    for sentence in VERBATIM_RESEARCH:
        html = html.replace(sentence, " ")
    return html
