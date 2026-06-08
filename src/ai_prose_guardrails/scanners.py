"""Deterministic prose-quality scanners.

These functions inspect prose text for the signatures of machine-generated or
low-quality writing and return a sorted list of human-readable violation
strings (empty list means clean). The word frozensets and regexes *are* the
product: they encode a curated, opinionated set of AI-tell words, stock
phrases, throat-clearing openers, hedging, filler, corporate jargon, and
structural-rhythm heuristics.

Everything here is pure standard library and side-effect free. The optional
operator-supplied ``extra_banned_words`` (an additive-only set merged into the
built-in hard-block list) is the only configuration seam — it can ADD banned
words but can never remove a built-in nor disable a scanner.
"""

from __future__ import annotations

import re
from typing import Any, Dict, FrozenSet, List, Optional


# ═══════════════════════════════════════════════════════════════
# AI-Tell Scanner — Two-tier word lists
# ═══════════════════════════════════════════════════════════════
#
# The scanner catches the hardest AI-tell signatures. The hard-block tier is
# blocking (drives a rewrite); the warn-only tier is surfaced as a warning
# because each word can have legitimate analytical use in some contexts.

_AI_TELL_WORDS_HARD_BLOCK = frozenset({
    "delve",
    "leverage",
    "tapestry",
    "nuanced",
    "intricate",
    "elevate",
    "robust",
    "cutting-edge",
    "holistic",
    "synergy",
    "unleash",
    "empower",
    "bespoke",
    "seamless",
})

# Next-generation AI-tell words that have entered the common AI-vocabulary
# watchlist. Each can have legitimate analytical use (e.g. "pivotal" in a
# strategy memo), so they are warn-only rather than hard-block.
_AI_TELL_WORDS_WARN_ONLY = frozenset({
    "meticulously",
    "pivotal",
    "transformative",
    "unprecedented",
    "garner",
    "commendable",
    "multifaceted",
    "dynamic",
    "notable",
    "realm",
    "foster",
    "embark",
    "indelible",
    "glean",
    "captivating",
    "daunting",
    "paramount",
    "ethereal",
    "beacon",
    "intertwine",
    "weave",
    "unparalleled",
    "profound",
    "kickstart",
    "supercharge",
    "augment",
    "propel",
    "amplify",
    "redefining",
    "reshape",
    "revolutionize",
    "harness",
    "navigate",  # as verb without literal motion
})

# Combined view (mostly for legacy callers).
_AI_TELL_WORDS = _AI_TELL_WORDS_HARD_BLOCK | _AI_TELL_WORDS_WARN_ONLY

_AI_TELL_PHRASES = frozenset({
    "navigating the landscape",
    "in today's fast-paced",
    "in the ever-evolving",
    "at the intersection of",
    "it is important to note",
    "it's important to note",
    "it is worth noting",
    "it's worth noting",
    "a testament to",
    "speaks volumes",
    "at the heart of",
    "in the realm of",
    "game-changer",
    "paradigm shift",
    "dive deep",
    "deep dive",
    "in conclusion",
    "to summarize",
    "as we navigate",
    "in this fast-paced world",
    "unlocking the potential",
    "the key takeaway",
    # Watchlist sentence-starters often misused by language models
    "furthermore,",
    "moreover,",
})

_AI_TELL_OPENERS = frozenset({
    # Throat-clearing patterns
    "i hope this email finds you well",
    "i hope you're doing well",
    "i came across your website",
    "i wanted to reach out",
    "i'm reaching out because",
    # Meta-preamble patterns
    "from what i can tell",
    "based on what i've seen",
    "based on what i have seen",
    "i was wondering",
    "i wanted to confirm",
    "something i've been curious about",
    "something i have been curious about",
    "i noticed that",
    "just reaching out",
    "hope all is well",
    "hope you're doing well",
})

# Regressive / self-deprecating phrasings that undermine confidence.
_REGRESSIVE_PHRASES = frozenset({
    "i might be wrong",
    "i may be wrong",
    "i could be wrong",
    "i could be off base",
    "off base here",
    "forgive me if",
    "sorry to bother",
    "sorry if this",
    "barking up the wrong tree",
    "apologies in advance",
    "i apologize if",
    "please excuse me",
})

