# The moat: a transparent, deterministic judgment of writing quality

## The problem

Two things are getting harder at once: generating text at scale is trivial, and *telling whether text reads like a machine wrote it* is the new bottleneck. The instinctive answer — "use a model to grade the model" — is expensive (another inference per draft), non-deterministic (the same draft can pass on Monday and fail on Tuesday), and unauditable (you cannot show a reviewer *why* a sentence was flagged, only that some classifier disliked it). For anyone shipping written output at volume — outreach, documentation, articles, reports, summaries — that is a weak foundation for a quality gate.

## The structural advantage

`ai-prose-guardrails` makes the judgment a **curated, deterministic, inspectable rule set**. The core asset is the vocabulary itself: a hand-tuned list of AI-tell words split into a *blocking* hard tier and a *warn-only* tier, a set of stock phrases and throat-clearing openers, plus structural heuristics for rhythm, specificity, genuineness, and template detection. Every flag is a concrete, named rule a human can read, diff in code review, and extend.

Forked into a product, this confers four compounding advantages:

1. **Deterministic gates.** The same draft always produces the same verdict. You can pin behavior in CI, reproduce a flag exactly, and reason about regressions — none of which is possible with a probabilistic grader.
2. **Auditability.** Every violation is a human-readable string naming the exact word, phrase, or threshold that tripped. "Flagged `hard: delve` and a 23-word sentence" is defensible; "the classifier scored 0.71" is not.
3. **Free and offline.** No model call, no API key, no per-draft cost, no rate limit. The scan runs in microseconds on the standard library, so "check everything" has no budget line.
4. **Two-sided enforcement.** The identical rules ship as prompt blocks (`ai_prose_guardrails.prompts`). You push the discipline *into* the model up front *and* verify it after generation with the same canonical source of truth — and feed failures straight back as a correction prompt.

## Why it is hard to retrofit

The rule set is the moat, and rule sets are accreted, not invented in an afternoon. The value is in the *specific* choices: which fourteen words block versus which thirty-three only warn; that a sentence over twenty words is a tell but eighteen is fine; that a first sentence with zero proper nouns, zero numbers, and zero acronyms is a template. Those thresholds and lists are tuned judgment encoded as code. A competitor can call an LLM grader tomorrow; reproducing a curated, deterministic rule set that a reviewer trusts is the slow part.

## Where it pays off most

Any pipeline that generates prose at scale and needs a quality bar it can defend: large-volume outreach, auto-drafted documentation, content production, report and summary generation, editorial review queues. A generation loop whose every draft passes a transparent, deterministic guardrail — and whose every rejection comes with a named reason — is dramatically cheaper to operate and easier to trust than one gated by a black-box scorer.
