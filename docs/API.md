# API reference

All public symbols are importable from the top-level package:

```python
from ai_prose_guardrails import (
    scan_for_ai_tells,
    scan_for_vignette_discipline, scan_for_specificity,
    scan_for_genuineness, scan_for_peer_voice,
    scan_for_rhythm, scan_for_quality_gates,
    ProseValidator, ValidationResult, format_correction_prompt,
    NarrativeValidator, NarrativeValidationResult, NarrativeIssue, Severity,
)
```

Reusable prompt blocks live in the `ai_prose_guardrails.prompts` submodule.

## Scanners

Every scanner is a pure function returning a **sorted `list[str]`** of human-readable violations. An empty list means the text is clean for that check.

### `scan_for_ai_tells(body, subject="", *, extra_banned_words=None)`
Scans `body` + `subject` (lower-cased and concatenated) for the curated tell vocabulary.

| Hit format | Source |
|------------|--------|
| `hard: <word>` | a hard-block AI-tell word (14 built-ins; blocking) |
| `warn: <word>` | a warn-only AI-tell word (33 built-ins; non-blocking) |
| `<phrase>` | a stock AI phrase (e.g. `in today's fast-paced`) |
| `<opener>` | a throat-clearing / meta-preamble opener |
| `regressive: '<phrase>'` | a self-deprecating phrasing |
| `jargon: '<phrase>'` | corporate jargon with a plain-English substitute |
| `hedging: '<phrase>'` | a hedging word |
| `filler: '<phrase>'` | a zero-content filler phrase |
| `long sentence: <n> commas: "<preview>"` | a sentence with more than 2 commas |

`extra_banned_words` (a `frozenset[str]`) is **additive-only**: merged into the built-in hard-block set as `builtin | extras`. It can add tells but never remove a built-in nor disable the scan.

### `scan_for_rhythm(body)`
Per paragraph (split on blank lines) and per sentence: flags paragraphs with 5+ sentences, paragraphs whose average sentence length is `< 8` (when >1 sentence) or `> 14` words, and any sentence over 20 words.

### `scan_for_vignette_discipline(body, source_names=None, product_names=None, word_count_band=(2500, 3500))`
Long-form discipline: word-count hard floor 2000 / ceiling 4000 (with a soft target band), a `>= 3` vignette-shaped-paragraph minimum, verbatim leakage of any `source_names` (anonymization), and any `product_names` appearing before the last 25% of the document.

### `scan_for_specificity(body_sections, section_minimums=None)`
Counts "specific details" (money, number+unit, multi-word proper nouns, quoted phrases) per section and flags sections below their minimum. `body_sections` is `{section_name: text}`; `section_minimums` is `{section_name: int}` (a generic default set is used if omitted).

### `scan_for_genuineness(first_sentences)`
Flags any first sentence containing **no** proper-noun phrase, **no** number/unit, and **no** acronym — the signature of a template that could be retargeted to anyone.

### `scan_for_peer_voice(first_sentences, domain_shorthand_terms=None)`
Flags first sentences that contain **none** of the caller-supplied `domain_shorthand_terms`. An empty/omitted term list disables the check (returns `[]`).

### `scan_for_quality_gates(body, last_n_outputs=None, allowed_features=None, curated_metrics=None)`
Structure + freshness: flags markdown heading-level jumps (e.g. H1→H3) and any 6-word window in `body` that appears verbatim in one of `last_n_outputs`. (`allowed_features` / `curated_metrics` are accepted for symmetry; capability + traceability checks are performed by `ProseValidator`.)

## `ProseValidator`

Post-generation integrity. All domain knowledge is injected at construction:

```python
ProseValidator(
    *, curated_metrics=None, react_claims=None, synonyms=None,
    product_names=None, allowed_features=None, extra_banned_words=None,
)
```

