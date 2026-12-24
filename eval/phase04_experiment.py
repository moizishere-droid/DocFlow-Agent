"""Run deterministic fixture experiments (no held-out files, model API or AWS)."""

import json
from collections import Counter
from pathlib import Path

from app.core.currency import load_pinned_registry, parse_amount
from app.core.field_mapping import classify_label, normalized_label
from app.core.validation import validate_document
from eval.phase04_fixtures import REFERENCE_DATE, cases

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "eval/results/phase04"

# Explicit development examples, not a held-out or independently collected corpus.
LABEL_CASES = [
    ("Item", "item_description"),
    ("Product", "item_description"),
    ("Material", "item_description"),
    ("Description", "item_description"),
    ("Article", "item_description"),
    ("Vendor", "vendor_name"),
    ("Seller", "vendor_name"),
    ("Merchant", "vendor_name"),
    ("Supplier", "vendor_name"),
    ("Tax", "tax"),
    ("VAT", "tax"),
    ("GST", "tax"),
    ("Sales Tax", "tax"),
    ("VAT (10%)", "tax"),
    ("TVA", "tax"),
    ("IVA", "tax"),
    ("Subtotal", "subtotal"),
    ("Sous-total", "subtotal"),
    ("Total", "total"),
    ("Grand Total", "total"),
    ("Gross Total", "total"),
    ("Line Total", "line_amount"),
    ("Amount Due", "settlement"),
    ("Net Payable", "settlement"),
    ("Cash", "settlement"),
    ("Discount Total", "discount"),
    ("Service Charge", "service_charge"),
    ("Tip", "tip"),
    ("Totality", None),
    ("Other amount", None),
    ("Unrecognized descriptor", None),
    ("Tax identifier", None),
]
EXACT = {
    "item": "item_description",
    "vendor": "vendor_name",
    "tax": "tax",
    "subtotal": "subtotal",
    "total": "total",
    "discount": "discount",
    "tip": "tip",
}


def experiment():
    registry = load_pinned_registry()
    mapping = []
    for label, expected in LABEL_CASES:
        mapping.append(
            dict(
                label=label,
                expected=expected,
                exact=EXACT.get(normalized_label(label)),
                contextual=classify_label(label),
            )
        )
    evaluated = []
    for scenario in cases():
        report = validate_document(
            scenario.envelope, scenario.source, registry, reference_date=REFERENCE_DATE
        )
        failed = [c.code for c in report.checks if c.status != "pass"]
        evaluated.append(
            dict(
                scenario=scenario.name,
                expected_local_pass=scenario.should_pass,
                observed_local_pass=report.passes_local_checks,
                expected_check=scenario.expected_code,
                expected_check_detected=scenario.expected_code is None
                or scenario.expected_code in failed,
                failure_codes=sorted(set(failed)),
                check_statuses=dict(Counter(c.status for c in report.checks)),
            )
        )
    numeric_cases = [
        ("PKR", "4500.00", None, "4500.00"),
        ("USD", "1,234.56", None, "1234.56"),
        ("EUR", "1.234,56", None, "1234.56"),
        ("IDR", "25.000", "comma_decimal", "25000"),
        ("KWD", "12.345", "dot_decimal", "12.345"),
        ("JPY", "1,234", "dot_decimal", "1234"),
        ("CAD", "1 234,56", "comma_decimal", "1234.56"),
        ("CHF", "1'234.56", "dot_decimal", "1234.56"),
        ("BHD", "1.234", "dot_decimal", "1.234"),
        ("TND", "1 234,567", "comma_decimal", "1234.567"),
    ]
    numeric = [
        dict(
            currency=code,
            literal=literal,
            style=style,
            expected=expected,
            actual=str(parse_amount(literal, registry.minor_units(code), style)),
        )
        for code, literal, style, expected in numeric_cases
    ]
    from decimal import Decimal

    data = {
        "reference_date": REFERENCE_DATE.isoformat(),
        "currency_reference": {
            "publication_date": registry.publication_date,
            "sha256": registry.sha256,
            "distinct_codes": len(registry.codes),
            "numeric_minor_unit_codes": sum(x is not None for x in registry.codes.values()),
        },
        "mapping": {
            "scope": "authored known and unknown label examples; not independent semantic accuracy",
            "rows": mapping,
            "exact_hits": sum(r["exact"] == r["expected"] for r in mapping),
            "contextual_hits": sum(r["contextual"] == r["expected"] for r in mapping),
            "count": len(mapping),
        },
        "numeric": {
            "rows": numeric,
            "hits": sum(Decimal(r["actual"]) == Decimal(r["expected"]) for r in numeric),
            "count": len(numeric),
        },
        "validation": {
            "rows": evaluated,
            "count": len(evaluated),
            "expected_pass": sum(r["expected_local_pass"] for r in evaluated),
            "correct_pass": sum(
                r["expected_local_pass"] and r["observed_local_pass"] for r in evaluated
            ),
            "expected_block": sum(not r["expected_local_pass"] for r in evaluated),
            "correct_block": sum(
                not r["expected_local_pass"] and not r["observed_local_pass"] for r in evaluated
            ),
            "expected_failure_check_detected": sum(
                not r["expected_local_pass"] and r["expected_check_detected"] for r in evaluated
            ),
        },
        "paid_calls": 0,
        "aws_resources_created": 0,
        "heldout_used": False,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "validation.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    result = experiment()
    print(
        "Contextual labels:", result["mapping"]["contextual_hits"], "/", result["mapping"]["count"]
    )
    print("Numeric examples:", result["numeric"]["hits"], "/", result["numeric"]["count"])
    print("Validation:", {k: v for k, v in result["validation"].items() if k != "rows"})