# Corporate / formal jargon with plain-English substitutes.
_CORPORATE_JARGON = frozenset({
    "regarding",
    "utilize",
    "utilizing",
    "utilization",
    "ascertain",
    "endeavor",
    "facilitate",
    "facilitates",
    "facilitating",
    "commence",
    "commencing",
    "numerous",
    "aforementioned",
    "subsequently",
    "demonstrate",
    "procure",
    "procuring",
    "optimal",
    "substantial",
    "methodology",
    "implementation",
    "prior to",
    "in order to",
    "at this point in time",
    "with regard to",
    "a number of",
})

# Hedging words that weaken every claim they modify.
_HEDGING_PHRASES = frozenset({
    "perhaps",
    "possibly",
    "somewhat",
    "relatively",
    "it seems that",
    "it appears that",
    "potentially",
})

# Filler phrases that add zero content.
_FILLER_PHRASES = frozenset({
    "in fact",
    "actually",
    "basically",
    "essentially",
    "at the end of the day",
    "needless to say",
    "that said",
    "when it comes to",
    "at the heart of",
    "it is worth mentioning",
    "as you know",
})


def _scan_long_sentences(body: str, max_commas: int = 2) -> List[str]:
    """Return sentences that have more than ``max_commas`` commas."""
    if not body:
        return []
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", body.strip())
    hits: List[str] = []
    for s in sentences:
        comma_count = s.count(",")
        if comma_count > max_commas:
            preview = s[:120] + ("..." if len(s) > 120 else "")
            hits.append(f"{comma_count} commas: \"{preview}\"")
    return hits


def scan_for_ai_tells(
    body: str,
    subject: str = "",
    *,
    extra_banned_words: Optional[FrozenSet[str]] = None,
) -> List[str]:
    """Scan body + subject for AI-tell words, phrases, and opener patterns.

    Returns hits with a ``hard:`` / ``warn:`` prefix on AI-tell words to
    indicate severity tier: ``_AI_TELL_WORDS_HARD_BLOCK`` hits prefix with
    ``hard:``; ``_AI_TELL_WORDS_WARN_ONLY`` hits prefix with ``warn:``. Other
    categories (phrases, openers, regressive, jargon, hedging, filler, long
    sentences) carry their own labels.

    ``extra_banned_words`` is an ADDITIVE-ONLY seam: any words it supplies are
    merged into the built-in hard-block frozenset (``builtin | extras``).
    Config can ADD banned words; it can NEVER remove a built-in nor disable the
    scanner. Absent/empty config => the built-in frozenset alone => byte-for-byte
    behavior.

    Returns:
        Sorted list of matched tokens. Empty list means clean.
    """
    if not body and not subject:
        return []

    combined = f"{subject or ''}\n{body or ''}".lower()
    hits: set = set()

    extras = frozenset(extra_banned_words or frozenset())
    hard_block_words = _AI_TELL_WORDS_HARD_BLOCK | extras

    for word in hard_block_words:
        if re.search(r"\b" + re.escape(word) + r"\b", combined):
            hits.add(f"hard: {word}")

    for word in _AI_TELL_WORDS_WARN_ONLY:
        if re.search(r"\b" + re.escape(word) + r"\b", combined):
            hits.add(f"warn: {word}")

    for phrase in _AI_TELL_PHRASES:
        if phrase in combined:
            hits.add(phrase)

    for opener in _AI_TELL_OPENERS:
        if opener in combined:
            hits.add(opener)

    for regressive in _REGRESSIVE_PHRASES:
        if regressive in combined:
            hits.add(f"regressive: '{regressive}'")

    for jargon in _CORPORATE_JARGON:
        if " " in jargon:
            if jargon in combined:
                hits.add(f"jargon: '{jargon}'")
        else:
            if re.search(r"\b" + re.escape(jargon) + r"\b", combined):
                hits.add(f"jargon: '{jargon}'")

    for hedge in _HEDGING_PHRASES:
        if " " in hedge:
            if hedge in combined:
                hits.add(f"hedging: '{hedge}'")
        else:
            if re.search(r"\b" + re.escape(hedge) + r"\b", combined):
                hits.add(f"hedging: '{hedge}'")

    for filler in _FILLER_PHRASES:
        if " " in filler:
            if filler in combined:
                hits.add(f"filler: '{filler}'")
        else:
            if re.search(r"\b" + re.escape(filler) + r"\b", combined):
                hits.add(f"filler: '{filler}'")

    for long_hit in _scan_long_sentences(body or ""):
        hits.add(f"long sentence: {long_hit}")

    return sorted(hits)