| Constructor arg | Effect |
|-----------------|--------|
| `curated_metrics: list[dict]` | dicts with `benchmark` / `label`; numbers in `benchmark` are treated as valid (not "invented") |
| `react_claims: list[dict]` | dicts with `surface`/`reason`/`challenge`/`refined` text layers; numbers in them are also valid |
| `synonyms: dict[str, str]` | forbidden synonym → canonical term |
| `product_names: list[str]` | names used for term/outcome-conflation detection |
| `allowed_features: list[str]` | the capability whitelist for hallucination detection |
| `extra_banned_words: frozenset[str]` | additive-only extra hard-block tells |

| Method | Returns | Description |
|--------|---------|-------------|
| `validate(body, subject, allowed_features=None, curated_metrics=None)` | `ValidationResult` | Runs 5 checks: invented statistics (error), synonym violations (error), term/outcome conflation (warning), hallucinated capabilities (warning), AI tells (warning). The two kwargs override the construction-time lists per call. |
| `validate_narrative(body, title, *, source_names=, product_names=, domain_shorthand_terms=, section_minimums=, body_sections=, first_sentences=, last_n_outputs=, allowed_features=, curated_metrics=, word_count_band=)` | `ValidationResult` | Everything `validate` does **plus** the six narrative scanners. vignette + specificity + rhythm are added as **errors**; genuineness + peer + quality as **warnings**. Per-tier hit lists are populated on the result. |

### `ValidationResult`

Dataclass. `is_valid: bool` is `True` iff `errors` is empty.

Fields: `is_valid`, `warnings: list[str]`, `errors: list[str]`, `ai_tell_hard_block_hits`, `ai_tell_warn_only_hits`, `vignette_discipline_hits`, `specificity_hits`, `genuineness_hits`, `peer_voice_hits`, `rhythm_hits`, `quality_gate_hits` (all `list[str]`, default empty).

### `format_correction_prompt(original_prompt, errors)`
Appends a "CORRECTIONS REQUIRED" block listing `errors` to `original_prompt`, for blocking-mode retry.

## `NarrativeValidator`

A severity-tiered orchestration of six scanners into a 9-check stack. Read-only.

```python
NarrativeValidator(*, severity_overrides=None, word_count_band=(2500, 3500))
```

`severity_overrides` re-maps any check name (`vignette_discipline`, `specificity`, `rhythm`, `genuineness`, `peer_voice`, `quality_gates`) to a `Severity`. Defaults: vignette/specificity/rhythm = `ERROR`; genuineness/peer/quality = `WARNING`.

| Method | Returns |
|--------|---------|
| `validate(*, body, body_sections=, first_sentences=, source_names=, product_names=, domain_shorthand_terms=, section_minimums=, last_n_outputs=, allowed_features=, curated_metrics=)` | `NarrativeValidationResult` |

### `Severity`
`str` enum: `ERROR = "error"`, `WARNING = "warning"`, `INFO = "info"`.

### `NarrativeIssue`
Dataclass: `check_name: str`, `severity: Severity`, `message: str`, `section_id: Optional[str]`.

### `NarrativeValidationResult`
Dataclass: `is_valid: bool` (no error-tier issues), `issues: list[NarrativeIssue]`, `score_per_check: dict[str, str]` (`"PASS"` / `"FAIL (...)"` / `"SKIPPED (...)"`). Properties `errors`, `warnings`, `infos` partition `issues` by severity.

## `ai_prose_guardrails.prompts`

Ready-to-paste prompt-block strings (no placeholders unless noted): `WRITING_STYLE`, `AI_TELL_WORDS_BAN`, `HUMAN_WRITING_RHYTHM`, `SIMPLE_LANGUAGE`, `BANNED_CORPORATE_JARGON`, `BANNED_HEDGING`, `BANNED_FILLER`, `GENUINENESS_TEST`, `PEER_TEST`, `SPECIFICITY_TEST`, `RHYTHM_REQUIREMENTS`, `QUALITY_GATES`.

Templated: `TERMINOLOGY_LOCK` (one `{terminology_lock_list}` field), `FEATURES_REFERENCE_TEMPLATE` (one `{features_list}` field).

Helpers: `build_terminology_lock(terms)` and `build_features_block(features)` render those two blocks from iterables (returning a safe empty/placeholder string when given nothing).
