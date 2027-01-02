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
    "US Department of Energy Fusion Data Platform (data from DIII-D and MAST/MAST-U fusion machines)",
    "U.S. Department of Energy, DOE news",
    "The US Department of Energy's fusion roadmap lists remaining technical gaps across materials, plasma systems, fuel cycles and plant engineering.",
    "In an observational study testing how accurately it found disease, automated visual evaluation (AVE), an AI tool that reads photos of the cervix, found 60.1% of women with confirmed cancer or cell changes that can become cancer.",
    "Health workers looking by eye found 36.6% and the HPV test 90.4%; AVE wrongly flagged more women than eye checks, and this was research, not routine use.",
    "Among 1,832 people who tested positive for HPV, both the HPV group and the AI reading strongly predicted cell changes that can become cancer.",
    "Within each HPV group, the AI reading gave a more detailed prediction of cell changes that can become cancer.",
    "Build automated ways to collect road safety data in low- and middle-income countries, and report the results.",
    "Advance early pilot projects, the first projects to try an idea, such as iRAP's AiRAP project, whose pilot results have not yet been published.",
    "AiRAP works to improve access to AI and other data sources for road safety.",
    "IARC launched it in November 2021 to support development, evaluation and validation of AI algorithms for detecting cervical precancer and cancer. The image bank page loads its content with JavaScript, so access terms and license could not be read this run.",
)


def strip_verbatim_research(html: str) -> str:
    html = html_lib.unescape(html)
    for sentence in VERBATIM_RESEARCH:
        html = html.replace(sentence, " ")
    return html
