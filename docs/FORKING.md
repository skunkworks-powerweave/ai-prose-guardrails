# Forking this into your product

`ai-prose-guardrails` is designed to be embedded as-is. There is no domain code to strip — the word lists and heuristics are already neutral, and all domain knowledge is injected at call time. This guide covers the places you will customize.

## 1. Use it directly (recommended)

Vendor the `src/ai_prose_guardrails/` package into your project, or `pip install -e .` it. Call the scanners on any draft, and construct a `ProseValidator` with *your* reference data:

```python
from ai_prose_guardrails import scan_for_ai_tells, ProseValidator

# Fast, stateless: run on any string anywhere.
violations = scan_for_ai_tells(draft_text)

# Stateful: build once with your domain data, reuse across drafts.
validator = ProseValidator(
    curated_metrics=load_your_metrics(),     # the ONLY sanctioned statistics
    react_claims=load_your_claims(),         # supporting claims whose numbers are valid
    synonyms=load_your_synonym_map(),        # forbidden synonym -> canonical term
    product_names=load_your_product_names(), # for term/outcome-conflation checks
    allowed_features=load_your_features(),    # capability whitelist
)
result = validator.validate(body=draft, subject=subject)
if not result.is_valid:
    retry_prompt = format_correction_prompt(original_prompt, result.errors)
```

## 2. Extend the banned vocabulary — but only by adding

The AI-tell word lists are the curated core. The supported override seam is **additive only**:

```python
scan_for_ai_tells(text, extra_banned_words=frozenset({"widget", "leverages"}))
ProseValidator(extra_banned_words=frozenset({"widget"}))
```

Words you supply are merged into the built-in hard-block set (`builtin | extras`). There is deliberately **no** path to remove a built-in tell or disable a scanner — a config that tried to "unban" `delve` simply has no effect. If you genuinely want to drop a built-in, edit the frozenset in `scanners.py` directly and own the fork; keep it a `frozenset` so it stays auditable.

## 3. Tune thresholds for your medium

The rhythm and word-count numbers are tuned for general prose. If your medium differs (e.g. long technical docs vs. short messages), the seams are:

- **Word-count band** — pass `word_count_band=(min, max)` to `scan_for_vignette_discipline` or to `NarrativeValidator(...)`.
- **Section specificity minimums** — pass `section_minimums={...}` to `scan_for_specificity` / `NarrativeValidator.validate(...)`.
- **Hard-coded rhythm thresholds** (8/14/20 words, 2 commas, 5-sentence cap) live in `scan_for_rhythm`; change them in the fork if your medium needs different limits, but treat them as a versioned contract since downstream gates depend on them.

## 4. Re-map severities

`NarrativeValidator` ships sensible defaults (vignette/specificity/rhythm = `error`; genuineness/peer/quality = `warning`). Re-map any check without forking:

```python
from ai_prose_guardrails import NarrativeValidator, Severity

NarrativeValidator(severity_overrides={
    "rhythm": Severity.WARNING,      # don't block on rhythm
    "genuineness": Severity.ERROR,   # but do block on template first sentences
})
```

## 5. Push the rules into the model, too

Import the prompt blocks and prepend them to your system prompt so the model avoids violations up front. The same source of truth then verifies the output:

```python
from ai_prose_guardrails import prompts

system_prompt = "\n\n".join([
    prompts.WRITING_STYLE,
    prompts.AI_TELL_WORDS_BAN,
    prompts.HUMAN_WRITING_RHYTHM,
    prompts.build_terminology_lock(your_canonical_terms),  # fills the {…} slot
    prompts.build_features_block(your_features),
])
```

## What NOT to change

- The `hard:` / `warn:` prefix convention on AI-tell-word hits — callers split on it to decide what blocks versus what only surfaces.
- The additive-only contract of `extra_banned_words` — it is what guarantees no operator can quietly weaken the gate.
- The read-only nature of the validators — they inspect, they never act. Adding a mutation method defeats the point.
