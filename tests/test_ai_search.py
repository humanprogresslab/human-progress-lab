"""JSON-LD, /llms.txt, and problem-page short answers."""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from pathlib import Path

from markupsafe import escape

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION
from app.short_answer_assemble import (
    ends_mid_entity,
    first_usable_progress,
    has_verb_like_token,
    is_name_fragment,
    split_sentences,
    usable_progress_sentence,
)
from app.short_answers import (
    CSV_PATH,
    PREVIOUS_CSV_PATH,
    PRIOR_CSV_PATHS,
    SHORT_ANSWER_SEED_KEY,
    SHORT_ANSWER_SEED_V1_KEY,
    SHORT_ANSWER_SEED_V2_KEY,
    SHORT_ANSWER_SEED_V3_KEY,
    SHORT_ANSWER_SEED_V4_KEY,
    SHORT_ANSWER_SEED_V5_KEY,
    SHORT_ANSWER_SEED_V6_KEY,
    load_short_answer_rows,
)
from conftest import query

BASE = "https://human-progress-lab.vercel.app"
ROOT = Path(__file__).resolve().parent.parent
DATA_9961BBC = ROOT / "data" / "short-answers-9961bbc.csv"
DATA_D82765D = ROOT / "data" / "short-answers-d82765d.csv"
DATA_C9AF21D = ROOT / "data" / "short-answers-c9af21d.csv"
DATA_4888932 = ROOT / "data" / "short-answers-4888932.csv"
BASELINE_CSP = (
    "default-src 'self'; img-src 'self' data: https:; "
    "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
    "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
    "object-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
)
ISO_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$"
)
ABS_RE = re.compile(r"^https?://[^/]+/")
LD_RE = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>',
    flags=re.S,
)


def public_client(db_path, **overrides):
    app = create_app(
        TestConfig, DATABASE=str(db_path), PUBLIC_BASE_URL=BASE, SEED_SAMPLE_DATA=True, **overrides
    )
    return app.test_client()


def extract_ld(html):
    blocks = LD_RE.findall(html)
    assert blocks, "missing JSON-LD block"
    parsed = [json.loads(block) for block in blocks]
    return parsed


def format_visible_date(value):
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt.strftime("%b %-d, %Y")


def assert_absolute(url):
    assert isinstance(url, str) and ABS_RE.match(url), url


