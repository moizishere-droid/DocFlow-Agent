"""Authored development-only candidate/evidence fixtures for validation research.

Not model predictions. Never use benchmark references to fill a live extraction.
"""

from dataclasses import dataclass
from datetime import date

from app.core.receipt_schema import ExtractedDocument, ExtractionEnvelope, FieldEvidence
from app.core.validation import OCRSource

REFERENCE_DATE = date(2026, 12, 24)


def absent():
    return dict(status="not_observed", amount=None, scope=None, tax_treatment=None)


@dataclass(frozen=True)
class Scenario:
    name: str
    envelope: ExtractionEnvelope
    source: OCRSource
    should_pass: bool
    expected_code: str | None = None


def base_case(
    name="clean",
    *,
    currency="PKR",
    total="22.00",
    printed_total=None,
    tax="2.00",
    tax_status="exclusive",
    date_text="2026-01-12",
    date_value="2026-01-12",
    item_label="Product",
    tax_label="VAT",
    total_label="Grand Total",
    extra=(),
    prefix=(),
    quantity="2",
    unit_price="10.00",
    line_amount="20.00",
    subtotal="20.00",
    print_amounts=None,
    omit_evidence=(),
    discount=None,
    should_pass=True,
    expected_code=None,
):
    lines = []
    evidence = []

    def raw(text):
        line_id = str(len(lines) + 1)
        lines.append((line_id, text))
        return line_id

    def span(line_id, start, text):
        return dict(
            attempt=1, page=1, line_id=line_id, start=start, end=start + len(text), text=text
        )

    def add(field, label, literal, monetary=False):
        printed = (print_amounts or {}).get(field, literal)
        before = f"{label}: " if label else ""
        if monetary:
            before += f"{currency} "
        line_id = raw(before + printed)
        if field not in omit_evidence:
            evidence.append(
                FieldEvidence.model_validate(
                    dict(
                        field=field,
                        value=span(line_id, len(before), printed),
                        label=span(line_id, 0, label) if label else None,
                    )
                )
            )

    for line in prefix:
        raw(line)
    add("vendor_name", "Seller", "Fictional Example Shop")
    if date_text is not None:
        add("document_date", "Date", date_text)
    add("currency", "Currency", currency)
    add("line_items.0.description", item_label, "Sample")
    if quantity is not None:
        add("line_items.0.quantity", "Qty", quantity)
    if unit_price is not None:
        add("line_items.0.unit_price", "Unit price", unit_price, True)
    add("line_items.0.amount", "Line total", line_amount, True)
    add("subtotal", "Subtotal", subtotal, True)
    if tax_status == "none":
        line_id = raw("No tax")
        for field in ("tax", "tax_inclusion"):
            evidence.append(
                FieldEvidence.model_validate(
                    dict(field=field, value=span(line_id, 0, "No tax"), label=None)
                )
            )
    else:
        add("tax_inclusion", None, f"Tax {tax_status}")
        if tax is not None:
            add("tax", tax_label, tax, True)
    discount = discount or absent()
    if discount["amount"] is not None:
        add("discount.amount", "Discount", discount["amount"], True)
    add("total", total_label, printed_total or total, True)
    for line in extra:
        raw(line)
    document = ExtractedDocument.model_validate(
        dict(
            vendor_name="Fictional Example Shop",
            vendor_address=None,
            document_date=date_value,
            currency=currency,
            line_items=[
                dict(
                    description="Sample",
                    quantity=quantity,
                    unit_price=unit_price,
                    amount=line_amount,
                    discount=absent(),
                )
            ],
            subtotal=subtotal,
            tax=tax,
            tax_inclusion=tax_status,
            discount=discount,
            tip=absent(),
            service_charge=absent(),
            other_fee=absent(),
            total=total,
        )
    )
    return Scenario(
        name,
        ExtractionEnvelope(
            provenance="rule_based", ocr_attempt=1, document=document, evidence=evidence
        ),
        OCRSource(1, tuple(lines)),
        should_pass,
        expected_code,
    )


