"""Phase 04 contract tests use fictional sources, not the frozen benchmark."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.core.currency import (
    CurrencyRegistry,
    InterpretationError,
    parse_amount,
    parse_date,
)
from app.core.field_mapping import classify_label
from app.core.receipt_schema import ExtractedDocument, MonetaryAdjustment
from app.core.validation import OCRSource, compare_candidates, validate_document
from eval.phase04_fixtures import REFERENCE_DATE, base_case, cases


@pytest.mark.parametrize(
    ("raw", "precision", "style", "expected"),
    [
        ("123.45", 2, None, "123.45"),
        ("1,234.56", 2, None, "1234.56"),
        ("1.234,56", 2, None, "1234.56"),
        ("25.000", 2, "comma_decimal", "25000"),
        ("1 234,567", 3, "comma_decimal", "1234.567"),
        ("1'234.56", 2, "dot_decimal", "1234.56"),
        ("1,234", 0, "dot_decimal", "1234"),
        ("12.345", 3, "dot_decimal", "12.345"),
    ],
)
def test_money(raw, precision, style, expected):
    assert parse_amount(raw, precision, style) == Decimal(expected)


@pytest.mark.parametrize(
    ("raw", "precision", "style", "code"),
    [
        ("1,234", 2, None, "ambiguous_amount"),
        ("25.000", 2, None, "ambiguous_amount"),
        ("12.345", 2, "dot_decimal", "invalid_precision"),
        ("1.25", 0, None, "invalid_precision"),
        ("12,34,567", 2, None, "invalid_amount"),
        ("1e3", 2, None, "invalid_amount"),
        ("-1.00", 2, None, "invalid_amount"),
    ],
)
def test_money_rejects(raw, precision, style, code):
    with pytest.raises(InterpretationError) as exc:
        parse_amount(raw, precision, style)
    assert exc.value.code == code


def test_dates_never_guess_ambiguous_order():
    assert parse_date("2026-01-12") == date(2026, 1, 12)
    assert parse_date("13/01/2026") == date(2026, 1, 13)
    assert parse_date("01/02/2026", "dmy") == date(2026, 2, 1)
    with pytest.raises(InterpretationError, match="ambiguous_date"):
        parse_date("01/02/2026")
    with pytest.raises(InterpretationError, match="invalid_date"):
        parse_date("2026-02-30")


def test_contextual_labels_distinguish_gross_and_settlement():
    assert classify_label("  Product ") == "item_description"
    assert classify_label("Material") == "item_description"
    assert classify_label("Seller") == "vendor_name"
    assert classify_label("VAT (10%)") == "tax"
    assert classify_label("Line total") == "line_amount"
    assert classify_label("Grand Total") == "total"
    assert classify_label("Amount Due") == "settlement"
    assert classify_label("Discount Total") == "discount"
    assert classify_label("Other amount") is None


def test_registry_xml_parses_all_codes_and_funds_without_allowlist():
    xml = b"""<ISO_4217 Pblshd="2026-01-01"><CcyTbl>
    <CcyNtry><Ccy>JPY</Ccy><CcyNm>Yen</CcyNm><CcyMnrUnts>0</CcyMnrUnts></CcyNtry>
    <CcyNtry><Ccy>XYZ</Ccy><CcyNm>Fictional unit</CcyNm><CcyMnrUnts>3</CcyMnrUnts></CcyNtry>
    <CcyNtry><Ccy>ZZF</Ccy><CcyNm IsFund="true">Fictional fund</CcyNm><CcyMnrUnts>2</CcyMnrUnts></CcyNtry>
    <CcyNtry><Ccy>XAU</Ccy><CcyNm>Gold</CcyNm><CcyMnrUnts>N.A.</CcyMnrUnts></CcyNtry>
    </CcyTbl></ISO_4217>"""
    reg = CurrencyRegistry.from_xml(xml)
    assert reg.minor_units("JPY") == 0
    assert reg.minor_units("XYZ") == 3  # test-only code; not a runtime ISO assertion
    with pytest.raises(InterpretationError, match="unsupported_currency"):
        reg.minor_units("ZZF")
    with pytest.raises(InterpretationError, match="unsupported_currency"):
        reg.minor_units("XAU")
    with pytest.raises(InterpretationError, match="unknown_currency"):
        reg.minor_units("ZZZ")


def empty_adjustment():
    return {"status": "not_observed", "amount": None, "scope": None, "tax_treatment": None}


def test_adjustment_contract_requires_valid_state_and_decimal():
    assert MonetaryAdjustment.model_validate(empty_adjustment()).amount is None
    for status, amount in (("not_observed", "0"), ("explicit_zero", None), ("present", "0")):
        with pytest.raises(ValidationError):
            MonetaryAdjustment.model_validate(
                {**empty_adjustment(), "status": status, "amount": amount}
            )
    with pytest.raises(ValidationError):
        MonetaryAdjustment.model_validate(
            {**empty_adjustment(), "status": "present", "amount": 1.1}
        )


def test_missing_required_schema_keys_and_unexpected_data_are_rejected():
    with pytest.raises(ValidationError):
        ExtractedDocument.model_validate({"vendor_name": "Fictional"})
    base = dict(
        vendor_name=None,
        vendor_address=None,
        document_date=None,
        currency=None,
        line_items=[],
        subtotal=None,
        tax=None,
        tax_inclusion="uncertain",
        total=None,
        **{k: empty_adjustment() for k in ("discount", "service_charge", "tip", "other_fee")},
    )
    document = ExtractedDocument.model_validate(base)
    assert document.total is None
    with pytest.raises(ValidationError):
        ExtractedDocument.model_validate({**base, "approve": True})


@pytest.fixture
def registry():
    # Test metadata only; no live ISO export or network needed in CI.
    return CurrencyRegistry(
        "2026-01-01", "fictional-test", {"PKR": 2, "EUR": 2, "JPY": 0, "KWD": 3}
    )


@pytest.mark.parametrize("scenario", cases(), ids=lambda s: s.name)
def test_authored_validation_scenario(scenario, registry):
    report = validate_document(
        scenario.envelope, scenario.source, registry, reference_date=REFERENCE_DATE
    )
    assert report.passes_local_checks == scenario.should_pass
    if scenario.expected_code:
        assert any(c.code == scenario.expected_code and c.status != "pass" for c in report.checks)


def test_exact_spans_reject_modified_retained_source(registry):
    scenario = base_case()
    lines = tuple((i, t.replace("22.00", "32.00")) for i, t in scenario.source.lines)
    report = validate_document(
        scenario.envelope, OCRSource(1, lines), registry, reference_date=REFERENCE_DATE
    )
    assert not report.passes_local_checks
    assert any(c.code == "invalid_source_span" and c.field == "total" for c in report.checks)


def test_exact_substring_of_larger_number_is_not_amount_evidence(registry):
    s = base_case(printed_total="122.00", total="22.00")
    old = next(e for e in s.envelope.evidence if e.field == "total")
    partial = old.value.model_copy(update={"start": old.value.start + 1, "text": "22.00"})
    envelope = s.envelope.model_copy(
        update={
            "evidence": [
                e if e.field != "total" else old.model_copy(update={"value": partial})
                for e in s.envelope.evidence
            ]
        }
    )
    report = validate_document(envelope, s.source, registry, reference_date=REFERENCE_DATE)
    assert any(c.code == "partial_amount_evidence" for c in report.checks)
    assert not report.passes_local_checks


def test_omitted_visible_quantity_and_price_are_not_silently_ignored(registry):
    s = base_case()
    d = s.envelope.document
    item = d.line_items[0].model_copy(update={"quantity": None, "unit_price": None})
    envelope = s.envelope.model_copy(
        update={
            "document": d.model_copy(update={"line_items": [item]}),
            "evidence": [
                ev
                for ev in s.envelope.evidence
                if not ev.field.endswith((".quantity", ".unit_price"))
            ],
        }
    )
    report = validate_document(envelope, s.source, registry, reference_date=REFERENCE_DATE)
    assert any(c.code == "unresolved_monetary_row" and c.field == "quantity" for c in report.checks)
    assert any(
        c.code == "unresolved_monetary_row" and c.field == "unit_price" for c in report.checks
    )
    assert not report.passes_local_checks


def test_source_attempt_is_not_interchangeable(registry):
    s = base_case()
    report = validate_document(
        s.envelope, OCRSource(2, s.source.lines), registry, reference_date=REFERENCE_DATE
    )
    assert not report.passes_local_checks
    assert any(c.code == "wrong_ocr_attempt" for c in report.checks)


def test_standalone_label_requires_immediate_value_row(registry):
    s = base_case()
    old_id, old_line = s.source.lines[-1]
    label, value_line = old_line.split(": ", 1)
    old_ev = next(e for e in s.envelope.evidence if e.field == "total")
    new_value = old_ev.value.model_copy(
        update={"line_id": "value", "start": len("PKR "), "end": len(value_line)}
    )
    ev = old_ev.model_copy(update={"value": new_value})
    envelope = s.envelope.model_copy(
        update={"evidence": [e if e.field != "total" else ev for e in s.envelope.evidence]}
    )
    lines = (*s.source.lines[:-1], (old_id, label), ("value", value_line))
    assert validate_document(
        envelope, OCRSource(1, lines), registry, reference_date=REFERENCE_DATE
    ).passes_local_checks
    nonadjacent = (*lines[:-1], ("intervening", "Change"), lines[-1])
    assert not validate_document(
        envelope, OCRSource(1, nonadjacent), registry, reference_date=REFERENCE_DATE
    ).passes_local_checks


def test_extra_printed_line_amount_blocks_incomplete_candidate(registry):
    s = base_case(extra=("Line total: PKR 8.00",))
    report = validate_document(s.envelope, s.source, registry, reference_date=REFERENCE_DATE)
    assert any(c.code == "unresolved_monetary_row" for c in report.checks)
    assert not report.passes_local_checks


def test_independent_pass_agreement_is_a_separate_check():
    s = base_case()
    a = s.envelope.model_copy(update={"provenance": "llm_pass_1"})
    b = s.envelope.model_copy(update={"provenance": "llm_pass_2"})
    assert compare_candidates(a, b).passes_local_checks
    assert not compare_candidates(a, a).passes_local_checks
    different = base_case(total="23.00").envelope.model_copy(update={"provenance": "llm_pass_2"})
    report = compare_candidates(a, different)
    assert not report.passes_local_checks
    assert any(c.field == "total" and c.status == "fail" for c in report.checks)


def test_iso_pin_fails_closed_on_modified_file(tmp_path):
    import json

    from app.core.currency import SOURCE_URL

    raw = b'<ISO_4217 Pblshd="2026-01-01"><CcyTbl><CcyNtry><Ccy>PKR</Ccy><CcyNm>Rupee</CcyNm><CcyMnrUnts>2</CcyMnrUnts></CcyNtry></CcyTbl></ISO_4217>'
    registry = CurrencyRegistry.from_xml(raw)
    xml = tmp_path / "list-one.xml"
    xml.write_bytes(raw)
    pin = tmp_path / "pin.json"
    pin.write_text(
        json.dumps(
            dict(
                source_url=SOURCE_URL,
                publication_date=registry.publication_date,
                sha256=registry.sha256,
            )
        )
    )
    assert CurrencyRegistry.load_verified(xml, pin).minor_units("PKR") == 2
    xml.write_bytes(raw.replace(b"2</CcyMnrUnts>", b"3</CcyMnrUnts>"))
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        CurrencyRegistry.load_verified(xml, pin)


def test_receipt_json_uses_decimal_strings_and_rejects_extra_fields():
    s = base_case()
    payload = s.envelope.model_dump(mode="json")
    assert payload["document"]["total"] == "22.00"
    assert payload["document"]["vendor_address"] is None
    assert payload["document"]["document_date"] == "2026-01-12"
    payload["document"]["total"] = True
    with pytest.raises(ValidationError):
        type(s.envelope).model_validate(payload)
