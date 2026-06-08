"""Reusable prompt blocks that encode the same prose-quality rules as the scanners.

The scanners catch violations *after* generation. These prompt strings push the
same discipline *into* the model so it avoids the violations up front: ban the
AI-tell vocabulary, enforce sentence/paragraph rhythm, demand specificity, and
require a genuine, peer-recognizable voice.

They are plain strings with no placeholders (except :data:`TERMINOLOGY_LOCK`,
which has a single ``{terminology_lock_list}`` field you fill with your own
canonical-term list) and no domain assumptions — drop them into any system
prompt.
"""

from __future__ import annotations


# ═══════════════════════════════════════════════════════════════
# Writing style + AI-tell ban
# ═══════════════════════════════════════════════════════════════

WRITING_STYLE = """\
WRITING STYLE (strictly enforced):
- Write in flowing prose paragraphs. NEVER use bullet points, numbered lists, or dashes to structure the body.
- NEVER use em-dashes or en-dashes. Use commas, periods, or semicolons. Break long thoughts into two sentences.
- Use short, common words. "Use" not "utilize". "Help" not "facilitate". "Start" not "commence". "Show" not "demonstrate". If a one-syllable word works, prefer it.
- Cut adjectives and adverbs. No "truly", "significantly", "seamlessly", "incredibly", "really", "very", "just". If the verb is strong enough, it needs no modifier.
- Iceberg rule: say less, mean more. One concrete detail implies the rest. Don't explain what the reader can infer.
- Active voice always. Name the actor. Name the action. Be specific.
- End after the point is made. No summary paragraph. No restating what you just said."""

AI_TELL_WORDS_BAN = """\
AI-TELL WORDS BAN (strictly enforced — these phrases flag writing as machine-generated):
- Do NOT use: "delve", "leverage", "tapestry", "nuanced", "intricate", "elevate", "robust", "cutting-edge", "holistic", "synergy", "unlock" (as in "unlock value"), "unleash", "empower", "bespoke", "seamless", "game-changer", "paradigm shift", "dive deep", "deep dive".
- Do NOT use these stock AI phrases: "navigating the landscape", "in today's fast-paced", "in the ever-evolving", "at the intersection of", "it is important to note", "it's important to note", "it is worth noting", "it's worth noting", "a testament to", "speaks volumes", "at the heart of", "in the realm of".
- Avoid these watch-listed words unless analytically justified: "meticulously", "pivotal", "transformative", "unprecedented", "garner", "commendable", "multifaceted", "dynamic", "notable", "realm", "foster", "embark", "indelible", "glean", "captivating", "daunting", "paramount", "ethereal", "beacon", "intertwine", "weave" (metaphorical), "unparalleled", "profound", "kickstart", "supercharge", "augment", "propel", "amplify", "redefining", "reshape", "revolutionize", "harness", "navigate" (as verb without literal motion).
- Do NOT open with throat-clearing: "I hope this finds you well", "I hope you're doing well", "I wanted to reach out". Start with the specific thing you noticed or want to ask."""


# ═══════════════════════════════════════════════════════════════
# Rhythm
# ═══════════════════════════════════════════════════════════════

HUMAN_WRITING_RHYTHM = """\
HUMAN-WRITING RHYTHM (strictly enforced):
- Vary sentence length. Mix short punchy sentences (3-7 words) with medium ones (10-18 words). Avoid paragraphs where every sentence is the same length.
- NEVER more than 2 commas in a single sentence. If a sentence would need 3 or more commas, break it into 2 sentences.
- NO paragraph may be a single long sentence. Every paragraph must contain 2 to 4 sentences. A paragraph that is a single 40-word sentence is a red flag — break it up.
- Keep sentences short to medium. Long meandering sentences are the clearest signal a machine wrote the text.
- Be concrete, not abstract. Name specific things a reader would recognize. Skip generic phrases like "operational challenges", "growth opportunities", "strategic initiatives".
- Allow sentence fragments when they land better. "Not always." "Worth asking." Used sparingly, fragments signal a human voice.
- Use contractions naturally: "it's", "you're", "we're", "don't", "can't", "I'm".
- Prefer concrete nouns over abstract nouns. Specificity builds trust; abstraction signals a template."""

