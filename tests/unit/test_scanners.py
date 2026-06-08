"""Unit tests for the deterministic prose-quality scanners.

These pin the word frozensets, regexes, and rhythm thresholds that ARE the
product. Stdlib only — runs on Python 3.9.
"""

from ai_prose_guardrails import (
    scan_for_ai_tells,
    scan_for_genuineness,
    scan_for_peer_voice,
    scan_for_quality_gates,
    scan_for_rhythm,
    scan_for_specificity,
    scan_for_vignette_discipline,
)


# ── AI-tell hard-block words ────────────────────────────────────

def test_hard_block_words_are_flagged():
    body = (
        "We delve into the data to leverage a robust tapestry of insight, "
        "creating seamless synergy across the board."
    )
    hits = scan_for_ai_tells(body)
    flagged = {h.split("hard: ")[1] for h in hits if h.startswith("hard: ")}
    for word in ("delve", "leverage", "robust", "tapestry", "seamless", "synergy"):
        assert word in flagged, f"{word} should be hard-block flagged"


def test_clean_human_sentence_passes():
    body = "Your team re-keys orders by hand most mornings. Worth a quick look."
    assert scan_for_ai_tells(body) == []


def test_opener_is_flagged():
    body = "I hope this email finds you well. I had a question for you."
    hits = scan_for_ai_tells(body)
    assert "i hope this email finds you well" in hits


def test_warn_only_word_is_warn_prefixed_not_hard():
    body = "This is a pivotal moment for the team."
    hits = scan_for_ai_tells(body)
    assert "warn: pivotal" in hits
    assert not any(h == "hard: pivotal" for h in hits)


def test_stock_phrase_is_flagged():
    body = "In today's fast-paced world we move quickly."
    hits = scan_for_ai_tells(body)
    assert "in today's fast-paced" in hits


def test_jargon_hedging_filler_are_labelled():
    body = "Perhaps we should utilize this. Basically, it works."
    hits = scan_for_ai_tells(body)
    assert any(h == "jargon: 'utilize'" for h in hits)
    assert any(h == "hedging: 'perhaps'" for h in hits)
    assert any(h == "filler: 'basically'" for h in hits)


def test_extra_banned_words_is_additive_only():
    body = "This widget is the best widget."
    # widget is not a built-in tell
    assert scan_for_ai_tells(body) == []
    hits = scan_for_ai_tells(body, extra_banned_words=frozenset({"widget"}))
    assert "hard: widget" in hits


def test_extra_banned_words_cannot_disable_builtin():
    body = "We delve into this."
    # supplying an unrelated extra must not stop the built-in from firing
    hits = scan_for_ai_tells(body, extra_banned_words=frozenset({"widget"}))
    assert "hard: delve" in hits


def test_too_many_commas_is_flagged_as_long_sentence():
    body = "This sentence, with three, distinct commas, runs on too long."
    hits = scan_for_ai_tells(body)
    assert any(h.startswith("long sentence:") for h in hits)


def test_subject_is_scanned_too():
    hits = scan_for_ai_tells(body="", subject="A robust solution")
    assert "hard: robust" in hits


# ── Rhythm (>20-word sentences) ─────────────────────────────────

def test_long_sentence_flagged_by_rhythm():
    body = (
        "This is one very long sentence that keeps going and going well past "
        "the twenty word ceiling that the rhythm scanner enforces here today."
    )
    hits = scan_for_rhythm(body)
    assert any("max 20" in h for h in hits)


def test_five_sentence_paragraph_flagged():
    body = "One. Two here. Three now. Four then. Five last."
    hits = scan_for_rhythm(body)
    assert any("5+ rejected" in h for h in hits)


def test_clean_rhythm_passes():
    # Two sentences averaging 8-14 words each, max 20, max 2 commas: clean.
    body = (
        "Your team re-keys roughly two hundred orders by hand each week. "
        "That quiet tax on their time adds up faster than anyone expects."
    )
    assert scan_for_rhythm(body) == []


# ── Specificity ─────────────────────────────────────────────────

def test_specificity_below_minimum_flagged():
    sections = {"overview": "We do many things for many people."}
    hits = scan_for_specificity(sections, section_minimums={"overview": 5})
    assert any("overview" in h and "required" in h for h in hits)


def test_specificity_met_passes():
    sections = {
        "overview": (
            'They run 45,000 sq ft and 10 presses. Acme Corp and Beta Industries '
            'are clients. Founder Jane Doe started it. Revenue is $1.02M.'
        )
    }
    hits = scan_for_specificity(sections, section_minimums={"overview": 5})
    assert hits == []


def test_empty_section_flagged():
    hits = scan_for_specificity({"overview": ""}, section_minimums={"overview": 3})
    assert any("is empty" in h for h in hits)


# ── Genuineness + peer voice ────────────────────────────────────

def test_generic_first_sentence_fails_genuineness():
    sentences = ["Operational efficiency is a chronic challenge for most teams today."]
    hits = scan_for_genuineness(sentences)
    assert len(hits) == 1
    assert "could paste to any reader" in hits[0]


def test_specific_first_sentence_passes_genuineness():
    sentences = ["Acme Corp runs five ERP platforms under one roof."]
    assert scan_for_genuineness(sentences) == []


def test_peer_voice_requires_shorthand():
    sentences = ["A plain sentence with no jargon at all."]
    hits = scan_for_peer_voice(sentences, domain_shorthand_terms=["RFQ", "SKU"])
    assert len(hits) == 1


def test_peer_voice_disabled_without_terms():
    sentences = ["A plain sentence with no jargon at all."]
    assert scan_for_peer_voice(sentences, domain_shorthand_terms=[]) == []


# ── Vignette discipline ─────────────────────────────────────────

def test_word_count_below_hard_floor():
    body = "Too short."
    hits = scan_for_vignette_discipline(body)
    assert any("below hard floor 2000" in h for h in hits)


def test_source_name_leak_flagged():
    body = "Acme Corporation appears here. " + ("filler word " * 600)
    hits = scan_for_vignette_discipline(body, source_names=["Acme Corporation"])
    assert any("anonymization violation" in h for h in hits)


def test_product_position_gate():
    # product appears early (char 0), well before the 75% shift threshold
    body = "ProductX is mentioned at the very start. " + ("word " * 600)
    hits = scan_for_vignette_discipline(body, product_names=["ProductX"])
    assert any("before shift threshold" in h for h in hits)


# ── Quality gates ───────────────────────────────────────────────

def test_quality_freshness_repeat_phrase_flagged():
    body = "the cost of doing this by hand is high every single week"
    prev = ["honestly the cost of doing this by hand is high indeed"]
    hits = scan_for_quality_gates(body, last_n_outputs=prev)
    assert any(h.startswith("freshness:") for h in hits)


def test_quality_heading_jump_flagged():
    body = "# Title\n\nsome text\n\n### Skipped a level\n\nmore text"
    hits = scan_for_quality_gates(body)
    assert any("heading jump from H1 to H3" in h for h in hits)


def test_quality_clean_passes():
    assert scan_for_quality_gates("# Title\n\nplain body text here") == []
