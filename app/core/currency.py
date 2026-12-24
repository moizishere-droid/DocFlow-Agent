"""Reference-backed currency metadata and conservative interpretations of printed literals."""

import hashlib
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

NumberStyle = Literal["dot_decimal", "comma_decimal"]
DateOrder = Literal["dmy", "mdy"]
SOURCE_URL = "https://www.six-group.com/dam/download/financial-information/data-center/iso-currrency/lists/list-one.xml"
ROOT = Path(__file__).resolve().parents[2]
PIN_PATH = Path(__file__).with_name("currency_reference.json")


class InterpretationError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class CurrencyRegistry:
    publication_date: str
    sha256: str
    codes: dict[str, int | None]

    @classmethod
    def from_xml(cls, raw: bytes) -> "CurrencyRegistry":
        if len(raw) > 2_000_000 or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
            raise ValueError("Unsafe or oversized currency XML")
        xml = ET.fromstring(raw)
        published = xml.attrib.get("Pblshd", "")
        date.fromisoformat(published)
        if xml.tag != "ISO_4217":
            raise ValueError("Unexpected currency reference format")
        codes: dict[str, int | None] = {}
        for row in xml.findall("./CcyTbl/CcyNtry"):
            code = (row.findtext("Ccy") or "").strip()
            if not code:
                continue
            if not re.fullmatch(r"[A-Z]{3}", code):
                raise ValueError("Invalid ISO code in reference")
            precision = (row.findtext("CcyMnrUnts") or "").strip()
            name = row.find("CcyNm")
            fund = name is not None and name.attrib.get("IsFund", "").lower() == "true"
            value = int(precision) if not fund and precision in {"0", "1", "2", "3", "4"} else None
            if code in codes and codes[code] != value:
                raise ValueError(f"Conflicting currency reference entries: {code}")
            codes[code] = value
        if not codes:
            raise ValueError("Empty currency reference")
        return cls(published, hashlib.sha256(raw).hexdigest(), codes)

    @classmethod
    def load_verified(cls, xml_path: Path, pin_path: Path = PIN_PATH) -> "CurrencyRegistry":
        pin = json.loads(pin_path.read_text(encoding="utf-8"))
        if pin.get("source_url") != SOURCE_URL:
            raise ValueError("Unexpected currency reference source")
        raw = xml_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin["sha256"]:
            raise ValueError("Currency reference fingerprint mismatch")
        registry = cls.from_xml(raw)
        if registry.publication_date != pin["publication_date"]:
            raise ValueError("Currency reference publication date mismatch")
        return registry

    def minor_units(self, code: str) -> int:
        if code not in self.codes:
            raise InterpretationError("unknown_currency")
        units = self.codes[code]
        if units is None:
            raise InterpretationError("unsupported_currency")
        return units


def load_pinned_registry() -> CurrencyRegistry:
    """No fabricated fallback, implicit network request or stale-code guessing."""
    return CurrencyRegistry.load_verified(ROOT / "data/reference/list-one.xml")


def normalize_literal(raw: str) -> str:
    return unicodedata.normalize("NFKC", raw).replace("\u2019", "'").strip()


def _number_candidates(raw: str, style: NumberStyle | None) -> set[Decimal]:
    raw = normalize_literal(raw)
    if len(raw) > 40 or not re.fullmatch(r"[0-9][0-9., ']*", raw):
        raise InterpretationError("invalid_amount")
    styles = (style,) if style else ("dot_decimal", "comma_decimal")
    values = set()
    for convention in styles:
        decimal = "." if convention == "dot_decimal" else ","
        other = "," if decimal == "." else "."
        integer, sep, fraction = raw.partition(decimal)
        if sep and (not fraction or not re.fullmatch(r"[0-9]+", fraction)):
            continue
        if re.fullmatch(r"[0-9]+", integer):
            digits = integer
        else:
            digits = None
            for group in (other, " ", "'"):
                if re.fullmatch(r"[0-9]{1,3}(?:" + re.escape(group) + r"[0-9]{3})+", integer):
                    digits = integer.replace(group, "")
                    break
            if digits is None:
                continue
        values.add(Decimal(digits + ("." + fraction if sep else "")))
    return values


def parse_amount(raw: str, minor_units: int, style: NumberStyle | None = None) -> Decimal:
    candidates = _number_candidates(raw, style)
    if not candidates:
        raise InterpretationError("invalid_amount")
    # Resolve ambiguity before precision; do not choose a reading just because it fits the currency.
    if len(candidates) != 1:
        raise InterpretationError("ambiguous_amount")
    amount = candidates.pop()
    if amount.adjusted() > 17 or -amount.as_tuple().exponent > minor_units:
        raise InterpretationError("invalid_precision")
    return amount


def parse_date(raw: str, order: DateOrder | None = None) -> date:
    raw = normalize_literal(raw)
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
        try:
            return date.fromisoformat(raw)
        except ValueError as exc:
            raise InterpretationError("invalid_date") from exc
    match = re.fullmatch(r"([0-9]{1,2})([/.-])([0-9]{1,2})\2([0-9]{4})", raw)
    if not match:
        raise InterpretationError("invalid_date")
    a, b, year = map(int, (match[1], match[3], match[4]))
    candidates = set()
    for convention in (order,) if order else ("dmy", "mdy"):
        try:
            candidates.add(date(year, b, a) if convention == "dmy" else date(year, a, b))
        except ValueError:
            pass
    if len(candidates) != 1:
        raise InterpretationError("ambiguous_date" if candidates else "invalid_date")
    return candidates.pop()
