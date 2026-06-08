"""Unit tests for NarrativeValidator — the severity-tiered 9-check stack.

Stdlib only — runs on Python 3.9.
"""

from ai_prose_guardrails import (
    NarrativeIssue,
    NarrativeValidationResult,
    NarrativeValidator,
    Severity,
)


def _clean_long_body() -> str:
    """A long body that clears word-count + rhythm + has >=3 vignette shapes.

    Each paragraph is 2-4 sentences averaging 8-14 words (rhythm-clean), there
    are three vignette-shaped openers, the word count lands inside the 2500-3500
    band, and the per-paragraph ``Week {i}`` prefixes keep every 6-word window
    unique (freshness-clean).
    """
    vignettes = [
        "Maya checks the overnight queue before the office lights come on each day. "
        "Three orders bounced back to her desk overnight without warning. "
        "She sighs and reaches for her cold coffee mug.",
        "Jordan opens the weekly margin report on a slow laptop near the window. "
        "The totals never quite match what the floor team reported last week. "
        "He circles two figures and frowns at the gap.",
        "Priya writes a short note to a vendor who has gone quiet again lately. "
        "Her shipment was promised twice and still has not arrived here. "
        "She drums her pen against the worn wooden desk.",
    ]
    fillers = [
        f"Week {i} brought its own small frustrations to the operations team here. "
        f"Someone fixed one process while another quietly drifted out of shape again. "
        f"The crew kept their heads down and pushed the backlog forward steadily."
        for i in range(80)
    ]
    return "\n\n".join(vignettes + fillers)


def test_default_severity_tiers():
    v = NarrativeValidator()
    assert v.severity["vignette_discipline"] == Severity.ERROR
    assert v.severity["specificity"] == Severity.ERROR
    assert v.severity["rhythm"] == Severity.ERROR
    assert v.severity["genuineness"] == Severity.WARNING
    assert v.severity["peer_voice"] == Severity.WARNING
    assert v.severity["quality_gates"] == Severity.WARNING


def test_word_count_failure_is_error_and_blocks():
    v = NarrativeValidator()
    result = v.validate(body="Too short to clear the floor.")
    assert not result.is_valid
    assert any(i.check_name == "vignette_discipline" for i in result.errors)
    assert result.score_per_check["vignette_discipline"].startswith("FAIL")


def test_clean_long_body_passes_blocking_checks():
    v = NarrativeValidator()
    result = v.validate(body=_clean_long_body())
    # vignette + rhythm are PASS; no blocking errors
    assert result.score_per_check["vignette_discipline"] == "PASS"
    assert result.score_per_check["rhythm"] == "PASS"
    assert result.is_valid, [i.message for i in result.errors]


def test_severity_override_downgrades_blocking_check():
    v = NarrativeValidator(severity_overrides={"rhythm": Severity.WARNING})
    long_sentence_body = (
        "This single paragraph sentence runs on far beyond the twenty word "
        "ceiling that the rhythm scanner enforces so it would normally block."
    )
    result = v.validate(body=long_sentence_body)
    # rhythm now a warning, so it should not block on rhythm alone... but the
    # body is short, so vignette word-count still errors. Confirm rhythm is a warning.
    rhythm_issues = [i for i in result.issues if i.check_name == "rhythm"]
    assert rhythm_issues
    assert all(i.severity == Severity.WARNING for i in rhythm_issues)


def test_specificity_section_id_extracted():
    v = NarrativeValidator()
    result = v.validate(
        body=_clean_long_body(),
        body_sections={"overview": "generic with nothing specific"},
        section_minimums={"overview": 5},
    )
    spec_issues = [i for i in result.issues if i.check_name == "specificity"]
    assert spec_issues
    assert spec_issues[0].section_id == "overview"


def test_genuineness_skipped_without_first_sentences():
    v = NarrativeValidator()
    result = v.validate(body=_clean_long_body())
    assert result.score_per_check["genuineness"].startswith("SKIPPED")


def test_peer_voice_runs_with_first_sentences_and_terms():
    v = NarrativeValidator()
    result = v.validate(
        body=_clean_long_body(),
        first_sentences=["A plain sentence with no shorthand."],
        domain_shorthand_terms=["RFQ", "SKU"],
    )
    peer_issues = [i for i in result.issues if i.check_name == "peer_voice"]
    assert peer_issues
    assert all(i.severity == Severity.WARNING for i in peer_issues)


def test_result_partitions_errors_warnings_infos():
    issues = [
        NarrativeIssue("a", Severity.ERROR, "e"),
        NarrativeIssue("b", Severity.WARNING, "w"),
        NarrativeIssue("c", Severity.INFO, "i"),
    ]
    result = NarrativeValidationResult(is_valid=False, issues=issues)
    assert len(result.errors) == 1
    assert len(result.warnings) == 1
    assert len(result.infos) == 1


def test_validator_is_read_only_no_mutation_methods():
    # The class must not expose any auto-act / mutate / dispatch surface.
    for forbidden in ("auto_promote", "mutate", "dispatch"):
        assert not any(
            forbidden in name for name in dir(NarrativeValidator)
        ), f"NarrativeValidator must not expose a '{forbidden}' method"
