"""Minimal, runnable example — no domain dependencies.

Run it:

    python examples/minimal/quickstart.py

It scans a machine-flavored draft for AI tells, then runs the full prose
validator against a draft that invents a statistic, and prints what each
catches.
"""
import json

from ai_prose_guardrails import ProseValidator, scan_for_ai_tells


def scan_demo() -> None:
    machine_draft = (
        "I hope this email finds you well. We delve into a robust, seamless "
        "tapestry of synergy to leverage transformative outcomes."
    )
    human_draft = "Your team re-keys orders by hand most mornings. Worth a look."

    print("# AI-tell scan — machine-flavored draft")
    print(json.dumps(scan_for_ai_tells(machine_draft), indent=2))

    print("\n# AI-tell scan — clean human draft (expect empty)")
    print(json.dumps(scan_for_ai_tells(human_draft), indent=2))


def validate_demo() -> None:
    # The validator knows only what you give it. Here the only sanctioned
    # statistic is a 30% benchmark — so a draft claiming 47% is flagged.
    validator = ProseValidator(
        curated_metrics=[{"benchmark": "30% faster", "label": "turnaround"}],
        synonyms={"online store": "Storefront"},
        allowed_features=["sends scheduled reminders"],
    )
    draft = (
        "Our online store cut turnaround by 47% and automatically predicts "
        "every outcome for you."
    )
    result = validator.validate(body=draft, subject="A quick note")

    print("\n# Prose validation — a draft that invents a statistic + misuses a term")
    print("is_valid:", result.is_valid)
    print("errors:")
    for e in result.errors:
        print("  -", e)
    print("warnings:")
    for w in result.warnings:
        print("  -", w)


if __name__ == "__main__":
    scan_demo()
    validate_demo()