def test_schema_version_includes_short_answer(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert SCHEMA_VERSION == 14
    cols = {row[1] for row in query(db_path, "PRAGMA table_info(problems)")}
    assert "short_answer" in cols
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "14"


def test_short_answer_csv_has_95_sourced_rows():
    rows = load_short_answer_rows()
    assert CSV_PATH == ROOT / "data" / "short-answers.csv"
    assert len(rows) == 95
    slugs = [row["slug"] for row in rows]
    assert len(slugs) == len(set(slugs))
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == [
            "slug",
            "short_answer",
            "source_fields_used",
            "changed_vs_previous",
        ]
    for row in rows:
        assert row["short_answer"]
        if row["source_fields_used"] not in {
            "SME domain review replacement",
            "QA round 2 rewrite",
            "QA round 4 rewrite",
            "CPO rule 1 rewrite",
        }:
            assert row["source_fields_used"].startswith("description")
            assert "Bottleneck" in row["source_fields_used"]
        assert row["changed_vs_previous"] in {"yes", "no"}


def test_seed_fills_short_answers_and_does_not_overwrite(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    filled = query(
        db_path,
        "SELECT COUNT(*) FROM problems WHERE short_answer IS NOT NULL AND trim(short_answer) != ''",
    )[0][0]
    assert filled == 95
    csv_by_slug = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    db_rows = query(db_path, "SELECT slug, short_answer FROM problems")
    for row in db_rows:
        assert row["short_answer"] == csv_by_slug[row["slug"]]
    assert query(
        db_path, "SELECT value FROM schema_meta WHERE key = ?", (SHORT_ANSWER_SEED_KEY,)
    )[0][0] == "done"

    conn_sql = "UPDATE problems SET short_answer = ? WHERE slug = ?"
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(conn_sql, ("Curator edited short answer.", "antimicrobial-resistance"))
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        from app.db import init_db

        init_db()
    kept = query(
        db_path,
        "SELECT short_answer FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0][0]
    assert kept == "Curator edited short answer."


def test_short_answer_seed_runs_after_copy_markers(db_path):
    source = (ROOT / "app" / "db.py").read_text(encoding="utf-8")
    for fn in ("_init_sqlite", "_init_postgres"):
        start = source.index(f"def {fn}")
        end = source.index("\ndef ", start + 1)
        body = source[start:end]
        copy_at = body.index("apply_copy_plain_language")
        seed_at = body.index("seed_short_answers")
        assert copy_at < seed_at, fn

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    markers = {
        row[0]
        for row in query(
            db_path,
            "SELECT key FROM schema_meta WHERE key LIKE 'copy_plain_language%' "
            "OR key = ?",
            (SHORT_ANSWER_SEED_KEY,),
        )
    }
    assert "copy_plain_language_b3v4" in markers
    assert SHORT_ANSWER_SEED_KEY in markers


def test_short_answers_match_live_catalog_text(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    rows = load_short_answer_rows()
    assert len(rows) == 95
    problems = {
        row["slug"]: row
        for row in query(db_path, "SELECT id, slug, description, short_answer FROM problems")
    }
    for row in rows:
        problem = problems[row["slug"]]
        assert problem["short_answer"] == row["short_answer"]
        if row["source_fields_used"] in {
            "SME domain review replacement",
            "QA round 2 rewrite",
            "QA round 4 rewrite",
            "CPO rule 1 rewrite",
        }:
            continue
        notes = query(
            db_path,
            "SELECT title, content FROM research_notes WHERE problem_id = ?",
            (problem["id"],),
        )
        blob = (problem["description"] or "") + "\n" + "\n".join(
            f"{note['title'] or ''}\n{note['content'] or ''}" for note in notes
        )
        protected = row["short_answer"]
        for abbr in (
            "U.S.", "U.K.", "St.", "Dr.", "vs.", "al.", "Sep.", "Oct.", "Dec.",
            "Jan.", "Feb.", "Mar.", "Apr.", "Jun.", "Jul.", "Aug.", "Nov.",
        ):
            protected = protected.replace(abbr, abbr.replace(".", "\0"))
        for sent in re.split(r"(?<=[.!?])\s+", protected):
            piece = sent.replace("\0", ".")
            core = piece.rstrip(".")
            assert core in blob or piece in blob, (row["slug"], core)


def test_empty_short_answer_hides_block(db_path):
    client = public_client(db_path)
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET short_answer = NULL WHERE slug = 'antimicrobial-resistance'"
    )
    conn.commit()
    conn.close()
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert 'class="short-answer"' not in html
    assert "Short answer" not in html
    assert "Last updated:" in html


def test_problem_page_shows_short_answer_and_last_updated(db_path):
    client = public_client(db_path)
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    row = query(
        db_path,
        "SELECT short_answer, updated_at, created_at FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0]
    assert 'class="short-answer"' in html
    assert "Short answer" in html
    assert str(escape(row["short_answer"])) in html
    payload = extract_ld(html)[0]
    shown = format_visible_date(payload["dateModified"])
    assert f"Last updated: {shown}" in html
    assert payload["dateModified"][:10] == str(row["updated_at"])[:10]


def test_problem_jsonld_article_structure(db_path):
    client = public_client(db_path)
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert html.count('type="application/ld+json"') == 1
    payload = extract_ld(html)[0]
    assert payload["@context"] == "https://schema.org"
    assert payload["@type"] == "Article"
    for key in ("headline", "name", "description", "url", "dateModified", "publisher"):
        assert key in payload, key
    assert payload["headline"] == "Antimicrobial resistance"
    assert payload["name"] == payload["headline"]
    row = query(
        db_path,
        "SELECT description, created_at, updated_at FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0]
    assert payload["description"] == re.sub(r"\s+", " ", row["description"]).strip()
    assert_absolute(payload["url"])
    assert payload["url"] == f"{BASE}/problems/antimicrobial-resistance"
    assert ISO_RE.match(payload["dateModified"])
    if row["created_at"]:
        assert ISO_RE.match(payload["datePublished"])
    publisher = payload["publisher"]
    assert publisher["@type"] == "Organization"
    assert publisher["name"] == "Human Progress Lab"
    assert_absolute(publisher["url"])
    assert payload["citation"]
    for cite in payload["citation"]:
        assert cite["@type"] == "CreativeWork"
        assert cite.get("name")
        assert_absolute(cite["url"])
    if payload.get("mentions"):
        for org in payload["mentions"]:
            assert org["@type"] == "Organization"
            assert org["name"]
            if org.get("url"):
                assert_absolute(org["url"])
        assert payload["about"] == payload["mentions"]


def test_homepage_jsonld_organization_and_website(db_path):
    html = public_client(db_path).get("/").data.decode()
    payload = extract_ld(html)[0]
    assert payload["@context"] == "https://schema.org"
    types = {item["@type"]: item for item in payload["@graph"]}
    org = types["Organization"]
    site = types["WebSite"]
    assert org["name"] == "Human Progress Lab"
    assert_absolute(org["url"])
    assert site["name"] == "Human Progress Lab"
    assert_absolute(site["url"])
    action = site["potentialAction"]
    assert action["@type"] == "SearchAction"
    assert "{search_term_string}" in action["target"]
    assert action["target"].startswith(BASE)


def test_jsonld_escapes_script_breakers(db_path):
    client = public_client(db_path)
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = 'antimicrobial-resistance'",
        ('Break </script><script>alert(1)</script>', 'Desc </script> still here.'),
    )
    conn.commit()
    conn.close()
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    block = LD_RE.search(html).group(1)
    assert "</script>" not in block
    assert "<" not in block
    payload = json.loads(block)
    assert payload["headline"] == "Break </script><script>alert(1)</script>"
    assert "<script>alert(1)</script>" not in html.split('application/ld+json">', 1)[1].split("</script>", 1)[0]


def test_csp_unchanged_with_jsonld(db_path):
    client = public_client(db_path)
    home = client.get("/")
    problem = client.get("/problems/antimicrobial-resistance")
    llms = client.get("/llms.txt")
    assert home.headers["Content-Security-Policy"] == BASELINE_CSP
    assert problem.headers["Content-Security-Policy"] == BASELINE_CSP
    assert llms.headers["Content-Security-Policy"] == BASELINE_CSP
    assert "unsafe-inline" not in home.headers["Content-Security-Policy"].split("script-src")[1].split(";")[0]


def test_llms_txt_lists_catalog_from_database(db_path):
    client = public_client(db_path)
    response = client.get("/llms.txt")
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "text/plain; charset=utf-8"
    assert "public" in response.headers["Cache-Control"]
    body = response.data.decode()
    assert body.startswith("# Human Progress Lab\n")
    assert (
        "> Human Progress Lab is a public catalog of real human problems, from affordable "
        "housing and clean water to disease prevention and energy."
    ) in body
    assert "Aiming AI, science, and builders at real human problems" in body
    assert "This is a free, public catalog of 95 real human problems." in body
    for path in ("/", "/open-questions", "/about", "/privacy", "/suggest", "/partner"):
        assert f"]({BASE}{path})" in body
    rows = query(db_path, "SELECT slug, title, description FROM problems")
    assert len(rows) == 95
    for row in rows:
        assert f"]({BASE}/problems/{row['slug']})" in body
        assert row["title"] in body
    robots = client.get("/robots.txt").data.decode()
    assert "Allow: /" in robots
    assert "Disallow:" not in robots
    sitemap = client.get("/sitemap.xml").data.decode()
    assert f"{BASE}/llms.txt" not in sitemap


def test_curator_can_edit_short_answer(db_path):
    from conftest import ensure_signed_in

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    ensure_signed_in(client)
    problem = query(db_path, "SELECT * FROM problems WHERE slug = 'antimicrobial-resistance'")[0]
    response = client.post(
        f"/problems/{problem['id']}/edit",
        data={
            "title": problem["title"],
            "description": problem["description"],
            "domain": problem["domain"],
            "status": problem["status"],
            "priority": problem["priority"],
            "stage": problem["stage"],
            "progress": str(problem["progress"]),
            "short_answer": "Edited short answer for curator review.",
        },
    )
    assert response.status_code == 302
    saved = query(db_path, "SELECT short_answer FROM problems WHERE id = ?", (problem["id"],))[0][0]
    assert saved == "Edited short answer for curator review."
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert "Edited short answer for curator review." in html


REVIEW_PATH = ROOT / "tests" / "fixtures" / "pr45-short-answers-domain-review.md"


def parse_report_replacements(path=REVIEW_PATH):
    replacements = {}
    current_slug = None
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        heading = re.match(r"^### (\S+) — (MUST-FIX|SHOULD-FIX)\s*$", lines[i])
        if heading:
            current_slug = heading.group(1)
        if lines[i] == "Replacement:" and current_slug:
            i += 1
            chunks = []
            while (
                i < len(lines)
                and lines[i].strip()
                and not lines[i].startswith("### ")
                and not lines[i].startswith("## ")
            ):
                chunks.append(lines[i])
                i += 1
            replacements[current_slug] = "\n".join(chunks).strip()
            continue
        i += 1
    return replacements


def test_csv_matches_domain_review_replacements():
    replacements = parse_report_replacements()
    assert replacements, "domain review report has no Replacement blocks"
    csv_by_slug = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    missing = [slug for slug in replacements if slug not in csv_by_slug]
    assert missing == []
    round2_sme_edits = {
        "eliminating-cervical-cancer-through-hpv-vaccination-and-screening",
        "demonstrating-net-energy-fusion-power-for-clean-firm-electricity",
        "destroying-pfas-forever-chemicals-in-water-and-waste",
        "expanding-access-to-sickle-cell-screening-pediatric-hydroxyurea-and-curative-therapies",
        "securing-biological-ai-design-tools-against-pathogen-misuse",
        "controlling-toxic-freshwater-harmful-algal-blooms-and-nutrient-runoff",
        "developing-broad-spectrum-antivirals-ready-for-the-next-viral-outbreak",
    }
    rule1_changed = {
        row["slug"]
        for row in csv.DictReader((ROOT / "data" / "short-answers-c9af21d.csv").open(encoding="utf-8"))
        if row["short_answer"] != csv_by_slug[row["slug"]]
    }
    for slug, text in replacements.items():
        if slug in round2_sme_edits or slug in rule1_changed:
            continue
        assert csv_by_slug[slug] == text, slug
    cervical = csv_by_slug["eliminating-cervical-cancer-through-hpv-vaccination-and-screening"]
    assert "compared with 23.1 deaths expected without vaccination, based on past death rates" in cervical
    assert "2000–2014" not in cervical
    assert "historical" not in cervical
    assert "continued" not in cervical
    assert (
        "the authors describe this as an observational study, so it shows a link, not proof of cause."
        in cervical
    )


def test_cervical_jsonld_and_llms_use_updated_baseline(db_path):
    client = public_client(db_path)
    slug = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
    phrase = "compared with 23.1 deaths expected without vaccination, based on past death rates"
    html = client.get(f"/problems/{slug}").data.decode()
    payload = extract_ld(html)[0]
    description = payload["description"]
    assert phrase in description
    assert "2000–2014" not in description
    assert "2000-2014" not in description
    llms = client.get("/llms.txt").data.decode()
    line = next(item for item in llms.splitlines() if f"/problems/{slug}" in item)
    assert phrase in line
    assert "2000–2014" not in line
    assert "2000-2014" not in line
    assert "2000–2014" not in llms
    assert "2000-2014" not in llms


def test_short_answers_avoid_verbless_label_fragments_and_abbreviation_cuts():
    for row in load_short_answer_rows():
        for sentence in split_sentences(row["short_answer"]):
            assert not ends_mid_entity(sentence), (row["slug"], sentence)
            if is_name_fragment(sentence) and not has_verb_like_token(sentence):
                raise AssertionError((row["slug"], sentence))
            left = sentence.split(":", 1)[0] if ":" in sentence else ""
            if is_name_fragment(sentence) and ("," in left or "(" in left or ")" in left):
                raise AssertionError((row["slug"], sentence))


def test_sentence_split_keeps_company_abbreviations():
    text = (
        "Reported in August 2026, Contemporary Amperex Technology Co. Ltd. "
        "began commercial sodium-ion deliveries."
    )
    assert split_sentences(text) == [text]
    assert split_sentences("See U.S. Food and Drug Administration (FDA) guidance.") == [
        "See U.S. Food and Drug Administration (FDA) guidance."
    ]
    assert first_usable_progress(
        "Reported in August 2026, Contemporary Amperex Technology Co."
    ) == ""


def test_generator_skips_verbless_progress_fragments():
    fragments = [
        "Afresh artificial intelligence (AI) platform, deployed in 12,500+ grocery departments as of April 2026.",
        "Kairos Power: broke ground on its Hermes demonstration reactor.",
        "Pano AI camera systems, based on artificial intelligence and used by western U.S. states and communities.",
        "PlantVillage (Penn State): PlantVillage+ / Nuru apps used by small-scale farmers in Kenya and elsewhere in Africa.",
        "2024 Chemistry of Materials critique by Cheetham and Seshadri.",
        "Google DeepMind SL2T, sign-language-to-text, model, launched Aug 2026.",
        "Research showing heat-health emergencies can be forecast at least a week ahead (Nature Medicine, 2025).",
    ]
    for fragment in fragments:
        assert not usable_progress_sentence(fragment), fragment
        assert first_usable_progress(fragment) == ""
    kept = "On December 11, 2025, the FDA approved two new oral therapies."
    assert usable_progress_sentence(kept)
    assert first_usable_progress(kept) == kept
    raised = (
        "Form Energy raises $750M in a Series G funding round, a late private "
        "funding round (Aug 2026), to scale 100-hour iron-air battery manufacturing."
    )
    assert usable_progress_sentence(raised)
    assert not usable_progress_sentence(
        "Singapore PUB, the national water agency: NEWater, its highly purified "
        "recycled water, supplies about 40% of Singapore's water demand."
    )
    assert not usable_progress_sentence(
        "dsm-firmenich Bovaer (3-NOP): reported over 1 million metric tons of "
        "carbon dioxide equivalent (CO₂e) avoided since 2022."
    )


def _upgrade_from_prior_csv(db_path, prior_path):
    import sqlite3

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    prior = {
        row["slug"]: row["short_answer"]
        for row in load_short_answer_rows(prior_path)
    }
    current = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    conn = sqlite3.connect(db_path)
    for slug, text in prior.items():
        conn.execute(
            "UPDATE problems SET short_answer = ? WHERE slug = ?",
            (text, slug),
        )
    conn.execute(
        "UPDATE problems SET short_answer = ? WHERE slug = 'carbon-dioxide-removal-at-scale'",
        ("Curator kept this carbon removal answer.",),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (SHORT_ANSWER_SEED_KEY,))
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, 'done')",
        (SHORT_ANSWER_SEED_V1_KEY,),
    )
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        from app.db import init_db

        init_db()
    rows = {
        row["slug"]: row["short_answer"]
        for row in query(db_path, "SELECT slug, short_answer FROM problems")
    }
    stale = [
        slug
        for slug, text in prior.items()
        if slug != "carbon-dioxide-removal-at-scale"
        and text != current[slug]
        and rows[slug] != current[slug]
    ]
    assert stale == []
    assert rows["carbon-dioxide-removal-at-scale"] == "Curator kept this carbon removal answer."
    for slug, text in current.items():
        if slug == "carbon-dioxide-removal-at-scale":
            continue
        assert rows[slug] == text, slug


def test_seed_upgrades_c42fc96_fill(db_path):
    _upgrade_from_prior_csv(db_path, PRIOR_CSV_PATHS[0])


def test_seed_upgrades_0b47214_fill(db_path):
    _upgrade_from_prior_csv(db_path, PREVIOUS_CSV_PATH)


def test_seed_upgrades_9961bbc_fill(db_path):
    _upgrade_from_prior_csv(db_path, DATA_9961BBC)


def test_seed_upgrades_d82765d_fill(db_path):
    _upgrade_from_prior_csv(db_path, DATA_D82765D)


def test_seed_upgrades_c9af21d_fill(db_path):
    _upgrade_from_prior_csv(db_path, DATA_C9AF21D)


def test_seed_upgrades_4888932_fill(db_path):
    _upgrade_from_prior_csv(db_path, DATA_4888932)


def test_seed_upgrades_ad7c3be_fill(db_path):
    _upgrade_from_prior_csv(db_path, PRIOR_CSV_PATHS[-1])


def test_seed_upgrades_ad7c3be_trailing_newline_fill(db_path):
    import csv
    import sqlite3

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    current = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    conn = sqlite3.connect(db_path)
    with PRIOR_CSV_PATHS[-1].open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            conn.execute(
                "UPDATE problems SET short_answer = ? WHERE slug = ?",
                (row["short_answer"], row["slug"]),
            )
    conn.execute(
        "UPDATE problems SET short_answer = ? WHERE slug = 'carbon-dioxide-removal-at-scale'",
        ("Curator kept this carbon removal answer.",),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (SHORT_ANSWER_SEED_KEY,))
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        from app.db import init_db

        init_db()
    stored = {
        row["slug"]: row["short_answer"]
        for row in query(db_path, "SELECT slug, short_answer FROM problems")
    }
    for slug, text in current.items():
        if slug == "carbon-dioxide-removal-at-scale":
            assert stored[slug] == "Curator kept this carbon removal answer."
        else:
            assert stored[slug] == text
            assert stored[slug] == stored[slug].strip()


ROUND3_PATH = ROOT / "tests" / "fixtures" / "pr45-round3-sme.md"


def parse_round3_sme(path=ROUND3_PATH):
    text = path.read_text(encoding="utf-8")
    fusion = text.split("## demonstrating-net-energy-fusion-power-for-clean-firm-electricity (full replacement)\n", 1)[1]
    fusion = fusion.split("\n## ", 1)[0].strip()
    bio = text.split("## securing-biological-ai-design-tools-against-pathogen-misuse (full replacement)\n", 1)[1]
    bio = bio.split("\n## ", 1)[0].strip()
    forest = text.split("## halting-deforestation-by-protecting-standing-forests (replace the THIRD sentence only)\n", 1)[1]
    forest = forest.strip()
    return fusion, bio, forest


def test_csv_matches_round3_sme_tweaks():
    fusion, bio, forest_third = parse_round3_sme()
    csv_by_slug = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    fusion_now = csv_by_slug["demonstrating-net-energy-fusion-power-for-clean-firm-electricity"]
    bio_now = csv_by_slug["securing-biological-ai-design-tools-against-pathogen-misuse"]
    assert "September 9, 2026" in fusion_now
    assert "Demo4" in fusion_now
    assert "electrically charged gas" in fusion_now
    assert "tritium" in fusion_now
    assert "harm as well as benefit" in bio_now
    assert "synthetic proteins similar to existing proteins" in bio_now
    forest = csv_by_slug["halting-deforestation-by-protecting-standing-forests"]
    sentences = forest.split(". ")
    assert len(sentences) == 3
    assert "sponsor" in forest_third
    assert "funding share sponsors were proposed to provide" in sentences[2]
    prior = {
        row["slug"]: row["short_answer"]
        for row in load_short_answer_rows(DATA_9961BBC)
    }
    prior_sentences = prior["halting-deforestation-by-protecting-standing-forests"].split(". ")
    assert sentences[0] == prior_sentences[0]
    assert sentences[1] == prior_sentences[1]


ROUND4_PATH = ROOT / "tests" / "fixtures" / "pr45-round4-sme.md"


def parse_round4_sme(path=ROUND4_PATH):
    text = path.read_text(encoding="utf-8")
    replacements = {}
    chunks = re.split(r"^## ", text, flags=re.M)
    for chunk in chunks:
        chunk = chunk.strip("\n")
        if not chunk.strip():
            continue
        slug, _, body = chunk.partition("\n")
        replacements[slug.strip()] = body.strip()
    return replacements


def test_csv_matches_round4_sme_replacements():
    replacements = parse_round4_sme()
    assert len(replacements) == 6
    csv_by_slug = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    missing = [slug for slug in replacements if slug not in csv_by_slug]
    assert missing == []
    geothermal = csv_by_slug[
        "making-clean-firm-power-widely-available-with-enhanced-geothermal-systems"
    ]
    assert "previously undeveloped site" in geothermal
    assert "Sep 30, 2026" in geothermal
    algal = csv_by_slug["controlling-toxic-freshwater-harmful-algal-blooms-and-nutrient-runoff"]
    assert "treatments applied in the water body itself" in algal
    antivirals = csv_by_slug[
        "developing-broad-spectrum-antivirals-ready-for-the-next-viral-outbreak"
    ]
    assert "Antiviral Drug Discovery Centers" in antivirals
    assert "21" in antivirals
    snake = csv_by_slug[
        "preventing-deaths-and-disability-from-snakebite-envenoming-with-recombinant-and-ai-designed-antivenoms"
    ]
    assert "minimum and optimum characteristics for new snakebite treatments" in snake
    assert "medicines made in living cells" in snake
    assert "December 31, 2025" in snake
    pfas = csv_by_slug[
        "replacing-pfas-forever-chemicals-in-textiles-coatings-and-food-packaging-with-fluorine-free-materials"
    ]
    assert "perform as well as PFAS" in pfas
    fish = csv_by_slug[
        "replacing-wild-caught-fishmeal-in-aquaculture-with-insect-algal-and-microbial-feed-proteins"
    ]
    assert fish == replacements[
        "replacing-wild-caught-fishmeal-in-aquaculture-with-insect-algal-and-microbial-feed-proteins"
    ]


RULE1_SME_PATH = ROOT / "tests" / "fixtures" / "pr45-rule1-sme.md"


def parse_rule1_sme_replacements(path=RULE1_SME_PATH):
    text = path.read_text(encoding="utf-8")
    replacements = {}
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        slug = part.splitlines()[0].strip()
        if "Replacement:\n" not in part:
            continue
        body = part.split("Replacement:\n", 1)[1].lstrip("\n")
        para = body.split("\n## ", 1)[0]
        if para.endswith("\n"):
            para = para[:-1]
        replacements[slug] = para
    return replacements


def test_short_answers_avoid_meaning_glosses():
    for row in load_short_answer_rows():
        assert ", meaning " not in row["short_answer"], row["slug"]


def test_csv_matches_rule1_sme_replacements():
    replacements = parse_rule1_sme_replacements()
    assert len(replacements) == 18
    raw = {}
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            raw[row["slug"]] = row["short_answer"]
    missing = [slug for slug in replacements if slug not in raw]
    assert missing == []
    for slug, text in replacements.items():
        assert raw[slug] == text.strip(), slug
        assert raw[slug].encode("utf-8") == text.strip().encode("utf-8"), slug


def test_short_answers_have_no_leading_or_trailing_whitespace():
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 95
    for row in rows:
        text = row["short_answer"]
        assert text == text.strip(), row["slug"]
        assert not text[:1].isspace(), row["slug"]
        assert not text[-1:].isspace(), row["slug"]


def test_v2_seed_updates_previous_fill_but_keeps_curator_edits(db_path):
    import sqlite3

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    previous = {
        row["slug"]: row["short_answer"]
        for row in load_short_answer_rows(PREVIOUS_CSV_PATH)
    }
    current = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET short_answer = ? WHERE slug = 'antimicrobial-resistance'",
        (previous["antimicrobial-resistance"],),
    )
    conn.execute(
        "UPDATE problems SET short_answer = ? WHERE slug = 'carbon-dioxide-removal-at-scale'",
        ("Curator kept this carbon removal answer.",),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (SHORT_ANSWER_SEED_KEY,))
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, 'done')",
        (SHORT_ANSWER_SEED_V1_KEY,),
    )
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        from app.db import init_db

        init_db()
    updated = query(
        db_path,
        "SELECT short_answer FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0][0]
    kept = query(
        db_path,
        "SELECT short_answer FROM problems WHERE slug = 'carbon-dioxide-removal-at-scale'",
    )[0][0]
    assert updated == current["antimicrobial-resistance"]
    assert kept == "Curator kept this carbon removal answer."
