"""NarrativeValidator — an enforcing, severity-tiered check stack for long prose.

Operator-facing validator that runs the full narrative-quality gate stack
against a draft (a long-form story, report, or article):

  1. Vignette shape detector (>= 3 vignette-shaped sections)
  2. Anonymization checker (no source-name verbatim leak)
  3. Product-position checker (named products only in last 25% of word-count)
  4. Word-count band (2500 <= words <= 3500 target; warn 2000-2500 / 3500-4000)
  5. Rhythm (avg 8-14 words/sentence; max 20; max 2 commas/sentence)
  6. Specificity per section (per-type minimums)
  7. Genuineness on first sentences (template detection)
  8. Peer voice (domain-shorthand presence)
  9. Quality gates (structure / freshness / capability / traceability)

Each check has a severity tier:

  - error   — gate blocks the artifact
  - warning — surfaced to the operator; does not block
  - info    — recorded but does not block

NarrativeValidator does NOT compose, dispatch, or mutate; it only inspects.
It is read-only by construction: it has no ``auto_promote_*``, ``mutate_*``,
or ``dispatch_*`` methods.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .scanners import (
    scan_for_genuineness,
    scan_for_peer_voice,
    scan_for_quality_gates,
    scan_for_rhythm,
    scan_for_specificity,
    scan_for_vignette_discipline,
)


# ═══════════════════════════════════════════════════════════════
# Severity tiers
# ═══════════════════════════════════════════════════════════════


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


# ═══════════════════════════════════════════════════════════════
# Validation result
# ═══════════════════════════════════════════════════════════════


@dataclass
class NarrativeIssue:
    """Single check issue with severity + check_name + message."""
    check_name: str
    severity: Severity
    message: str
    section_id: Optional[str] = None


@dataclass
class NarrativeValidationResult:
    """Result of running the full 9-check stack on a draft narrative."""
    is_valid: bool
    issues: List[NarrativeIssue] = field(default_factory=list)
    score_per_check: Dict[str, str] = field(default_factory=dict)

    @property
    def errors(self) -> List[NarrativeIssue]:
        return [i for i in self.issues if i.severity == Severity.ERROR]

    @property
    def warnings(self) -> List[NarrativeIssue]:
        return [i for i in self.issues if i.severity == Severity.WARNING]

    @property
    def infos(self) -> List[NarrativeIssue]:
        return [i for i in self.issues if i.severity == Severity.INFO]


# ═══════════════════════════════════════════════════════════════
# NarrativeValidator
# ═══════════════════════════════════════════════════════════════


class NarrativeValidator:
    """Enforcing, severity-tiered validator for long-form narrative discipline."""

    # Default severity-per-check tier (operators can override per-check).
    DEFAULT_SEVERITY = {
        "vignette_discipline": Severity.ERROR,
        "specificity": Severity.ERROR,
        "rhythm": Severity.ERROR,
        "genuineness": Severity.WARNING,
        "peer_voice": Severity.WARNING,
        "quality_gates": Severity.WARNING,
    }

    def __init__(
        self,
        *,
        severity_overrides: Optional[Dict[str, Severity]] = None,
        word_count_band: tuple = (2500, 3500),
    ):
        self.severity = dict(self.DEFAULT_SEVERITY)
        if severity_overrides:
            self.severity.update(severity_overrides)
        self.word_count_band = word_count_band

    def validate(
        self,
        *,
        body: str,
        body_sections: Optional[Dict[str, str]] = None,
        first_sentences: Optional[List[str]] = None,
        source_names: Optional[List[str]] = None,
        product_names: Optional[List[str]] = None,
        domain_shorthand_terms: Optional[List[str]] = None,
        section_minimums: Optional[Dict[str, int]] = None,
        last_n_outputs: Optional[List[str]] = None,
        allowed_features: Optional[List[str]] = None,
        curated_metrics: Optional[List[Dict[str, Any]]] = None,
    ) -> NarrativeValidationResult:
        """Run the full 9-check stack on a narrative draft.

        Args:
            body: full prose of the draft
            body_sections: per-section text dict for the specificity check
            first_sentences: first sentence of each section for genuineness +
                peer-voice checks
            source_names: anonymization-gate inputs
            product_names: product-position-gate inputs
            domain_shorthand_terms: peer-voice-check inputs
            section_minimums: override per-section specificity minimums
            last_n_outputs: prior outputs for the quality freshness gate
            allowed_features: feature whitelist for the quality capability gate
            curated_metrics: metric pool for the quality traceability gate

        Returns:
            NarrativeValidationResult with is_valid (no errors) + per-check
            issues + per-check ratings.
        """
        issues: List[NarrativeIssue] = []
        scores: Dict[str, str] = {}

        # 1. Vignette discipline (anonymization + word-count + vignette-shape)
        vignette_hits = scan_for_vignette_discipline(
            body=body,
            source_names=source_names,
            product_names=product_names,
            word_count_band=self.word_count_band,
        )
        if vignette_hits:
            for hit in vignette_hits:
                issues.append(NarrativeIssue(
                    check_name="vignette_discipline",
                    severity=self.severity["vignette_discipline"],
                    message=hit,
                ))
            scores["vignette_discipline"] = f"FAIL ({len(vignette_hits)} hits)"
        else:
            scores["vignette_discipline"] = "PASS"

        # 2. Specificity
        specificity_hits = scan_for_specificity(
            body_sections=body_sections or {},
            section_minimums=section_minimums,
        )
        if specificity_hits:
            for hit in specificity_hits:
                # Extract section id if present (format "specificity: section 'X' has Y specifics...")
                section_id = None
                if "'" in hit:
                    try:
                        section_id = hit.split("'")[1]
                    except IndexError:
                        pass
                issues.append(NarrativeIssue(
                    check_name="specificity",
                    severity=self.severity["specificity"],
                    message=hit,
                    section_id=section_id,
                ))
            scores["specificity"] = f"FAIL ({len(specificity_hits)} sections below minimum)"
        else:
            scores["specificity"] = "PASS"

        # 3. Rhythm
        rhythm_hits = scan_for_rhythm(body=body)
        if rhythm_hits:
            for hit in rhythm_hits:
                issues.append(NarrativeIssue(
                    check_name="rhythm",
                    severity=self.severity["rhythm"],
                    message=hit,
                ))
            scores["rhythm"] = f"FAIL ({len(rhythm_hits)} hits)"
        else:
            scores["rhythm"] = "PASS"

        # 4. Genuineness
        if first_sentences:
            genuineness_hits = scan_for_genuineness(first_sentences)
            if genuineness_hits:
                for hit in genuineness_hits:
                    issues.append(NarrativeIssue(
                        check_name="genuineness",
                        severity=self.severity["genuineness"],
                        message=hit,
                    ))
                scores["genuineness"] = f"FAIL ({len(genuineness_hits)} hits)"
            else:
                scores["genuineness"] = "PASS"
        else:
            scores["genuineness"] = "SKIPPED (no first_sentences)"

        # 5. Peer voice
        if first_sentences and domain_shorthand_terms:
            peer_hits = scan_for_peer_voice(
                first_sentences=first_sentences,
                domain_shorthand_terms=domain_shorthand_terms,
            )
            if peer_hits:
                for hit in peer_hits:
                    issues.append(NarrativeIssue(
                        check_name="peer_voice",
                        severity=self.severity["peer_voice"],
                        message=hit,
                    ))
                scores["peer_voice"] = f"FAIL ({len(peer_hits)} hits)"
            else:
                scores["peer_voice"] = "PASS"
        else:
            scores["peer_voice"] = "SKIPPED (no first_sentences or shorthand)"

        # 6. Quality gates
        quality_hits = scan_for_quality_gates(
            body=body,
            last_n_outputs=last_n_outputs,
            allowed_features=allowed_features,
            curated_metrics=curated_metrics,
        )
        if quality_hits:
            for hit in quality_hits:
                issues.append(NarrativeIssue(
                    check_name="quality_gates",
                    severity=self.severity["quality_gates"],
                    message=hit,
                ))
            scores["quality_gates"] = f"FAIL ({len(quality_hits)} hits)"
        else:
            scores["quality_gates"] = "PASS"

        errors = [i for i in issues if i.severity == Severity.ERROR]
        is_valid = len(errors) == 0
        return NarrativeValidationResult(
            is_valid=is_valid,
            issues=issues,
            score_per_check=scores,
        )
