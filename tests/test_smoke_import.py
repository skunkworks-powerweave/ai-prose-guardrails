"""Smoke test: the package and every public symbol import cleanly.

This is the cheapest standalone guarantee — it runs even on toolchains that
cannot execute the full suite, and it fails loudly if a refactor breaks the
public surface or its re-exports.
"""


def test_package_imports():
    import ai_prose_guardrails  # noqa: F401

    assert ai_prose_guardrails.__version__


def test_public_symbols_present():
    import ai_prose_guardrails as apg

    for name in (
        "scan_for_ai_tells",
        "scan_for_vignette_discipline",
        "scan_for_specificity",
        "scan_for_genuineness",
        "scan_for_peer_voice",
        "scan_for_rhythm",
        "scan_for_quality_gates",
        "ProseValidator",
        "ValidationResult",
        "format_correction_prompt",
        "NarrativeValidator",
        "NarrativeValidationResult",
        "NarrativeIssue",
        "Severity",
    ):
        assert hasattr(apg, name), f"missing public symbol: {name}"
        assert name in apg.__all__, f"{name} not exported in __all__"


def test_prompts_submodule_imports():
    from ai_prose_guardrails import prompts

    assert prompts.AI_TELL_WORDS_BAN
    assert prompts.HUMAN_WRITING_RHYTHM