SIMPLE_LANGUAGE = """\
SIMPLE LANGUAGE (strictly enforced):
- Every sentence averages 8 to 14 words. MAX 20 words in any single sentence. If a sentence runs longer, break it into two.
- Every paragraph is 2 to 3 sentences. MAX 4 sentences in any paragraph.
- One idea per sentence. When a sentence tries to carry two points, split it.
- Active voice always.
- Prefer concrete nouns. Abstract nouns are templates in disguise."""


# ═══════════════════════════════════════════════════════════════
# Banned vocabularies
# ═══════════════════════════════════════════════════════════════

BANNED_CORPORATE_JARGON = """\
BANNED CORPORATE JARGON (use plain-English substitutes instead):
- "regarding" -> "about"
- "utilize" -> "use"
- "ascertain" -> "find out"
- "endeavor" -> "try"
- "facilitate" -> "help"
- "commence" -> "start"
- "numerous" -> "many"
- "aforementioned" -> "above" or name the thing
- "subsequently" -> "then" or "after"
- "additionally" (especially as a sentence-starter) -> "also"
- "demonstrate" -> "show"
- "procure" -> "buy" or "get"
- "optimal" -> "best"
- "prior to" -> "before"
- "in order to" -> "to"
- "at this point in time" -> "now"
- "with regard to" -> "about"
- "a number of" -> "some" or the actual number
- "substantial" -> "big" or "large"
- "methodology" -> "method" or "approach"
- "implementation" -> "rollout" or "setup\""""

BANNED_HEDGING = """\
BANNED HEDGING WORDS (weaken every claim they touch):
- "perhaps", "possibly", "maybe"
- "somewhat", "relatively", "fairly"
- "it seems that", "it appears that"
- "potentially"
If the point is worth making, make it directly. If it needs hedging, it is not ready to send."""

BANNED_FILLER = """\
BANNED FILLER PHRASES (add nothing, waste words):
- "in fact", "actually", "basically", "essentially"
- "at the end of the day"
- "needless to say"
- "that said"
- "when it comes to"
- "at the heart of"
- "it is worth mentioning"
- "as you know\""""


# ═══════════════════════════════════════════════════════════════
# Quality tests
# ═══════════════════════════════════════════════════════════════

GENUINENESS_TEST = """\
GENUINENESS TEST (strictly enforced on first sentences and the call to action):

A sentence passes the GENUINENESS TEST if it CANNOT be copy-pasted to another reader and still
make sense.

A first sentence FAILS the test when it could literally be retargeted to anyone in the audience.
Examples of failing first sentences:
- "Operational efficiency is a chronic challenge for most teams today." — could go to anyone
- "In today's competitive landscape, organizations face mounting pressure." — could go to anyone
- "Companies of all sizes struggle with accuracy." — could go to anyone

A first sentence PASSES the test when:
- It names a specific artifact (a tool, a certification, a named entity) that requires research
- It cites a specific factual claim that requires research about the subject
- It opens with a question that names something only this subject has or does

If the sentence FAILS: rewrite with at least one specific that only research can produce."""

PEER_TEST = """\
PEER TEST (strictly enforced on first sentences):

A sentence passes the PEER TEST if a peer who works in the reader's world would recognize
it as natural — something a colleague would say, not a consultant pitch or template.

Indicators of passing:
- Uses field-specific shorthand the reader would recognize
- References a context (tools, processes, scale) that requires domain knowledge
- Phrased the way someone INSIDE the field would phrase it, not someone OUTSIDE looking in

Indicators of failing:
- Reads like a strategy-deck opening
- Reads like a marketing landing-page hero
- Uses generic prose ("solutions", "value", "leverage")"""

