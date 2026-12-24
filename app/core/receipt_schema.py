"""Stable typed extraction contract; OCR/LLM output is untrusted input."""

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def _decimal(value):
    # JSON money is a decimal string, never binary floating point or a boolean.
    if isinstance(value, Decimal):
        result = value
    elif type(value) is int or isinstance(value, str):
        literal = str(value)
        if not re.fullmatch(r"[0-9]{1,18}(?:\.[0-9]{1,6})?", literal):
            raise ValueError("Expected a nonnegative canonical decimal")
        result = Decimal(literal)
    else:
        raise ValueError("Expected decimal string or integer; floats are unsafe")
    if (
        not result.is_finite()
        or result < 0
        or result.adjusted() > 17
        or result.as_tuple().exponent < -6
    ):
        raise ValueError("Amount outside finite nonnegative decimal bounds")
    return result


def _date(value):
    if isinstance(value, datetime):
        raise ValueError("Date must not include time")
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return date.fromisoformat(value)
    raise ValueError("Expected an ISO date or null")


Money = Annotated[Decimal, BeforeValidator(_decimal)]
DocumentDate = Annotated[date, BeforeValidator(_date)]
NonemptyText = Annotated[str, Field(strict=True, min_length=1, max_length=400)]
CurrencyCode = Annotated[str, Field(strict=True, pattern=r"^[A-Z]{3}$")]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class MonetaryAdjustment(Contract):
    status: Literal["not_observed", "explicit_zero", "present", "uncertain"]
    amount: Money | None
    scope: Literal["line", "document", "both", "unknown"] | None
    tax_treatment: Literal["pre_tax", "post_tax", "included", "unknown"] | None

    @model_validator(mode="after")
    def consistent_state(self):
        if self.status == "not_observed" and (
            self.amount is not None or self.scope is not None or self.tax_treatment is not None
        ):
            raise ValueError("Not observed is absence, not zero or a claimed scope")
        if self.status == "explicit_zero" and self.amount != 0:
            raise ValueError("Explicit zero requires zero amount")
        if self.status == "present" and self.amount == 0:
            raise ValueError("Present amount must be positive or unreadable (null)")
        return self


class LineItem(Contract):
    description: NonemptyText
    quantity: Money | None
    unit_price: Money | None
    amount: Money | None
    discount: MonetaryAdjustment


class ExtractedDocument(Contract):
    # Keys are required; null means unknown/absent, never silently defaulted.
    vendor_name: NonemptyText | None
    vendor_address: NonemptyText | None
    document_date: DocumentDate | None
    currency: CurrencyCode | None
    line_items: Annotated[list[LineItem], Field(max_length=200)]
    subtotal: Money | None
    tax: Money | None
    tax_inclusion: Literal["exclusive", "inclusive", "none", "uncertain"]
    discount: MonetaryAdjustment
    service_charge: MonetaryAdjustment
    tip: MonetaryAdjustment
    other_fee: MonetaryAdjustment
    total: Money | None


class EvidenceSpan(Contract):
    attempt: Annotated[int, Field(strict=True, ge=1, le=2)]
    page: Annotated[int, Field(strict=True, ge=1, le=1)]
    line_id: Annotated[str, Field(strict=True, min_length=1, max_length=80)]
    start: Annotated[int, Field(strict=True, ge=0, le=20000)]
    end: Annotated[int, Field(strict=True, gt=0, le=20000)]
    text: Annotated[str, Field(strict=True, min_length=1, max_length=400)]

    @model_validator(mode="after")
    def valid_span(self):
        if self.end - self.start != len(self.text):
            raise ValueError("Evidence offsets must match literal length")
        return self


FIELD_PATTERN = (
    r"^(?:vendor_name|vendor_address|document_date|currency|subtotal|tax|tax_inclusion|total|"
    r"(?:discount|service_charge|tip|other_fee)\.(?:amount|status)|"
    r"line_items\.[0-9]+\.(?:description|quantity|unit_price|amount|discount\.(?:amount|status)))$"
)


class FieldEvidence(Contract):
    field: Annotated[str, Field(strict=True, pattern=FIELD_PATTERN)]
    value: EvidenceSpan
    label: EvidenceSpan | None


class ExtractionEnvelope(Contract):
    provenance: Literal["rule_based", "llm_pass_1", "llm_pass_2", "repair", "human"]
    ocr_attempt: Annotated[int, Field(strict=True, ge=1, le=2)]
    document: ExtractedDocument
    evidence: Annotated[list[FieldEvidence], Field(max_length=1800)]
