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


def test_source_label_falls_back_to_domain_without_title():
    assert source_label("https://www.who.int/news/item/example") == "who.int"
    assert source_label("https://www.who.int/news/item/example", "") == "who.int"
    assert source_label("https://www.who.int/news/item/example", "https://www.who.int/news/item/example") == "who.int"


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
