# Architecture

`ai-prose-guardrails` is a small, zero-dependency text-analysis library. There is no I/O, no global mutable state, and no model call — every function is a pure transform from a string (plus optional reference data) to a list of violation strings or a result dataclass. It is meant to be embedded inside a composition/generation loop and called both before (as prompt guidance) and after (as a gate) generation.

## Module map

| Module | Responsibility |
|--------|----------------|
| `ai_prose_guardrails/scanners.py` | The product core. All word frozensets (hard-block + warn-only AI tells, phrases, openers, regressive, jargon, hedging, filler), the statistic-detection and vignette-shape regexes, and the seven `scan_for_*` functions. Each returns a sorted `list[str]` of violations. The only config seam is `extra_banned_words` (additive-only). |
| `ai_prose_guardrails/validator.py` | `ProseValidator` — post-generation integrity (invented statistics via `_STAT_PATTERN`, synonym drift, term/outcome conflation, hallucinated capabilities via `_CAPABILITY_INDICATORS`, AI tells). `ValidationResult` dataclass. `format_correction_prompt()` helper for blocking-mode retry. All domain data is injected at construction. |
| `ai_prose_guardrails/narrative_validator.py` | `NarrativeValidator` — a severity-tiered orchestration of six scanners into a 9-check stack. `Severity` enum, `NarrativeIssue` / `NarrativeValidationResult` dataclasses. Read-only by construction. |
| `ai_prose_guardrails/prompts.py` | The same rules expressed as reusable prompt-block strings + two `build_*` helpers for terminology/feature blocks. |
| `ai_prose_guardrails/__init__.py` | Re-exports the public API and `__version__`. |

## Data flow

```
your generation loop
        │  (before)  inject prompt blocks from ai_prose_guardrails.prompts
        ▼
   language model
        │  produces draft text
        ▼
   scan_for_* (deterministic)  ───►  list[str] violations
        │                                   │
        ▼                                   ▼
   ProseValidator.validate()      NarrativeValidator.validate()
        │                                   │
        ▼                                   ▼
   ValidationResult               NarrativeValidationResult
   (errors block, warnings        (errors / warnings / infos by
    surface)                       per-check severity tier)
        │
        └──► format_correction_prompt(...) ──► re-prompt the model (retry)
```

## Seams (external dependencies / injection points)

| Seam | Status |
|------|--------|
| Runtime dependencies | **None.** Pure standard library (`re`, `dataclasses`, `enum`, `logging`). |
| Extra banned words | `scan_for_ai_tells(..., extra_banned_words=...)` and `ProseValidator(extra_banned_words=...)`. **Additive-only** — merged as `builtin | extras`; config can ADD tells but never remove a built-in nor disable a scanner. Default empty => byte-for-byte built-in behavior. |
| Curated metrics / Re-Act claims | Injected into `ProseValidator(curated_metrics=..., react_claims=...)`. Numbers traceable to these are *not* flagged as invented. Default empty. |
| Canonical terminology / synonyms | Injected into `ProseValidator(synonyms=...)`. Default empty (no synonym is forbidden by default). |
| Product names | Injected into `ProseValidator(product_names=...)` for term/outcome-conflation detection. Default empty. |
| Feature whitelist | Injected into `ProseValidator(allowed_features=...)` (or per-call) for hallucination detection. Default empty. |
| Severity tiers | `NarrativeValidator(severity_overrides=...)` re-maps any check to `error` / `warning` / `info`. |
| Word-count band | `NarrativeValidator(word_count_band=(min, max))` and the same kwarg on `scan_for_vignette_discipline`. |

## Design invariants

- **Deterministic and side-effect free** — the same input always yields the same violations; no network, no randomness, no I/O.
- **Additive-only override** — no configuration path can silence a built-in tell or turn a scanner off.
- **Read-only validators** — `NarrativeValidator` exposes no `auto_promote_*`, `mutate_*`, or `dispatch_*` method; it inspects, it does not act.
- **Domain-neutral** — no word list, regex, or default references any specific industry or product; all domain knowledge is caller-supplied reference data.
