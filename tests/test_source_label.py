"""Unit tests for readable source-link labels."""
from app.sources import format_source, is_cdn_or_redirect_host, public_source_href, source_label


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
    assert source_label("https://doi.org/10.1016/S0140-6736(26)00918-9") == "The Lancet"
    assert source_label("https://carb-x.org/") == (
        "Combating Antibiotic-Resistant Bacteria Biopharmaceutical Accelerator (CARB-X)"
    )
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
    assert formatted["label"] == "The Lancet"


def test_source_label_priority_title_then_author_then_publisher():
    url = "https://www.fda.gov/news-events/press-announcements/example"
    assert source_label(url, "Stored source title", "Kevin Outterson") == "Stored source title"
    assert source_label(url, None, "U.S. Food and Drug Administration (FDA)") == (
        "U.S. Food and Drug Administration (FDA)"
    )
    assert source_label(url, None, "Human Progress Lab") == (
        "U.S. Food and Drug Administration (FDA)"
    )
    assert source_label(
        "https://doi.org/10.1377/hlthaff.2021.00688", None, "Kevin Outterson"
    ) == "Kevin Outterson"
    assert source_label(
        "https://doi.org/10.1377/hlthaff.2021.00688", None, "Human Progress Lab"
    ) == "Health Affairs"


def test_cdn_and_redirect_hosts_are_never_labels():
    giga = "https://s48226.pcdn.co/wp-content/uploads/2026/07/ITU_UNICEF_The-Giga-2025-Report.pdf"
    assert source_label(giga, None, "ITU and UNICEF") == "ITU and UNICEF"
    assert "pcdn.co" not in source_label(giga)
    assert source_label("https://bit.ly/example-source") != "bit.ly"
    assert source_label("https://d111111abcdef8.cloudfront.net/report.pdf") != (
        "d111111abcdef8.cloudfront.net"
    )
    amazon = source_label("https://files.example.amazonaws.com/report.pdf")
    assert amazon != "Source"
    assert "amazonaws" not in amazon
    assert source_label("https://assets.refed.org/report.pdf") == "ReFED"
    assert source_label("https://documents1.worldbank.org/report.pdf") == "World Bank"


def test_cnevpost_is_not_matched_as_t_co():
    assert is_cdn_or_redirect_host("cnevpost.com") is False
    assert is_cdn_or_redirect_host("news.cnevpost.com") is False
    url = "https://cnevpost.com/2026/12/10/catl-begins-batch-production-sodium-energy-storage-systems/"
    label = source_label(url, None, "Human Progress Lab")
    assert label == "cnevpost.com"
    assert label != "Source"
    assert label != "t.co"


def test_t_co_matches_only_the_exact_host_or_a_subdomain():
    assert is_cdn_or_redirect_host("t.co") is True
    assert is_cdn_or_redirect_host("www.t.co") is True
    assert is_cdn_or_redirect_host("mobile.t.co") is True
    assert is_cdn_or_redirect_host("cnevpost.com") is False
    label = source_label("https://t.co/abc123")
    assert label != "t.co"
    assert label != "Source"
    assert "t.co" not in label


def test_journal_and_publisher_names_replace_doi_and_bare_hosts():
    assert source_label("https://doi.org/10.1016/j.soisec.2022.100061", None, "Human Progress Lab") == "Soil Security"
    assert source_label("https://doi.org/10.1016/j.esr.2024.101294", None, "Human Progress Lab") == "Energy Strategy Reviews"
    assert source_label(
        "https://doi.org/10.1016/s0140-6736%2824%2901296-0", None, "Human Progress Lab"
    ) == "The Lancet"
    assert source_label("https://nfb.org/resources/example", None, "Human Progress Lab") == (
        "National Federation of the Blind"
    )
    assert source_label("https://proceedings.mlr.press/v362/hu26a.html", None, "Human Progress Lab") == (
        "Proceedings of Machine Learning Research"
    )
