"""Unit tests for ProseValidator + format_correction_prompt.

Stdlib only — runs on Python 3.9.
"""

from ai_prose_guardrails import ProseValidator, ValidationResult, format_correction_prompt


# ── Invented statistics ─────────────────────────────────────────

def test_invented_statistic_flagged():
    v = ProseValidator(curated_metrics=[])
    result = v.validate(body="We saw a 47% increase last quarter.", subject="")
    assert not result.is_valid
    assert any("47" in e for e in result.errors)


def test_curated_statistic_passes():
    v = ProseValidator(curated_metrics=[{"benchmark": "47% faster", "label": "speed"}])
    result = v.validate(body="We saw a 47% increase last quarter.", subject="")
    assert result.is_valid, result.errors


def test_per_call_curated_metrics_override():
    v = ProseValidator()
    result = v.validate(
        body="A 60% gain.",
        subject="",
        curated_metrics=[{"benchmark": "60% gain"}],
    )
    assert result.is_valid, result.errors


def test_small_numbers_under_5_are_ignored():
    # The verbatim guard skips numbers <= 5 to avoid false positives.
    v = ProseValidator(curated_metrics=[])
    result = v.validate(body="There are 3 steps in the process.", subject="")
    assert result.is_valid, result.errors


def test_dollar_amount_not_in_metrics_flagged():
    v = ProseValidator(curated_metrics=[])
    result = v.validate(body="It saves $40,000 per year.", subject="")
    assert not result.is_valid


def test_react_claim_numbers_count_as_valid():
    v = ProseValidator(react_claims=[{"surface": "cuts time by 90 minutes"}])
    result = v.validate(body="It cuts time by 90 minutes.", subject="")
    assert result.is_valid, result.errors


# ── Synonym violations ──────────────────────────────────────────

def test_synonym_violation_flagged():
    v = ProseValidator(synonyms={"online store": "Storefront"})
    result = v.validate(body="Use our online store to browse.", subject="")
    assert not result.is_valid
    assert any("online store" in e and "Storefront" in e for e in result.errors)


def test_synonym_ok_when_canonical_also_present():
    v = ProseValidator(synonyms={"online store": "Storefront"})
    result = v.validate(
        body="Our Storefront, sometimes called the online store, is ready.",
        subject="",
    )
    assert result.is_valid, result.errors


# ── Hallucinated capabilities (warnings) ────────────────────────

def test_hallucinated_capability_warns():
    v = ProseValidator(allowed_features=["sends email reminders"])
    result = v.validate(
        body="The system automatically predicts churn for every account.",
        subject="",
    )
    # warnings do not block, but should surface
    assert result.is_valid
    assert any("hallucinated capability" in w.lower() for w in result.warnings)


def test_known_capability_does_not_warn():
    v = ProseValidator(allowed_features=["sends email reminders to customers"])
    result = v.validate(
        body="The product sends email reminders to customers each week.",
        subject="",
    )
    assert not any("hallucinated capability" in w.lower() for w in result.warnings)


# ── AI-tell integration through the validator ──────────────────

def test_validator_surfaces_ai_tell_tiers():
    v = ProseValidator()
    result = v.validate(body="We delve into a pivotal moment.", subject="")
    assert any("delve" in h for h in result.ai_tell_hard_block_hits)
    assert any("pivotal" in h for h in result.ai_tell_warn_only_hits)


def test_extra_banned_words_threaded_through_validator():
    v = ProseValidator(extra_banned_words=frozenset({"widget"}))
    result = v.validate(body="The widget is here.", subject="")
    assert any("widget" in h for h in result.ai_tell_hard_block_hits)


# ── Narrative validation ────────────────────────────────────────

def test_validate_narrative_adds_rhythm_errors():
    v = ProseValidator()
    long_body = (
        "This single sentence runs on far beyond the twenty word ceiling that "
        "the rhythm scanner enforces and so should produce a blocking error here."
    )
    result = v.validate_narrative(body=long_body, title="t")
    assert not result.is_valid
    assert result.rhythm_hits


# ── Correction prompt ───────────────────────────────────────────

def test_format_correction_prompt_includes_errors():
    prompt = format_correction_prompt("ORIGINAL", ["bad stat 47%", "synonym x"])
    assert "ORIGINAL" in prompt
    assert "bad stat 47%" in prompt
    assert "CORRECTIONS REQUIRED" in prompt


# ── Result shape ────────────────────────────────────────────────

def test_validation_result_default_fields():
    r = ValidationResult(is_valid=True)
    assert r.warnings == []
    assert r.errors == []
    assert r.ai_tell_hard_block_hits == []