def cases():
    return [
        base_case(),
        base_case("synonym", item_label="Material", tax_label="GST", total_label="Gross Total"),
        base_case(
            "zero_minor_units",
            currency="JPY",
            total="22",
            tax="2",
            unit_price="10",
            line_amount="20",
            subtotal="20",
        ),
        base_case(
            "three_minor_units",
            currency="KWD",
            total="22.000",
            tax="2.000",
            unit_price="10.000",
            line_amount="20.000",
            subtotal="20.000",
            prefix=("Locale: en-KW; decimal dot",),
        ),
        base_case(
            "comma_decimal",
            currency="EUR",
            prefix=("Locale: de-DE; decimal comma",),
            print_amounts={
                "subtotal": "20,00",
                "total": "22,00",
                "tax": "2,00",
                "line_items.0.amount": "20,00",
                "line_items.0.unit_price": "10,00",
            },
        ),
        base_case("explicit_no_tax", tax_status="none", tax="0", total="20.00"),
        base_case(
            "explicit_zero_discount",
            discount=dict(
                status="explicit_zero", amount="0.00", scope="document", tax_treatment=None
            ),
        ),
        base_case("incorrect_total", total="27.00", should_pass=False, expected_code="total_sum"),
        base_case(
            "invented_total",
            total="22.00",
            printed_total="27.00",
            should_pass=False,
            expected_code="unsupported_value",
        ),
        base_case(
            "incorrect_quantity_product",
            quantity="3",
            should_pass=False,
            expected_code="quantity_times_unit_price",
        ),
        base_case(
            "missing_tax", tax=None, should_pass=False, expected_code="missing_required_field"
        ),
        base_case(
            "missing_date",
            date_text=None,
            date_value=None,
            should_pass=False,
            expected_code="date_missing",
        ),
        base_case(
            "missing_total_evidence",
            omit_evidence=("total",),
            should_pass=False,
            expected_code="missing_evidence",
        ),
        base_case(
            "hidden_discount",
            extra=("Discount: PKR 2.00",),
            should_pass=False,
            expected_code="unresolved_adjustment_indicator",
        ),
        base_case(
            "hidden_tip",
            extra=("Tip: PKR 5.00",),
            should_pass=False,
            expected_code="unresolved_adjustment_indicator",
        ),
        base_case(
            "hidden_service_charge",
            extra=("Service charge: PKR 3.00",),
            should_pass=False,
            expected_code="unresolved_adjustment_indicator",
        ),
        base_case(
            "inclusive_tax",
            tax_status="inclusive",
            should_pass=False,
            expected_code="unsupported_tax_treatment",
        ),
        base_case(
            "visible_discount",
            discount=dict(
                status="present", amount="2.00", scope="document", tax_treatment="pre_tax"
            ),
            should_pass=False,
            expected_code="unsupported_adjustment",
        ),
        base_case(
            "ambiguous_total_label",
            total_label="Amount Due",
            should_pass=False,
            expected_code="ambiguous_field_context",
        ),
        base_case(
            "competing_totals",
            extra=("Grand Total: PKR 30.00",),
            should_pass=False,
            expected_code="competing_total_or_settlement",
        ),
        base_case(
            "mixed_currencies",
            extra=("Alternate amount: EUR 17.50",),
            should_pass=False,
            expected_code="mixed_or_unknown_currency",
        ),
        base_case(
            "unknown_currency", currency="ZZZ", should_pass=False, expected_code="unknown_currency"
        ),
        base_case(
            "ambiguous_separator",
            printed_total="1,234",
            should_pass=False,
            expected_code="ambiguous_amount",
        ),
        base_case(
            "ambiguous_date",
            date_text="01/02/2026",
            date_value="2026-02-01",
            should_pass=False,
            expected_code="ambiguous_date",
        ),
        base_case(
            "future_date",
            date_text="2027-01-01",
            date_value="2027-01-01",
            should_pass=False,
            expected_code="date_plausibility",
        ),
        base_case(
            "conflicting_tax",
            extra=("Tax included",),
            should_pass=False,
            expected_code="conflicting_tax_treatment",
        ),
        base_case(
            "unfamiliar_label",
            item_label="Unrecognized descriptor",
            should_pass=False,
            expected_code="ambiguous_item_context",
        ),
        base_case(
            "partial_number",
            printed_total="122.00",
            total="22.00",
            should_pass=False,
            expected_code="unsupported_value",
        ),
    ]