# ═══════════════════════════════════════════════════════════════
# Narrative discipline scanners
# ═══════════════════════════════════════════════════════════════


def scan_for_vignette_discipline(
    body: str,
    source_names: Optional[List[str]] = None,
    product_names: Optional[List[str]] = None,
    word_count_band: tuple = (2500, 3500),
) -> List[str]:
    """Scan a narrative body for vignette discipline violations.

    Heuristic checks:
      1. At least 3 vignette-shaped sections (heuristic: paragraph-leading
         ``[Capitalized First Name][ ,]? [verb]``).
      2. No source names appear verbatim in the body (anonymization gate).
      3. Named products appear only in the last 25% of word-count.
      4. Word count is within the configured band (warn) or hard fail outside
         2000..4000.

    Args:
        body: full prose text of the narrative.
        source_names: list of source name strings to detect verbatim leakage
            (anonymization gate).
        product_names: list of product/brand-name strings to enforce
            product-position (named-product-only-in-resolution-section).
        word_count_band: (min, max) target band; counts outside trigger warn.

    Returns:
        Sorted list of violation strings. Empty list means clean.
    """
    hits: List[str] = []
    if not body:
        return hits

    # Word-count band check
    words = body.split()
    wc = len(words)
    band_min, band_max = word_count_band
    if wc < 2000:
        hits.append(f"vignette: word_count {wc} below hard floor 2000")
    elif wc > 4000:
        hits.append(f"vignette: word_count {wc} above hard ceiling 4000")
    elif wc < band_min:
        hits.append(f"vignette: word_count {wc} below target band {band_min}")
    elif wc > band_max:
        hits.append(f"vignette: word_count {wc} above target band {band_max}")

    # Vignette-shape detector. Heuristic: paragraph starts with a capitalized
    # name (1-2 words) followed by an action verb (present OR past tense). The
    # comma after the verb is optional; some vignettes open without it.
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    vignette_shape = re.compile(
        r"^([A-Z][a-z]+)(?:\s+[A-Z][a-z]+)?\s+"
        r"(?:is|was|sits|sat|stands|stood|walks|walked|opens|opened|"
        r"pulls|pulled|types|typed|looks|looked|checks|checked|"
        r"writes|wrote|reads|read|pauses|paused|checks|enters|entered|"
        r"calls|called|emails|emailed|drafts|drafted|reviews|reviewed|"
        r"sends|sent|approves|approved|asks|asked|opens|opened|hovers)"
        r"(?:\s|,|\.|;)"
    )
    vignette_count = sum(1 for p in paragraphs if vignette_shape.match(p))
    if vignette_count < 3:
        hits.append(
            f"vignette: only {vignette_count} vignette-shaped sections detected; "
            f"minimum 3 required"
        )

    # Anonymization gate
    if source_names:
        body_lower = body.lower()
        for name in source_names:
            if not name:
                continue
            if name.lower() in body_lower:
                hits.append(
                    f"vignette: source name '{name}' appears verbatim — "
                    f"anonymization violation"
                )

    # Product-position gate
    if product_names:
        body_lower = body.lower()
        shift_threshold = int(len(body_lower) * 0.75)
        for product in product_names:
            if not product:
                continue
            product_lower = product.lower()
            idx = body_lower.find(product_lower)
            if idx == -1:
                continue
            if idx < shift_threshold:
                hits.append(
                    f"vignette: product name '{product}' appears at char {idx} "
                    f"(before shift threshold {shift_threshold}); product names "
                    f"must appear only in the last 25% of the document"
                )

    return sorted(set(hits))


