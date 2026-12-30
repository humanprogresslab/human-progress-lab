"""Assemble short-answer sentences from catalog text.

Sentence splitting keeps abbreviations such as ``Co.`` and ``U.S.`` intact.
Progress candidates that are verbless label fragments are skipped rather than
emitted.
"""
from __future__ import annotations

import re

ABBREV = (
    "U.S.", "U.K.", "U.N.", "E.U.", "St.", "Mr.", "Mrs.", "Ms.", "Dr.",
    "Prof.", "Inc.", "Ltd.", "Corp.", "Co.", "vs.", "etc.", "No.", "Fig.",
    "al.", "e.g.", "i.e.", "approx.", "Jan.", "Feb.", "Mar.", "Apr.",
    "Jun.", "Jul.", "Aug.", "Sep.", "Sept.", "Oct.", "Nov.", "Dec.",
)
PLACEHOLDER = "\u0000"
CAVEAT_RE = re.compile(
    r"^(This is one study|This is a single study|These findings|The study used)\b",
    re.I,
)
DEFINITION_RE = re.compile(
    r"^(?:[A-Z0-9][A-Za-z0-9 ./-]{0,48} is the |[A-Z0-9]{1,12} means )",
)
NAME_FRAGMENT_RE = re.compile(r"^[^:]{2,120}:\s+\S")
VERB_LIKE_RE = re.compile(
    r"\b(?:"
    r"is|are|was|were|be|been|being|am|"
    r"has|have|had|do|does|did|"
    r"can|could|will|would|may|might|must|should|"
    r"broke|break|breaks|broken|began|begin|begins|"
    r"happen|happens|happened|recommend|recommends|recommended|"
    r"lack|lacks|lacked|keep|keeps|kept|make|makes|made|"
    r"produce|produces|produced|let|lets|increase|increases|increased|"
    r"kill|kills|killed|prevent|prevents|prevented|earn|earns|earned|"
    r"suffer|suffers|suffered|report|reports|reported|"
    r"cover|covers|covered|limit|limits|limited|slow|slows|slowed|"
    r"block|blocks|blocked|face|faces|faced|help|helps|helped|"
    r"aim|aims|aimed|need|needs|needed|use|uses|used|"
    r"show|shows|showed|remain|remains|remained|"
    r"reach|reaches|reached|enter|enters|entered|"
    r"approve|approves|approved|announce|announces|announced|"
    r"launch|launches|launched|complete|completes|completed|"
    r"supply|supplies|supplied|match|matches|matched|"
    r"find|finds|found|cut|cuts|count|counts|counted|"
    r"trigger|triggers|triggered|outpace|outpaces|outpaced|"
    r"[A-Za-z]+(?:ed|ing)"
    r")\b",
    re.I,
)
FINITE_VERB_RE = re.compile(
    r"\b(?:"
    r"is|are|was|were|has|have|had|do|does|did|"
    r"can|could|will|would|may|might|must|should|"
    r"broke|began|begun|happen|happens|happened|"
    r"recommends|recommended|lacks|lacked|keeps|kept|"
    r"makes|made|produces|produced|lets|increases|increased|"
    r"kills|killed|prevents|prevented|earns|earned|"
    r"suffers|suffered|reports|reported|covers|covered|"
    r"limits|limited|slows|slowed|blocks|blocked|"
    r"faces|faced|helps|helped|aims|aimed|needs|needed|"
    r"uses|shows|showed|remains|remained|"
    r"reaches|reached|enters|entered|approves|approved|"
    r"announces|announced|launches|launched|"
    r"completes|completed|supplies|supplied|matches|matched|"
    r"finds|found|cuts|counts|counted|triggers|triggered|"
    r"outpaces|outpaced|raises|raised|detects|detected|"
    r"maps|mapped|publishes|published|stalls|stalled|"
    r"hinders|hindered|restricts|restricted|accounts|accounted|"
    r"discloses|disclosed|estimates|estimated|"
    r"introduces|introduced|intercepts|intercepted|"
    r"finishes|finished|starts|started|pilots|piloted|"
    r"said|says|took|takes|taken|gave|gives|given|"
    r"became|becomes|includes|included|requires|required|"
    r"allows|allowed|provides|provided|reduces|reduced|"
    r"improves|improved|expands|expanded|operates|operated|"
    r"installs|installed|recovers|recovered|compares|compared|"
    r"adds|added|builds|built|runs|ran|works|worked|"
    r"fails|failed|threatens|threatened|rises|rose|"
    r"falls|fell|drops|dropped|grows|grew|costs|"
    r"pays|paid|sells|sold|buys|bought|leads|led|"
    r"holds|held|brings|brought|comes|came|goes|went|"
    r"sees|saw|knows|knew|thinks|thought|means|meant|"
    r"seems|seemed|appears|appeared|continues|continued|"
    r"waits|waited|connects|connected|serves|served|"
    r"treats|treated|screens|screened|identifies|identified|"
    r"flags|flagged|warns|warned|protects|protected|"
    r"restores|restored|replaces|replaced|removes|removed|"
    r"destroys|destroyed|recycles|recycled|stores|stored|"
    r"generates|generated|captures|captured"
    r")\b",
    re.I,
)
LEADING_PARTICIPLE_RE = re.compile(
    r"^.{0,90}?\b(showing|based|used|deployed|supported|reviewed|cleared|launched|adding)\b",
    re.I,
)
MID_ENTITY_END_RE = re.compile(r"\b(?:Co|Inc)\.$")


