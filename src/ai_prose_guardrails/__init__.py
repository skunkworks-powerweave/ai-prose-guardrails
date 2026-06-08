"""ai-prose-guardrails — deterministic prose-quality scanners + validators.

A dependency-free toolkit that detects the signatures of machine-generated or
low-quality writing (AI-tell vocabulary, stock phrases, throat-clearing
openers, hedging, filler, jargon, poor rhythm, invented statistics, template
first sentences) and enforces narrative discipline with severity-tiered gates.

Public API:

    from ai_prose_guardrails import (
        # Scanners (deterministic, side-effect free)
        scan_for_ai_tells,
        scan_for_vignette_discipline, scan_for_specificity,
        scan_for_genuineness, scan_for_peer_voice,
        scan_for_rhythm, scan_for_quality_gates,
        # Validators
        ProseValidator, ValidationResult, format_correction_prompt,
        NarrativeValidator, NarrativeValidationResult, NarrativeIssue, Severity,
    )

The :mod:`ai_prose_guardrails.prompts` submodule carries reusable prompt blocks
that push the same rules into a model up front. See ``docs/API.md`` for the full
reference and ``examples/minimal`` for a runnable quickstart.
"""
from __future__ import annotations

from .narrative_validator import (
    NarrativeIssue,
    NarrativeValidationResult,
    NarrativeValidator,
    Severity,
)
from .scanners import (
    scan_for_ai_tells,
    scan_for_genuineness,
    scan_for_peer_voice,
    scan_for_quality_gates,
    scan_for_rhythm,
    scan_for_specificity,
    scan_for_vignette_discipline,
)
from .validator import (
    ProseValidator,
    ValidationResult,
    format_correction_prompt,
)

__all__ = [
    # Scanners
    "scan_for_ai_tells",
    "scan_for_vignette_discipline",
    "scan_for_specificity",
    "scan_for_genuineness",
    "scan_for_peer_voice",
    "scan_for_rhythm",
    "scan_for_quality_gates",
    # Prose validator
    "ProseValidator",
    "ValidationResult",
    "format_correction_prompt",
    # Narrative validator
    "NarrativeValidator",
    "NarrativeValidationResult",
    "NarrativeIssue",
    "Severity",
]

__version__ = "1.0.0"