def scan_for_specificity(
    body_sections: Dict[str, str],
    section_minimums: Optional[Dict[str, int]] = None,
) -> List[str]:
    """Scan per-section content for minimum specific-detail counts.

    Args:
        body_sections: dict mapping section_name -> section_text.
        section_minimums: dict mapping section_name -> minimum specific-detail
            count. Defaults to a generic set of section minimums.

    A "specific detail" is detected by:
      - any number followed by a unit ($1.02M, 45,000 sq ft, 65 employees)
      - any proper-noun phrase that looks like a name or product
      - any quoted phrase

    Returns:
        List of "specificity: section X has Y specifics; Z required" strings.
    """
    if section_minimums is None:
        section_minimums = {
            "overview": 5,
            "openers": 6,
            "questions": 5,
            "motivations": 3,
        }

    hits: List[str] = []
    specific_pattern = re.compile(
        r'(?:\$\d[\d,]*(?:\.\d+)?(?:[KkMmBb]| million| thousand)?)'  # money
        r'|(?:\d[\d,]*(?:\.\d+)?\s+(?:sq ft|square feet|employees|members|presses|offices|locations|years))'  # units
        r'|(?:\b[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){1,3}\b)'  # proper-noun phrases
        r'|(?:"[^"]{4,}")'  # quoted phrases
    )

    for section_name, text in body_sections.items():
        minimum = section_minimums.get(section_name)
        if minimum is None:
            continue
        if not text:
            hits.append(
                f"specificity: section '{section_name}' is empty; "
                f"{minimum} specifics required"
            )
            continue
        count = len(set(m.group(0) for m in specific_pattern.finditer(text)))
        if count < minimum:
            hits.append(
                f"specificity: section '{section_name}' has {count} specifics; "
                f"{minimum} required"
            )
    return hits