def protect_abbreviations(text: str) -> str:
    out = text
    for abbr in sorted(ABBREV, key=len, reverse=True):
        out = out.replace(abbr, abbr.replace(".", PLACEHOLDER))
    return out


def restore_abbreviations(text: str) -> str:
    return text.replace(PLACEHOLDER, ".")


def split_sentences(text: str | None) -> list[str]:
    """Split on sentence endings without cutting abbreviations such as Co."""
    clean = re.sub(r"\s+", " ", text or "").strip()
    if not clean:
        return []
    protected = protect_abbreviations(clean)
    parts = re.split(r"(?<=[.!?])\s+", protected)
    out = []
    for part in parts:
        piece = restore_abbreviations(part).strip()
        if piece:
            out.append(piece)
    return out


def as_sentence(text: str | None) -> str:
    clean = re.sub(r"\s+", " ", text or "").strip()
    if not clean:
        return ""
    first = split_sentences(clean)
    piece = first[0] if first else clean
    if piece[-1] not in ".!?":
        piece += "."
    return piece


def has_verb_like_token(sentence: str) -> bool:
    return bool(VERB_LIKE_RE.search(sentence or ""))


def is_name_fragment(sentence: str) -> bool:
    return bool(NAME_FRAGMENT_RE.match((sentence or "").strip()))


def ends_mid_entity(sentence: str) -> bool:
    return bool(MID_ENTITY_END_RE.search((sentence or "").strip()))


def is_label_join(sentence: str) -> bool:
    """True for ``Name: fragment`` joins whose left side is a label, not a clause."""
    text = (sentence or "").strip()
    if not is_name_fragment(text):
        return False
    left = text.split(":", 1)[0]
    if "," in left or "(" in left or ")" in left:
        return True
    return not FINITE_VERB_RE.search(left)


def is_verbless_label_fragment(sentence: str) -> bool:
    text = (sentence or "").strip()
    if not text:
        return True
    if ends_mid_entity(text):
        return True
    if not has_verb_like_token(text):
        return True
    if is_label_join(text):
        return True
    return False


def _after_comma(text: str, start: int) -> bool:
    return text[:start].rstrip().endswith(",")


def has_main_clause_verb(sentence: str) -> bool:
    """True when the sentence has a finite verb that is not only a trailing participle."""
    text = (sentence or "").strip()
    if not text:
        return False
    lead = LEADING_PARTICIPLE_RE.search(text)
    if lead and not FINITE_VERB_RE.search(text[: lead.start(1)]):
        return False
    for match in FINITE_VERB_RE.finditer(text):
        if not _after_comma(text, match.start()):
            return True
    for match in re.finditer(r"(?<![-A-Za-z])[A-Za-z]+ed\b", text, flags=re.I):
        if not _after_comma(text, match.start()):
            return True
    return False


def usable_progress_sentence(sentence: str) -> bool:
    text = (sentence or "").strip()
    if len(text) < 40:
        return False
    if CAVEAT_RE.search(text):
        return False
    if DEFINITION_RE.search(text):
        return False
    if re.fullmatch(r".+ et al\.?", text):
        return False
    if is_verbless_label_fragment(text):
        return False
    if not has_main_clause_verb(text):
        return False
    return True


def first_usable_progress(text: str | None) -> str:
    """Return the first usable progress sentence, or ``""`` to skip."""
    parts = split_sentences(text)
    caveats = []
    for part in parts:
        piece = part if part[-1:] in ".!?" else part + "."
        if CAVEAT_RE.search(piece):
            caveats.append(piece)
            continue
        if usable_progress_sentence(piece):
            return " ".join(caveats + [piece]) if caveats else piece
    return ""
