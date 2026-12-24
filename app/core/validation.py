"""Evidence-first local checks. A successful report is not an approval decision."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import Literal

from app.core.currency import CurrencyRegistry, InterpretationError, parse_amount, parse_date
from app.core.field_mapping import (
    ADJUSTMENTS,
    adjustment_signals,
    classify_label,
    line_label,
    printed_conventions,
    tax_status,
)
from app.core.ocr import OCRResult
from app.core.receipt_schema import (
    Contract,
    EvidenceSpan,
    ExtractionEnvelope,
    FieldEvidence,
)

Status = Literal["pass", "fail", "indeterminate"]


class Check(Contract):
    code: str
    field: str
    status: Status
    difference: Decimal | None = None


class ValidationReport(Contract):
    checks: list[Check]

    @property
    def passes_local_checks(self) -> bool:
        return bool(self.checks) and all(c.status == "pass" for c in self.checks)


@dataclass(frozen=True)
class OCRSource:
    attempt: int
    lines: tuple[tuple[str, str], ...]

    @classmethod
    def from_result(cls, result: OCRResult, attempt: int) -> "OCRSource":
        return cls(attempt, tuple((line.id, line.text) for line in result.lines))

    def __post_init__(self):
        if self.attempt not in (1, 2) or len({i for i, _ in self.lines}) != len(self.lines):
            raise ValueError("Invalid trusted OCR attempt or duplicate line IDs")

    def exact(self, span: EvidenceSpan) -> bool:
        line = dict(self.lines).get(span.line_id)
        return (
            span.attempt == self.attempt
            and span.page == 1
            and line is not None
            and span.end <= len(line)
            and line[span.start : span.end] == span.text
        )


def _role(field: str) -> str:
    if field.startswith("line_items."):
        name = field.split(".", 2)[2]
        return {"description": "item_description", "amount": "line_amount"}.get(
            name, name.split(".")[0]
        )
    return field.split(".")[0]


def _numeric_boundary(line: str, span: EvidenceSpan) -> bool:
    left, right = line[: span.start], line[span.end :]
    # A substring of a larger amount, signed value, exponent or grouping is not evidence.
    if left and re.search(r"[0-9.,+'-]\s*$", left):
        return False
    if right and (re.match(r"\s*[0-9.,'%]", right) or re.match(r"[eE][+-]?[0-9]", right)):
        return False
    if left.endswith("(") and right.startswith(")"):
        return False
    return True


def _label_matches(
    ev: FieldEvidence, line: str, role: str, currency: str | None, lines: dict[str, str]
) -> bool:
    label = ev.label
    if label is None or classify_label(label.text) != role:
        return False
    allowed = ("", currency, "€" if currency == "EUR" else None)
    if label.line_id == ev.value.line_id:
        if label.end > ev.value.start or line[: label.start].strip():
            return False
        middle = line[label.end : ev.value.start].strip().lstrip(":").strip()
    else:
        # Only an entire standalone label immediately followed by its value row.
        ids = list(lines)
        if ids.index(ev.value.line_id) != ids.index(label.line_id) + 1:
            return False
        if (
            lines[label.line_id].strip().rstrip(":").strip()
            != label.text.strip().rstrip(":").strip()
        ):
            return False
        middle = line[: ev.value.start].strip()
    return middle in allowed and line[ev.value.end :].strip() in allowed


def currency_conflicts(lines: list[str], claimed: str | None, registry: CurrencyRegistry) -> bool:
    found = set()
    for index, line in enumerate(lines):
        if line_label(line) == "currency":
            tail = line.split(":", 1)[-1]
            found.update(re.findall(r"(?<![A-Z])[A-Z]{3}(?![A-Z])", tail))
            if classify_label(line) == "currency" and index + 1 < len(lines):
                found.update(re.findall(r"(?<![A-Z])[A-Z]{3}(?![A-Z])", lines[index + 1]))
        # Only codes adjacent to actual numeric content or an explicit currency header.
        found.update(re.findall(r"\b([A-Z]{3})\s+[0-9]", line))
        found.update(re.findall(r"[0-9]\s+([A-Z]{3})\b", line))
        if "€" in line:
            found.add("EUR")
    # Avoid treating tax/quantity/date labels as currency codes next to numbers.
    found = {
        c for c in found if c in registry.codes or c not in {"VAT", "GST", "QTY", "TAX", "NET"}
    }
    return bool(found - {claimed})


def validate_document(
    envelope: ExtractionEnvelope,
    source: OCRSource,
    registry: CurrencyRegistry,
    *,
    reference_date: date,
    earliest_date: date = date(1900, 1, 1),
) -> ValidationReport:
    """Validate one independently extracted candidate using only its retained OCR attempt.

    Vendor lookup, business duplicates, cross-pass agreement, job recovery and authorization
    remain separate downstream requirements. Never fix a value to satisfy totals.
    """
    doc = envelope.document
    checks: list[Check] = []

    def add(code: str, field: str, status: Status, difference=None):
        checks.append(Check(code=code, field=field, status=status, difference=difference))

    lines = dict(source.lines)
    texts = list(lines.values())
    if envelope.ocr_attempt != source.attempt:
        add("wrong_ocr_attempt", "document", "fail")
    try:
        number_style, date_order = printed_conventions(texts)
    except InterpretationError as exc:
        number_style, date_order = None, None
        add(exc.code, "document", "indeterminate")

    units = None
    if doc.currency is None:
        add("missing_currency", "currency", "indeterminate")
    else:
        try:
            units = registry.minor_units(doc.currency)
            add("currency_reference", "currency", "pass")
        except InterpretationError as exc:
            add(exc.code, "currency", "indeterminate")
    if currency_conflicts(texts, doc.currency, registry):
        add("mixed_or_unknown_currency", "currency", "indeterminate")

    claims = {
        "vendor_name": doc.vendor_name,
        "vendor_address": doc.vendor_address,
        "document_date": doc.document_date,
        "currency": doc.currency,
        "subtotal": doc.subtotal,
        "tax": doc.tax,
        "total": doc.total,
        "tax_inclusion": doc.tax_inclusion if doc.tax_inclusion != "uncertain" else None,
    }
    required = {
        "vendor_name",
        "document_date",
        "currency",
        "subtotal",
        "tax",
        "total",
        "tax_inclusion",
    }
    adjustments = {name: getattr(doc, name) for name in ADJUSTMENTS}
    if not doc.line_items:
        add("missing_line_items", "line_items", "indeterminate")
    for index, item in enumerate(doc.line_items):
        prefix = f"line_items.{index}."
        for field in ("description", "quantity", "unit_price", "amount"):
            claims[prefix + field] = getattr(item, field)
        required.update({prefix + "description", prefix + "amount"})
        adjustments[prefix + "discount"] = item.discount
    for field, adjustment in adjustments.items():
        claims[field + ".amount"] = adjustment.amount
        claims[field + ".status"] = (
            adjustment.status
            if adjustment.status == "present" and adjustment.amount is None
            else None
        )
        if adjustment.status in {"present", "uncertain"}:
            add("unsupported_adjustment", field, "indeterminate")
        if adjustment.status == "explicit_zero":
            required.add(field + ".amount")

    evidence: dict[str, FieldEvidence] = {}
    for ev in envelope.evidence:
        if ev.field not in claims or claims[ev.field] is None or ev.field in evidence:
            add("unexpected_or_duplicate_evidence", ev.field, "fail")
        else:
            evidence[ev.field] = ev

    used_amounts = set()
    checked = set()
    for field, value in claims.items():
        if value is None:
            if field in required:
                add("missing_required_field", field, "indeterminate")
            continue
        ev = evidence.get(field)
        if ev is None:
            add("missing_evidence", field, "indeterminate")
            continue
        if not source.exact(ev.value) or (ev.label is not None and not source.exact(ev.label)):
            add("invalid_source_span", field, "fail")
            continue
        text = ev.value.text
        line = lines[ev.value.line_id]
        role = _role(field)
        try:
            if isinstance(value, Decimal):
                key = (ev.value.line_id, ev.value.start, ev.value.end)
                if any(k[0] == key[0] and k[1] < key[2] and key[1] < k[2] for k in used_amounts):
                    raise InterpretationError("reused_amount_evidence")
                used_amounts.add(key)
                if (
                    field == "tax"
                    and value == 0
                    and tax_status(text) == "none"
                    and text.strip() == line.strip()
                ):
                    pass  # explicit no-tax statement is evidence of zero, not absence.
                else:
                    if not _numeric_boundary(line, ev.value):
                        raise InterpretationError("partial_amount_evidence")
                    if role == "quantity":
                        if value <= 0:
                            raise InterpretationError("invalid_quantity")
                        precision = 6
                    elif units is None:
                        raise InterpretationError("unresolved_currency")
                    else:
                        precision = units
                    if parse_amount(text, precision, number_style) != value:
                        raise InterpretationError("unsupported_value")
                    if not _label_matches(ev, line, role, doc.currency, lines):
                        raise InterpretationError("ambiguous_field_context")
            elif field == "currency":
                if text.strip() != value and not (text == "€" and value == "EUR"):
                    raise InterpretationError("unsupported_currency_evidence")
                if re.search(r"[A-Za-z]$", line[: ev.value.start]) or re.match(
                    r"[A-Za-z]", line[ev.value.end :]
                ):
                    raise InterpretationError("partial_currency_evidence")
                if (
                    line_label(line) != "currency"
                    and not re.search(r"[0-9]", line)
                    and not _label_matches(ev, line, "currency", None, lines)
                ):
                    raise InterpretationError("ambiguous_currency_context")
            elif field == "document_date":
                if parse_date(text, date_order) != value:
                    raise InterpretationError("unsupported_value")
                if not _label_matches(ev, line, "document_date", None, lines):
                    raise InterpretationError("ambiguous_date_context")
            elif field == "tax_inclusion":
                if tax_status(text) != value or text.strip() != line.strip():
                    raise InterpretationError("unsupported_tax_evidence")
            elif field.endswith(".status"):
                if role not in adjustment_signals([text]):
                    raise InterpretationError("unsupported_adjustment_evidence")
            else:
                if " ".join(text.casefold().split()) != " ".join(str(value).casefold().split()):
                    raise InterpretationError("unsupported_value")
                if not text.strip():
                    raise InterpretationError("empty_evidence")
                if (
                    field in {"vendor_name", "vendor_address"}
                    and text.strip() != line.strip()
                    and not _label_matches(ev, line, role, None, lines)
                ):
                    raise InterpretationError("ambiguous_field_context")
                if role == "item_description" and not _label_matches(ev, line, role, None, lines):
                    # Explicit quantity × description row (no fuzzy substring match).
                    prefix = line[: ev.value.start]
                    suffix = line[ev.value.end :]
                    if not re.fullmatch(
                        r"\s*[0-9]+(?:[.,][0-9]+)?\s*[xX×]\s+", prefix
                    ) or not re.fullmatch(r"(?:\s+(?:[A-Z]{3}\s+)?[0-9][0-9., ']*\s*)?", suffix):
                        raise InterpretationError("ambiguous_item_context")
            checked.add(field)
            add("evidence_verified", field, "pass")
        except InterpretationError as exc:
            status = "indeterminate" if exc.code.startswith(("ambiguous", "unresolved")) else "fail"
            add(exc.code, field, status)

    # Distinct source rows per line item, and explicit nearby labeled numerical rows
    # before another item or a summary row. Complex tables remain review-only.
    item_rows = set()
    order = {line_id: index for index, line_id in enumerate(lines)}
    descriptions = {
        ev.value.line_id
        for key, ev in evidence.items()
        if key.endswith(".description") and key in checked
    }

    def belongs(row: str, target: str) -> bool:
        start, end = order[row], order[target]
        if not 0 <= end - start <= 4:
            return False
        return not any(
            start < order[line_id] < end
            and (
                line_id in descriptions
                or line_label(text) in {"subtotal", "tax", "total", "settlement"}
                or re.match(r"\s*[0-9]+\s*[xX×]\s+", text)
            )
            for line_id, text in lines.items()
        )

    for index, _ in enumerate(doc.line_items):
        prefix = f"line_items.{index}."
        desc = evidence.get(prefix + "description")
        amt = evidence.get(prefix + "amount")
        if desc and amt and prefix + "description" in checked and prefix + "amount" in checked:
            row = desc.value.line_id
            if row in item_rows or not belongs(row, amt.value.line_id):
                add("ambiguous_item_association", prefix + "amount", "indeterminate")
            item_rows.add(row)
            for key in ("quantity", "unit_price"):
                other = evidence.get(prefix + key)
                if other and prefix + key in checked and not belongs(row, other.value.line_id):
                    add("ambiguous_item_association", prefix + key, "indeterminate")

    # Independently scan OCR for suppressed adjustments, competing totals and tax treatments.
    for i, text in lines.items():
        role = line_label(text)
        signals = adjustment_signals([text])
        if role in ADJUSTMENTS:
            signals.add(role)
        for signal in signals:
            covered = any(
                field.endswith(signal + ".amount")
                and (ev.value.line_id == i or (ev.label is not None and ev.label.line_id == i))
                and field in checked
                for field, ev in evidence.items()
            )
            if not covered:
                add("unresolved_adjustment_indicator", signal, "indeterminate")
        if role in {"total", "settlement"}:
            total_evidence = evidence.get("total")
            if total_evidence is None or (
                total_evidence.value.line_id != i
                and (total_evidence.label is None or total_evidence.label.line_id != i)
            ):
                add("competing_total_or_settlement", "total", "indeterminate")
        if role in {"subtotal", "tax", "line_amount", "quantity", "unit_price", "item_description"}:
            if not any(
                _role(field) == role
                and (ev.value.line_id == i or (ev.label is not None and ev.label.line_id == i))
                and field in checked
                for field, ev in evidence.items()
            ):
                add("unresolved_monetary_row", role, "indeterminate")
        found_tax = tax_status(text)
        if found_tax and found_tax != doc.tax_inclusion:
            add("conflicting_tax_treatment", "tax_inclusion", "indeterminate")

    if doc.tax_inclusion in {"inclusive", "uncertain"}:
        add("unsupported_tax_treatment", "tax_inclusion", "indeterminate")
    if doc.tax_inclusion == "none" and doc.tax != 0:
        add("conflicting_tax_amount", "tax", "fail")
    if doc.document_date is None:
        add("date_missing", "document_date", "indeterminate")
    else:
        add(
            "date_plausibility",
            "document_date",
            "pass" if earliest_date <= doc.document_date <= reference_date else "fail",
        )

    # Arithmetic is diagnostic only; exact sum checks with no permissive rounding tolerance.
    supported = doc.tax_inclusion in {"exclusive", "none"} and all(
        a.status in {"not_observed", "explicit_zero"} for a in adjustments.values()
    )
    if not supported or units is None:
        add("arithmetic_unsupported", "total", "indeterminate")
    elif (
        doc.subtotal is None
        or doc.tax is None
        or doc.total is None
        or not doc.line_items
        or any(i.amount is None for i in doc.line_items)
    ):
        add("arithmetic_missing", "total", "indeterminate")
    else:
        with localcontext() as ctx:
            ctx.prec = 60
            line_difference = sum((i.amount for i in doc.line_items), Decimal(0)) - doc.subtotal
            total_difference = doc.subtotal + doc.tax - doc.total
            add("line_sum", "subtotal", "pass" if line_difference == 0 else "fail", line_difference)
            add("total_sum", "total", "pass" if total_difference == 0 else "fail", total_difference)
            for index, item in enumerate(doc.line_items):
                if item.quantity is not None and item.unit_price is not None:
                    computed = (item.quantity * item.unit_price).quantize(
                        Decimal(1).scaleb(-units), rounding=ROUND_HALF_UP
                    )
                    diff = computed - item.amount
                    add(
                        "quantity_times_unit_price",
                        f"line_items.{index}.amount",
                        "pass" if diff == 0 else "fail",
                        diff,
                    )
    return ValidationReport(checks=checks)


def compare_candidates(
    first: ExtractionEnvelope, independent: ExtractionEnvelope
) -> ValidationReport:
    """Required normalized agreement. Never substitutes for source or policy checks."""
    a, b = first.document, independent.document
    checks = []
    if (
        first is independent
        or first.provenance not in {"llm_pass_1", "repair"}
        or independent.provenance != "llm_pass_2"
    ):
        checks.append(
            Check(code="independent_provenance_required", field="document", status="indeterminate")
        )
    for field in ("vendor_name", "document_date", "currency", "total", "tax_inclusion"):
        left, right = getattr(a, field), getattr(b, field)
        if field == "vendor_name":
            left = " ".join(left.casefold().split()) if left else None
            right = " ".join(right.casefold().split()) if right else None
        status = (
            "indeterminate"
            if left is None or right is None or "uncertain" in (left, right)
            else "pass"
            if left == right
            else "fail"
        )
        checks.append(Check(code="independent_agreement", field=field, status=status))
    for field in ADJUSTMENTS:
        left, right = getattr(a, field), getattr(b, field)
        status = (
            "indeterminate"
            if "uncertain" in (left.status, right.status)
            else "pass"
            if left == right
            else "fail"
        )
        checks.append(Check(code="independent_agreement", field=field, status=status))
    # Without a confidently aligned item list, do not claim line-discount agreement.
    equal = len(a.line_items) == len(b.line_items) and all(
        x.description.casefold().strip() == y.description.casefold().strip()
        and x.discount == y.discount
        for x, y in zip(a.line_items, b.line_items)
    )
    checks.append(
        Check(
            code="independent_agreement",
            field="line_discounts",
            status="pass" if equal and a.line_items else "indeterminate",
        )
    )
    return ValidationReport(checks=checks)