def scan_for_genuineness(first_sentences: List[str]) -> List[str]:
    """Scan a list of first-sentence candidates for genuineness failures.

    Heuristic: a first sentence fails if it contains ZERO proper-noun phrases,
    ZERO numbers/units, and ZERO domain-shorthand candidates (heuristic:
    all-caps acronyms). These indicate a template that could be retargeted to
    any reader.

    Args:
        first_sentences: list of candidate first sentences (one per section
            that requires a genuine first sentence).

    Returns:
        List of genuineness failure strings.
    """
    hits: List[str] = []
    proper_noun = re.compile(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b")
    number_unit = re.compile(r"\$?\d[\d,]*(?:\.\d+)?(?:%|\s*(?:[KkMmBb]|million|hours|days|employees|customers|orders))")
    acronym = re.compile(r"\b[A-Z]{2,5}\b")

    for i, sentence in enumerate(first_sentences):
        if not sentence:
            continue
        has_proper = bool(proper_noun.search(sentence))
        has_number = bool(number_unit.search(sentence))
        has_acronym = bool(acronym.search(sentence))
        if not (has_proper or has_number or has_acronym):
            preview = sentence[:80] + ("..." if len(sentence) > 80 else "")
            hits.append(
                f"genuineness: first sentence #{i + 1} '{preview}' has no proper noun, "
                f"no number/unit, no acronym — could paste to any reader"
            )
    return hits


def scan_for_peer_voice(
    first_sentences: List[str],
    domain_shorthand_terms: Optional[List[str]] = None,
) -> List[str]:
    """Scan first sentences for peer-voice (domain-shorthand) presence.

    A sentence passes if it contains at least one domain-shorthand term from
    ``domain_shorthand_terms`` (a caller-supplied glossary of acronyms /
    field-natural jargon).

    Args:
        first_sentences: list of candidate first sentences.
        domain_shorthand_terms: list of recognized domain shorthand. Empty list
            disables the check.

    Returns:
        List of peer-voice failure strings.
    """
    hits: List[str] = []
    if not domain_shorthand_terms:
        return hits
    shorthand_lower = [t.lower() for t in domain_shorthand_terms if t]
    for i, sentence in enumerate(first_sentences):
        if not sentence:
            continue
        sentence_lower = sentence.lower()
        has_shorthand = any(t in sentence_lower for t in shorthand_lower)
        if not has_shorthand:
            preview = sentence[:80] + ("..." if len(sentence) > 80 else "")
            hits.append(
                f"peer: first sentence #{i + 1} '{preview}' contains no domain "
                f"shorthand — does it sound like a peer wrote it?"
            )
    return hits


def scan_for_rhythm(body: str) -> List[str]:
    """Scan body for sentence/paragraph rhythm violations.

    Checks:
      - Each paragraph: 2 to 4 sentences (1 allowed if punchline; 5+ rejected).
      - Each sentence: max 20 words.
      - Each paragraph: average sentence length 8 to 14 words.
      - Each sentence: max 2 commas (also covered by ``_scan_long_sentences``).

    Returns:
        List of rhythm violation strings.
    """
    hits: List[str] = []
    if not body:
        return hits

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    for p_idx, paragraph in enumerate(paragraphs):
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", paragraph) if s.strip()]
        if not sentences:
            continue

        # Sentence count gate
        if len(sentences) >= 5:
            hits.append(
                f"rhythm: paragraph {p_idx + 1} has {len(sentences)} sentences; "
                f"5+ rejected (break it up)"
            )

        # Average sentence length gate
        word_counts = [len(s.split()) for s in sentences]
        if word_counts:
            avg = sum(word_counts) / len(word_counts)
            if avg < 8 and len(sentences) > 1:
                hits.append(
                    f"rhythm: paragraph {p_idx + 1} avg sentence length {avg:.1f} "
                    f"is below 8 words (choppy)"
                )
            elif avg > 14:
                hits.append(
                    f"rhythm: paragraph {p_idx + 1} avg sentence length {avg:.1f} "
                    f"is above 14 words (long)"
                )

        # Max sentence length gate
        for s_idx, sentence in enumerate(sentences):
            wc = len(sentence.split())
            if wc > 20:
                preview = sentence[:80] + ("..." if len(sentence) > 80 else "")
                hits.append(
                    f"rhythm: paragraph {p_idx + 1} sentence {s_idx + 1} has "
                    f"{wc} words (max 20): '{preview}'"
                )

    return hits


def scan_for_quality_gates(
    body: str,
    last_n_outputs: Optional[List[str]] = None,
    allowed_features: Optional[List[str]] = None,
    curated_metrics: Optional[List[Dict[str, Any]]] = None,
) -> List[str]:
    """Run the quality / freshness / structure gate stack.

    Each gate returns its own hits; the union is returned.

    Args:
        body: composed prose to check.
        last_n_outputs: previous N outputs to check phrase-uniqueness against.
        allowed_features: capability whitelist (reserved; capability checking
            is performed by the validator, not this scanner).
        curated_metrics: curated metric pool (reserved; source-traceability is
            performed by the validator, not this scanner).

    Returns:
        List of gate violations.
    """
    hits: List[str] = []
    if not body:
        return hits

    # Freshness: phrase-uniqueness across last N outputs.
    if last_n_outputs:
        body_lower = body.lower()
        for i, prev in enumerate(last_n_outputs):
            if not prev:
                continue
            prev_lower = prev.lower()
            # Slide a 6-word window over body; check verbatim recurrence in prev.
            body_tokens = body_lower.split()
            for offset in range(len(body_tokens) - 5):
                window = " ".join(body_tokens[offset:offset + 6])
                if window in prev_lower:
                    hits.append(
                        f"freshness: 6-word phrase '{window}' appears verbatim in "
                        f"previous output #{i + 1}"
                    )
                    break

    # Structure: heading-level nesting (markdown headers).
    headers = re.findall(r"^(#+)\s", body, re.MULTILINE)
    if headers:
        last_level = 0
        for header_marks in headers:
            level = len(header_marks)
            if last_level > 0 and level - last_level > 1:
                hits.append(
                    f"structure: heading jump from H{last_level} to H{level} "
                    f"violates nesting discipline"
                )
            last_level = level

    # Capability + traceability gates are delegated to the ProseValidator
    # (_check_invented_statistics / _check_hallucinated_capabilities). They are
    # referenced here for completeness but not re-checked.

    return sorted(set(hits))
