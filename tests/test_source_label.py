"""Unit tests for readable source-link labels."""
from app.sources import format_source, public_source_href, source_label


EUROPE_PMC_API = (
    "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    "?query=EXT_ID:39068545%20AND%20SRC:MED&resultType=core&format=json"
)


def test_source_label_uses_clean_title_when_present():
    assert source_label("https://www.who.int/news/item/example", "World Health Organization") == (
        "World Health Organization"
    )


def test_source_label_falls_back_to_publisher_then_domain():
    assert source_label("https://www.who.int/news/item/example") == "World Health Organization"
    assert source_label("https://www.who.int/news/item/example", "") == "World Health Organization"
    assert source_label("https://www.who.int/news/item/example", "https://www.who.int/news/item/example") == (
        "World Health Organization"
    )
    assert source_label("https://doi.org/10.1016/S0140-6736(26)00918-9") == "doi.org"
    assert source_label("https://carb-x.org/") == "carb-x.org"
    assert source_label("https://www.nejm.org/doi/full/10.1056/example") == "New England Journal of Medicine"
    assert source_label("https://www.nature.com/articles/example") == "Nature"
    assert source_label("https://www.iea.org/reports/example") == "International Energy Agency"


def test_human_progress_lab_label_is_reserved_for_our_site():
    who = "https://www.who.int/publications/i/item/9789240093461"
    assert source_label(who, "Human Progress Lab") == "World Health Organization"
    assert source_label(who, "human progress lab") == "World Health Organization"
    own = "https://human-progress-lab.com/problems/antimicrobial-resistance"
    assert source_label(own) == "Human Progress Lab"
    assert source_label(own, "Human Progress Lab") == "Human Progress Lab"
    assert source_label("https://www.human-progress-lab.com/about") == "Human Progress Lab"


def test_europe_pmc_api_url_gets_article_href_and_publisher_label():
    formatted = format_source(EUROPE_PMC_API)
    assert formatted["label"] == "Europe PMC"
    assert formatted["href"] == "https://europepmc.org/article/MED/39068545"
    assert public_source_href(EUROPE_PMC_API) == "https://europepmc.org/article/MED/39068545"


def test_plain_https_href_is_unchanged():
    url = "https://doi.org/10.1016/S0140-6736(26)00918-9"
    formatted = format_source(url)
    assert formatted["href"] == url
    assert formatted["label"] == "doi.org"
