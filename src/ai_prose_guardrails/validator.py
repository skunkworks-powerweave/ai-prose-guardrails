"""Post-composition prose integrity validator.

Validates machine-composed prose against a set of injectable, caller-supplied
reference data to catch:

  1. Invented statistics not traceable to a curated metric list
  2. Synonym violations of caller-supplied canonical terminology
  3. Term/outcome conflation patterns (a named product directly claiming a metric)
  4. Hallucinated capabilities not in a caller-supplied feature whitelist
  5. AI-tell words / phrases (delegated to ``scanners.scan_for_ai_tells``)

Mode: collects errors (blocking) and warnings (non-blocking). All reference
data — curated metrics, canonical terminology, synonym map, product names,
allowed features, and any extra banned words — is supplied by the caller. The
validator has no built-in domain vocabulary and no external dependencies.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Optional

logger = logging.getLogger("ai_prose_guardrails.validator")


# ═══════════════════════════════════════════════════════════════
# Validation Result
# ═══════════════════════════════════════════════════════════════

@dataclass
class ValidationResult:
    """Result of post-composition prose integrity validation.

    ``ai_tell_hard_block_hits`` distinguishes the hard-block tier from
    ``ai_tell_warn_only_hits``. Hard-block hits should drive a rewrite; warn-only
    hits are surfaced but do not block.
    """
    is_valid: bool
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    ai_tell_hard_block_hits: List[str] = field(default_factory=list)
    ai_tell_warn_only_hits: List[str] = field(default_factory=list)
    vignette_discipline_hits: List[str] = field(default_factory=list)
    specificity_hits: List[str] = field(default_factory=list)
    genuineness_hits: List[str] = field(default_factory=list)
    peer_voice_hits: List[str] = field(default_factory=list)
    rhythm_hits: List[str] = field(default_factory=list)
    quality_gate_hits: List[str] = field(default_factory=list)


# ═══════════════════════════════════════════════════════════════
# Statistic / capability detection patterns
# ═══════════════════════════════════════════════════════════════

# Regex pattern to detect statistics/percentages in text.
_STAT_PATTERN = re.compile(
    r"""
    (?:                         # Match percentage claims
        (\d{1,3})               # 1-3 digit number
        \s*%                    # followed by %
    )
    |
    (?:                         # Match "X hours/days/minutes" savings
        (?:save|reduce|cut|eliminate|free\s+up|reclaim)\w*
        \s+
        (?:up\s+to\s+)?
        (\d+[\.\d]*)            # number
        \s*
        (?:hours?|days?|minutes?|hrs?|mins?)  # time unit
    )
    |
    (?:                         # Match dollar amounts
        \$\s*(\d[\d,]*)         # dollar sign + number
        (?:\s*(?:k|K|M|million|thousand))?
    )
    """,
    re.VERBOSE | re.IGNORECASE,
)

# Words that indicate a capability claim (used for hallucination detection).
_CAPABILITY_INDICATORS = [
    "automatically",
    "automates",
    "auto-",
    "built-in",
    "integrates with",
    "connects to",
    "supports",
    "enables",
    "provides",
    "includes",
    "features",
    "powered by",
    "real-time",
    "ai-powered",
    "ai-driven",
    "machine learning",
    "predictive",
]


# ═══════════════════════════════════════════════════════════════
# Prose Integrity Validator
# ═══════════════════════════════════════════════════════════════

class ProseValidator:
    """Validates composed prose against caller-supplied integrity reference data.

    Every piece of domain knowledge is injected at construction time:

        - ``curated_metrics``: list of dicts, each optionally carrying a
          ``benchmark`` and/or ``label`` field. Statistics that do not trace to
          one of these (or to a Re-Act claim) are flagged as invented.
        - ``react_claims``: list of dicts, each optionally carrying
          ``surface`` / ``reason`` / ``challenge`` / ``refined`` text layers,
          whose numbers also count as valid.
        - ``synonyms``: dict mapping a forbidden synonym -> the canonical term
          that must be used instead. Empty by default.
        - ``product_names``: list of named products/brands used to detect
          term/outcome conflation. Empty by default.
        - ``allowed_features``: the full feature whitelist used for
          hallucination detection. Empty by default.
        - ``extra_banned_words``: an additive-only set of extra hard-block
          AI-tell words merged into the built-in list. Empty by default.
    """

    def __init__(
        self,
        *,
        curated_metrics: Optional[List[Dict[str, Any]]] = None,
        react_claims: Optional[List[Dict[str, Any]]] = None,
        synonyms: Optional[Dict[str, str]] = None,
        product_names: Optional[List[str]] = None,
        allowed_features: Optional[List[str]] = None,
        extra_banned_words: Optional[FrozenSet[str]] = None,
    ):
        self._curated_metrics: List[Dict[str, Any]] = list(curated_metrics or [])
        self._react_claims: List[Dict[str, Any]] = list(react_claims or [])
        self._synonyms: Dict[str, str] = {
            str(k).lower(): str(v) for k, v in (synonyms or {}).items()
        }
        self.product_names: List[str] = [
            str(p).lower() for p in (product_names or []) if p
        ]
        self.all_features_raw: List[str] = list(allowed_features or [])
        self.extra_banned_words: FrozenSet[str] = frozenset(
            extra_banned_words or frozenset()
        )
        self._build_indexes()

    def _build_indexes(self):
        """Pre-build lookup structures for fast validation."""
        # All features as lowercase set
        self.all_features_lower: set = set()
        for f in self.all_features_raw:
            self.all_features_lower.add(f.lower().strip())

        # All metric benchmarks from curated metrics
        self.valid_benchmarks: set = set()
        self.valid_metric_labels: set = set()
        for m in self._curated_metrics:
            benchmark = m.get("benchmark", "")
            if benchmark:
                self.valid_benchmarks.add(benchmark.lower().strip())
            label = m.get("label", "")
            if label:
                self.valid_metric_labels.add(label.lower().strip())

        # Extract specific numbers/percentages from benchmarks for matching
        self.benchmark_numbers: set = set()
        for b in self.valid_benchmarks:
            for match in re.finditer(r'(\d+[\.\d]*)\s*%', b):
                self.benchmark_numbers.add(match.group(1))
            for match in re.finditer(r'(\d+[\.\d]*)\s*(?:hours?|days?|minutes?)', b):
                self.benchmark_numbers.add(match.group(1))

        # Synonym map (forbidden synonym -> canonical term)
        self.synonym_violations: Dict[str, str] = dict(self._synonyms)

        # All Re-Act claim text (for outcome source verification)
        self.react_texts: List[str] = []
        for claim in self._react_claims:
            for layer in ["surface", "reason", "challenge", "refined"]:
                text = claim.get(layer, "")
                if text:
                    self.react_texts.append(text.lower())

    def validate(
        self,
        body: str,
        subject: str,
        allowed_features: Optional[List[str]] = None,
        curated_metrics: Optional[List[Dict[str, Any]]] = None,
    ) -> ValidationResult:
        """Validate composed body and subject against prose integrity rules.

        Args:
            body: The composed body text.
            subject: The composed subject line (or title for a longer artifact).
            allowed_features: Optional per-call override of the feature
                whitelist. If None, uses the construction-time list.
            curated_metrics: Optional per-call list of metric dicts (with a
                ``benchmark`` field). Numbers in these are also treated as
                valid. If None, uses the construction-time list.

        Returns:
            ValidationResult with is_valid, warnings, and errors.
        """
        warnings: List[str] = []
        errors: List[str] = []

        combined_text = f"{subject}\n{body}"

        # ── Check 1: Invented statistics
        stat_errors = self._check_invented_statistics(combined_text, curated_metrics)
        errors.extend(stat_errors)

        # ── Check 2: Synonym violations
        synonym_errors = self._check_synonym_violations(combined_text)
        errors.extend(synonym_errors)

        # ── Check 3: Term-outcome conflation
        conflation_warnings = self._check_term_outcome_conflation(combined_text)
        warnings.extend(conflation_warnings)

        # ── Check 4: Hallucinated capabilities
        hallucination_warnings = self._check_hallucinated_capabilities(
            combined_text, allowed_features
        )
        warnings.extend(hallucination_warnings)

        # ── Check 5: AI-tell words / phrases (humanization)
        ai_tell_warnings, hard_hits, warn_hits = self._check_ai_tells(body, subject)
        warnings.extend(ai_tell_warnings)

        is_valid = len(errors) == 0
        return ValidationResult(
            is_valid=is_valid,
            warnings=warnings,
            errors=errors,
            ai_tell_hard_block_hits=hard_hits,
            ai_tell_warn_only_hits=warn_hits,
        )

    def validate_narrative(
        self,
        body: str,
        title: str,
        *,
        source_names: Optional[List[str]] = None,
        product_names: Optional[List[str]] = None,
        domain_shorthand_terms: Optional[List[str]] = None,
        section_minimums: Optional[Dict[str, int]] = None,
        body_sections: Optional[Dict[str, str]] = None,
        first_sentences: Optional[List[str]] = None,
        last_n_outputs: Optional[List[str]] = None,
        allowed_features: Optional[List[str]] = None,
        curated_metrics: Optional[List[Dict[str, Any]]] = None,
        word_count_band: tuple = (2500, 3500),
    ) -> ValidationResult:
        """Validate a long narrative body against the full gate stack.

        Includes everything :meth:`validate` does PLUS the six narrative
        gates: vignette discipline, specificity, genuineness, peer voice,
        rhythm, and quality gates. Vignette + specificity + rhythm are treated
        as ERRORS; genuineness + peer + quality are treated as WARNINGS.

        Returns:
            ValidationResult populated with all per-tier fields.
        """
        base = self.validate(
            body=body,
            subject=title,
            allowed_features=allowed_features,
            curated_metrics=curated_metrics,
        )

        from .scanners import (
            scan_for_genuineness,
            scan_for_peer_voice,
            scan_for_quality_gates,
            scan_for_rhythm,
            scan_for_specificity,
            scan_for_vignette_discipline,
        )

        vignette_hits = scan_for_vignette_discipline(
            body=body,
            source_names=source_names,
            product_names=product_names or self.product_names,
            word_count_band=word_count_band,
        )
        specificity_hits = scan_for_specificity(
            body_sections=body_sections or {},
            section_minimums=section_minimums,
        )
        genuineness_hits = scan_for_genuineness(
            first_sentences=first_sentences or [],
        )
        peer_hits = scan_for_peer_voice(
            first_sentences=first_sentences or [],
            domain_shorthand_terms=domain_shorthand_terms,
        )
        rhythm_hits = scan_for_rhythm(body=body)
        quality_hits = scan_for_quality_gates(
            body=body,
            last_n_outputs=last_n_outputs,
            allowed_features=allowed_features,
            curated_metrics=curated_metrics,
        )

        # vignette + specificity + rhythm treated as ERRORS in narrative mode;
        # genuineness + peer + quality treated as WARNINGS by default.
        base.errors.extend(f"vignette: {h}" for h in vignette_hits)
        base.errors.extend(f"specificity: {h}" for h in specificity_hits)
        base.errors.extend(f"rhythm: {h}" for h in rhythm_hits)
        base.warnings.extend(f"genuineness: {h}" for h in genuineness_hits)
        base.warnings.extend(f"peer: {h}" for h in peer_hits)
        base.warnings.extend(f"quality: {h}" for h in quality_hits)

        base.vignette_discipline_hits = vignette_hits
        base.specificity_hits = specificity_hits
        base.genuineness_hits = genuineness_hits
        base.peer_voice_hits = peer_hits
        base.rhythm_hits = rhythm_hits
        base.quality_gate_hits = quality_hits
        base.is_valid = len(base.errors) == 0
        return base

    def _check_ai_tells(self, body: str, subject: str) -> tuple:
        """Delegate to ``scanners.scan_for_ai_tells``; split hard vs warn tiers.

        Returns:
            (formatted_warnings, hard_block_hits, warn_only_hits)
        """
        from .scanners import scan_for_ai_tells
        hits = scan_for_ai_tells(
            body=body, subject=subject, extra_banned_words=self.extra_banned_words
        )
        formatted = [
            f"AI-tell detected: '{hit}' - rewrite with plainer, more human phrasing."
            for hit in hits
        ]
        hard_hits = [h for h in hits if h.startswith("hard: ")]
        warn_hits = [h for h in hits if h.startswith("warn: ")]
        return formatted, hard_hits, warn_hits

    def _check_invented_statistics(
        self,
        text: str,
        curated_metrics: Optional[List[Dict[str, Any]]] = None,
    ) -> List[str]:
        """Flag percentages/numbers/time-savings not traceable to curated metrics."""
        errors: List[str] = []

        valid_numbers = set(self.benchmark_numbers)
        if curated_metrics:
            for m in curated_metrics:
                benchmark = m.get("benchmark", "")
                if benchmark:
                    for match in re.finditer(r'(\d+[\.\d]*)', benchmark):
                        valid_numbers.add(match.group(1))

        for text_block in self.react_texts:
            for match in re.finditer(r'(\d+[\.\d]*)', text_block):
                valid_numbers.add(match.group(1))

        for match in _STAT_PATTERN.finditer(text):
            number = match.group(1) or match.group(2) or match.group(3)
            if number and number not in valid_numbers:
                try:
                    num_val = float(number.replace(",", ""))
                    if num_val <= 5:
                        continue
                except ValueError:
                    pass
                snippet = text[max(0, match.start() - 30):match.end() + 30].strip()
                errors.append(
                    f"Invented statistic: '{number}' in '...{snippet}...' "
                    f"not found in curated metrics or supporting claims"
                )

        return errors

    def _check_synonym_violations(self, text: str) -> List[str]:
        """Flag usage of known synonyms for canonical terms."""
        errors: List[str] = []
        text_lower = text.lower()

        for synonym, canonical in self.synonym_violations.items():
            if synonym in text_lower:
                if canonical.lower() not in text_lower:
                    errors.append(
                        f"Terminology violation: '{synonym}' used instead of "
                        f"canonical term '{canonical}'"
                    )

        return errors

    def _check_term_outcome_conflation(self, text: str) -> List[str]:
        """Detect patterns where a named product directly claims a metric outcome."""
        warnings: List[str] = []
        text_lower = text.lower()

        outcome_verbs = [
            "saves", "reduces", "cuts", "eliminates", "improves",
            "increases", "decreases", "lowers", "accelerates",
            "boosts", "drives",
        ]

        for product in self.product_names:
            if product not in text_lower:
                continue
            idx = 0
            while True:
                pos = text_lower.find(product, idx)
                if pos == -1:
                    break
                after = text_lower[pos + len(product):pos + len(product) + 50]
                for verb in outcome_verbs:
                    if verb in after:
                        if re.search(r'\d+\s*%', after):
                            snippet = text[pos:pos + len(product) + 60].strip()
                            warnings.append(
                                f"Term-outcome conflation: '{snippet}' — "
                                f"product name directly claims a metric outcome. "
                                f"Separate the capability (what it does) from the "
                                f"outcome (what changes for the reader)."
                            )
                        break
                idx = pos + 1

        return warnings

    def _check_hallucinated_capabilities(
        self,
        text: str,
        allowed_features: Optional[List[str]] = None,
    ) -> List[str]:
        """Flag capability claims that don't match any known feature."""
        warnings: List[str] = []
        text_lower = text.lower()

        feature_keywords: set = set()
        features_to_check = allowed_features if allowed_features else self.all_features_raw
        for f in features_to_check:
            words = f.lower().split()
            if len(words) >= 3:
                for i in range(len(words) - 2):
                    phrase = " ".join(words[i:i + 3])
                    feature_keywords.add(phrase)
            feature_keywords.add(f.lower().strip())

        for indicator in _CAPABILITY_INDICATORS:
            idx = 0
            while True:
                pos = text_lower.find(indicator, idx)
                if pos == -1:
                    break

                start = max(0, pos - 10)
                end = min(len(text), pos + len(indicator) + 80)
                context = text_lower[start:end]

                has_match = False
                for kw in feature_keywords:
                    if kw in context:
                        has_match = True
                        break

                if not has_match:
                    for f in features_to_check:
                        f_words = set(f.lower().split()) - {"and", "the", "a", "an", "or", "for", "with", "to", "in", "of"}
                        context_words = set(context.split()) - {"and", "the", "a", "an", "or", "for", "with", "to", "in", "of"}
                        overlap = f_words & context_words
                        if len(overlap) >= 3:
                            has_match = True
                            break

                if not has_match:
                    snippet = text[max(0, pos - 20):min(len(text), pos + len(indicator) + 60)].strip()
                    if len(snippet.split()) > 4:
                        warnings.append(
                            f"Possible hallucinated capability: '...{snippet}...' — "
                            f"could not match to a known feature in the whitelist"
                        )

                idx = pos + 1
                if len([w for w in warnings if indicator in w.lower()]) >= 3:
                    break

        return warnings


def format_correction_prompt(original_prompt: str, errors: List[str]) -> str:
    """Build a correction prompt that feeds validation errors back to the model.

    Used for blocking-mode retry: the original prompt is appended with the
    specific violations the model must fix.
    """
    corrections = "\n".join(f"  - {e}" for e in errors)
    return (
        f"{original_prompt}\n\n"
        f"CORRECTIONS REQUIRED (your previous output violated prose integrity rules — "
        f"you MUST fix all of these):\n{corrections}\n\n"
        f"Re-compose fixing ALL violations above. "
        f"Do not invent new statistics or features. "
        f"Use only the curated content and allowed features provided."
    )