SPECIFICITY_TEST = """\
SPECIFICITY TEST (strictly enforced per section — minimum specific-detail counts):

EVERY section must clear its minimum-specific-detail floor. If a section fails the minimum: STOP.
Go back to research. Do NOT pad with generic content.

A "specific detail" is a verifiable, sourced concrete claim — e.g., "45,000 sq ft", "10 presses",
a named founder, named clients, "$1.02M revenue", "650+ offices", a named certification.

FAILURE MODE: any section below minimum triggers a specificity failure. The validator returns
the list of failing sections so the writer can target rewrites."""

RHYTHM_REQUIREMENTS = """\
RHYTHM REQUIREMENTS (strictly enforced on every prose paragraph):

PARAGRAPH STRUCTURE:
- Every paragraph contains 2 to 4 sentences. A paragraph with 1 sentence is allowed only when it
  is a deliberate punch-line; a paragraph with 5+ sentences is rejected — break it.

SENTENCE LENGTH:
- Average sentence length per paragraph: 8 to 14 words.
- Maximum sentence length: 20 words. Sentences over 20 words are split.
- A paragraph whose every sentence is the same length is rejected — vary.

COMMA DISCIPLINE:
- Maximum 2 commas per sentence. A sentence with 3+ commas is split.

WORD PREFERENCES:
- Prefer one-syllable verbs: "use" over "utilize", "help" over "facilitate", "start" over "commence".
- Active voice always.
- Cut adverbs that don't change meaning."""

QUALITY_GATES = """\
QUALITY GATES (structure / freshness / capability / traceability — strictly enforced):

STRUCTURE (structural lint):
- Heading levels nest cleanly (no H1 -> H3 jumps).
- Paragraph counts consistent with the format requirements.
- Lists use parallel construction; no mixed-form bullets.

FRESHNESS (phrase-uniqueness check):
- No phrase of 6+ words has appeared verbatim in the last 10 outputs from this writer.
- No opener shape (the first-3-word pattern) has been used in the last 5 outputs.
- Metaphors are not recycled across outputs in the same series.

CAPABILITY (feature-whitelist enforcement):
- Every claim about behavior references a capability in the ALLOWED FEATURES list.
- No invented capabilities, no "the system supports X" without X being in the list.

TRACEABILITY (source check):
- Every numeric claim traces to a curated metric or supporting claim.
- Every verbatim quote attributes its source (even if anonymized)."""


# ═══════════════════════════════════════════════════════════════
# Fill-in blocks
# ═══════════════════════════════════════════════════════════════

TERMINOLOGY_LOCK = """\
TERMINOLOGY LOCK (strictly enforced):
The following terms are canonical and must be used exactly as defined. Do NOT substitute synonyms,
paraphrase, or use interchangeable wording:
{terminology_lock_list}
When using any of these terms, use the exact form shown. Substituting synonyms is rejected."""

FEATURES_REFERENCE_TEMPLATE = """\
ALLOWED FEATURES (reference ONLY features from this list — do not invent others):
{features_list}"""


def build_terminology_lock(terminology_terms) -> str:
    """Render a TERMINOLOGY LOCK block from an iterable of canonical terms.

    Returns the empty string when no terms are supplied, so callers can append
    the result unconditionally.
    """
    terms = [str(t) for t in (terminology_terms or []) if t]
    if not terms:
        return ""
    term_list = "\n".join(f'   - "{t}"' for t in terms)
    return TERMINOLOGY_LOCK.format(terminology_lock_list=term_list)


def build_features_block(features) -> str:
    """Render an ALLOWED FEATURES block from an iterable of feature strings.

    De-duplicates while preserving order and caps at 30 entries. Returns a
    safe placeholder when no features are supplied.
    """
    seen = set()
    unique_features = []
    for f in (features or []):
        if f and f not in seen:
            seen.add(f)
            unique_features.append(f)
    if not unique_features:
        return "(no features reference available — do not claim specific capabilities)"
    features_list = "\n".join(f"  - {f}" for f in unique_features[:30])
    return FEATURES_REFERENCE_TEMPLATE.format(features_list=features_list)
