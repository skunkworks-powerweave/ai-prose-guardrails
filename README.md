# ai-prose-guardrails

**Deterministic prose-quality scanners + severity-tiered validators for machine-written text.**

Language models leave fingerprints: a small, predictable vocabulary of tells (`delve`, `leverage`, `robust`, `seamless`, `tapestry`, `synergy`), stock phrases ("in today's fast-paced", "it's worth noting"), throat-clearing openers ("I hope this email finds you well"), hedging, filler, corporate jargon, monotone rhythm, and invented statistics. `ai-prose-guardrails` catches all of it with plain, dependency-free Python — no model call, no API key, no probabilistic classifier.

It ships two layers:

| Layer | What it does |
|-------|--------------|
| **Scanners** | Pure functions over a string. Each returns a sorted list of human-readable violations (empty = clean). The word frozensets, regexes, and rhythm thresholds *are* the product. |
| **Validators** | `ProseValidator` (post-generation integrity: invented stats, synonym drift, hallucinated capabilities, AI tells) and `NarrativeValidator` (a severity-tiered 9-check stack for long-form prose). |

## The moat

Detecting AI-flavored prose is usually attempted with *another model* — expensive, non-deterministic, and impossible to audit ("why was this flagged?"). Here the judgment is a **curated, transparent, deterministic rule set**: a finite vocabulary of tells split into a blocking hard-tier and a warn-only tier, plus structural heuristics for rhythm, specificity, and template detection. The same rules are exported as **prompt blocks** (`ai_prose_guardrails.prompts`) so you can push the discipline *into* the model up front and *verify* it after — belt and suspenders. The valuable, hard-to-fake asset is the rule set itself: it encodes years of "this reads like a machine wrote it" judgment as code a reviewer can read, diff, and extend. See [docs/MOAT.md](docs/MOAT.md).

## Install

```bash
pip install -e .
```

Zero runtime dependencies — pure standard library, Python 3.9+.

## Quickstart

```python
from ai_prose_guardrails import scan_for_ai_tells, ProseValidator

# 1) Scan any string for AI tells.
scan_for_ai_tells("We delve into a robust, seamless tapestry of synergy.")
# -> ['hard: delve', 'hard: robust', 'hard: seamless', 'hard: synergy', 'hard: tapestry']

scan_for_ai_tells("Your team re-keys orders by hand most mornings. Worth a look.")
# -> []   (clean)

# 2) Validate composed output against YOUR reference data.
v = ProseValidator(
    curated_metrics=[{"benchmark": "30% faster", "label": "turnaround"}],  # the only sanctioned stats
    synonyms={"online store": "Storefront"},                               # YOUR canonical terms
    allowed_features=["sends scheduled reminders"],                        # YOUR capability whitelist
)
result = v.validate(body="Our online store cut turnaround by 47%.", subject="A note")
result.is_valid        # False
result.errors          # invented '47%' + 'online store' should be 'Storefront'
```

A full runnable demo is in [examples/minimal/quickstart.py](examples/minimal/quickstart.py).

## What's here

- `scan_for_ai_tells` — two-tier (hard-block / warn-only) word, phrase, opener, jargon, hedging, filler + long-sentence scan. `extra_banned_words` is an **additive-only** seam.
- `scan_for_rhythm` — sentence/paragraph rhythm (2-4 sentences/paragraph, 8-14 word average, max 20 words, max 2 commas).
- `scan_for_specificity`, `scan_for_genuineness`, `scan_for_peer_voice` — template / specificity detection.
- `scan_for_vignette_discipline`, `scan_for_quality_gates` — long-form discipline (anonymization, product position, word-count band, heading nesting, phrase freshness).
- `ProseValidator` — invented statistics, synonym drift, term/outcome conflation, hallucinated capabilities, AI tells — all against caller-injected reference data.
- `NarrativeValidator` — a severity-tiered (`error` / `warning` / `info`) 9-check stack with per-check overrides.
- `ai_prose_guardrails.prompts` — the same rules as ready-to-paste prompt blocks.

Full reference: [docs/API.md](docs/API.md). How to extend it for your domain: [docs/FORKING.md](docs/FORKING.md).

## License

MIT — see [LICENSE](LICENSE). Portions of the rule sets originated in a sibling project by the same author; see [NOTICE](NOTICE).

<!-- POWERWEAVE-SEO:START -->

---

## About Powerweave Skunkworks

**Powerweave Skunkworks** is the **AI R&D division** of [Powerweave Software Services](https://powerweave.com) — a rapid-innovation lab that turns real-world product feedback into working, reusable, open-source building blocks. Working in parallel to the main engineering backlog, a lean, cross-functional team of product and technology specialists (UX, data, software engineering, and AI) fast-tracks high-priority ideas into validated modules ready for full-scale build-out.

**`ai-prose-guardrails`** is one such building block — a **de-domained, MIT-licensed, dependency-light** component extracted from Powerweave's internal R&D and engineered to be forked into any SaaS or enterprise product.

- 🧪 **Powerweave Skunkworks on GitHub** — https://github.com/skunkworks-powerweave
- 🌐 **Powerweave** — https://powerweave.com
- 💼 **Powerweave on LinkedIn** — https://www.linkedin.com/company/powerweave

## About Powerweave

[Powerweave Software Services Pvt. Ltd.](https://powerweave.com) is a digital-transformation company founded in 2001 and headquartered in Mumbai, India. With **25+ years of experience**, **1,700+ professionals**, and **350+ global customers**, Powerweave builds platforms, processes, and teams across **enterprise eCommerce, AI-powered procurement, Microsoft Dynamics ERP, business services, and sustainability** — with a strong focus on **cutting-edge AI automation** that streamlines workflows, reduces manual errors, and accelerates decision-making. Powerweave is **ISO 27001:2013** certified.

**Explore Powerweave**
- 🌐 Website — https://powerweave.com
- 💼 LinkedIn — https://www.linkedin.com/company/powerweave
- 𝕏 Twitter / X — https://twitter.com/powerweave
- ▶️ YouTube — https://www.youtube.com/channel/UCE1t_rg38z4n5BAg29PDZFA
- 📘 Facebook — https://www.facebook.com/PowerweaveSoftwareSolutions/
- 🛒 Enterprise eCommerce — https://www.powerweave.com/solutions/enterprise-ecommerce/
- 📦 AI-Powered Procurement — https://www.powerweave.com/solutions/procurement/
- 🧮 Microsoft Dynamics ERP — https://www.powerweave.com/solutions/microsoft-dynamics-erp/
- 🌱 Snowkap — Sustainability — https://www.snowkap.com/
- 🎨 Powerweave Studio — https://www.powerweavestudio.com/
- 🧑‍💼 About Us & Leadership — https://www.powerweave.com/about-us/
- 🚀 Careers — https://www.powerweave.com/careers/

## Maintainers — Powerweave Skunkworks

- [Rajesh Patel](https://www.linkedin.com/in/rajesh-patel-7ba1164/)
- [Tarun Bhasin](https://www.linkedin.com/in/tarun-bhasin/)
- [Ayadi Mishra](https://www.linkedin.com/in/ayadimishra-climate-adaptation-and-ecosystem-restoration/)
- [Rahil Naik](https://www.linkedin.com/in/rahil-naik-b32244349/)

---
<sub><b>Keywords:</b> writing-quality · ai-detection · prose · guardrails · content-validation · humanization · llm · Powerweave · Powerweave Skunkworks · AI R&D · open source · MIT · Python · forkable.</sub>

<!-- POWERWEAVE-SEO:END -->
