"""Conservative context-aware field hints, not a universal semantic model."""

import re
import unicodedata

from app.core.currency import DateOrder, InterpretationError, NumberStyle

# Canonical schema stays stable; equivalent visible labels are contextual hints.
ALIASES = {
    "item_description": {
        "item",
        "product",
        "material",
        "description",
        "article",
        "artikel",
        "prodotto",
    },
    "vendor_name": {
        "vendor",
        "merchant",
        "seller",
        "store",
        "supplier",
        "shop",
        "vendeur",
        "haendler",
    },
    "vendor_address": {"address", "vendor address", "merchant address", "adresse", "indirizzo"},
    "document_date": {"date", "receipt date", "invoice date", "transaction date", "datum", "data"},
    "currency": {"currency", "currency code", "devise", "waehrung", "valuta"},
    "quantity": {"quantity", "qty", "menge", "quantite"},
    "unit_price": {"unit price", "price per unit", "each", "prix unitaire", "einzelpreis"},
    "line_amount": {"line total", "line amount", "item total", "extended price"},
    "subtotal": {
        "subtotal",
        "sub total",
        "net subtotal",
        "sous total",
        "zwischensumme",
        "imponibile",
    },
    "tax": {"tax", "vat", "gst", "sales tax", "tva", "iva", "mwst", "hst", "total tax"},
    "total": {"total", "grand total", "gross total", "total amount", "gesamtbetrag", "total ttc"},
    "settlement": {
        "amount due",
        "net payable",
        "balance due",
        "amount paid",
        "cash",
        "change",
        "payment",
        "total paid",
    },
    "discount": {"discount", "discount total", "rebate", "coupon", "remise", "rabatt", "sconto"},
    "service_charge": {"service charge", "service fee", "service"},
    "tip": {"tip", "gratuity", "pourboire", "trinkgeld"},
    "other_fee": {"fee", "other fee", "surcharge", "delivery fee", "shipping", "rounding"},
}


def normalized_label(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"\s*\(\s*[0-9]+(?:[.,][0-9]+)?\s*%\s*\)\s*$", "", value)
    value = re.sub(r"[_-]+", " ", value)
    return " ".join(value.strip(" :\t").split())


def classify_label(label: str) -> str | None:
    key = normalized_label(label)
    return next((field for field, values in ALIASES.items() if key in values), None)


def line_label(text: str) -> str | None:
    """Recognize a leading label only, not an arbitrary substring of a product name."""
    standalone = classify_label(text)
    if standalone:
        return standalone
    if ":" in text:
        return classify_label(text.split(":", 1)[0])
    # Whitespace-separated OCR rows, e.g. GRAND TOTAL PKR 123.45.
    match = re.match(r"^(.*?)(?:\s+[A-Z]{3})?\s+[$€£¥]?[0-9]", text.strip())
    return classify_label(match[1]) if match else None


ADJUSTMENTS = ("discount", "service_charge", "tip", "other_fee")
_SIGNALS = {
    "discount": r"\b(discounts?|rebates?|coupons?|remise|rabatt|sconto|promo(?:tion)?)\b",
    "service_charge": r"\b(service\s*(?:charge|fee)|service_charge)\b",
    "tip": r"\b(tip|gratuity|pourboire|trinkgeld)\b",
    "other_fee": r"\b(fees?|surcharge|rounding|shipping|delivery\s+charge)\b",
}


def adjustment_signals(lines: list[str]) -> set[str]:
    text = "\n".join(lines).casefold()
    return {field for field, pattern in _SIGNALS.items() if re.search(pattern, text)}


def tax_status(text: str) -> str | None:
    text = normalized_label(text)
    if re.match(r"^total ttc\b", text):
        return "inclusive"
    if re.search(r"\b(?:tax|vat|gst)\b.{0,25}\bnot\b", text):
        return "uncertain"
    if re.search(
        r"\b(?:tax|vat|gst|tva|iva)\b.{0,30}\b(?:included|inclusive|incl)\b", text
    ) or re.search(r"\b(?:included|inclusive|incl)\b.{0,30}\b(?:tax|vat|gst)\b", text):
        return "inclusive"
    if re.search(r"\b(?:tax|vat|gst)\b.{0,30}\b(?:exclusive|excluded|extra)\b", text):
        return "exclusive"
    if re.fullmatch(r"(?:no tax|tax exempt|no vat|no gst)", text):
        return "none"
    return None


def printed_conventions(lines: list[str]) -> tuple[NumberStyle | None, DateOrder | None]:
    """Only explicit format hints in actual OCR text, never reference locale or guessed totals."""
    styles: set[NumberStyle] = set()
    dates: set[DateOrder] = set()
    for line in lines:
        low = line.casefold().strip()
        if re.search(r"\bdecimal\s+comma\b", low):
            styles.add("comma_decimal")
        if re.search(r"\bdecimal\s+dot\b|\bcomma\s+grouping\b|\bapostrophe\s+grouping\b", low):
            styles.add("dot_decimal")
        match = re.match(r"locale:\s*([a-z]{2})[-_]([a-z]{2})(?:\b|$)", low)
        if match:
            locale = match[1] + "-" + match[2]
            if locale in {"de-de", "fr-fr", "it-it", "id-id", "fr-tn", "fr-ca"}:
                styles.add("comma_decimal")
            if locale in {"en-us", "en-gb", "en-pk", "en-ca", "de-ch", "ja-jp", "en-kw", "en-au"}:
                styles.add("dot_decimal")
            if locale == "en-us":
                dates.add("mdy")
            if locale in {
                "en-gb",
                "en-pk",
                "de-de",
                "fr-fr",
                "it-it",
                "id-id",
                "fr-tn",
                "de-ch",
                "en-au",
            }:
                dates.add("dmy")
        if re.search(r"\bdd[/.-]mm[/.-]yyyy\b", low):
            dates.add("dmy")
        if re.search(r"\bmm[/.-]dd[/.-]yyyy\b", low):
            dates.add("mdy")
    if len(styles) > 1 or len(dates) > 1:
        raise InterpretationError("ambiguous_locale")
    return next(iter(styles), None), next(iter(dates), None)
