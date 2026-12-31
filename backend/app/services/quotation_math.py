"""Exact quotation arithmetic. The server recalculates every total; figures sent by a browser are never trusted."""
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen"
).split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
SCALES = ((10**12, "trillion"), (10**9, "billion"), (10**6, "million"), (10**3, "thousand"))


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def compute(document: dict) -> dict:
    """Return the document with line amounts, section subtotals and totals filled in as exact strings."""
    subtotal = Decimal(0)
    sections = []
    for section in document["sections"]:
        section_total = Decimal(0)
        items = []
        for item in section["items"]:
            amount = money(Decimal(str(item["quantity"])) * Decimal(str(item["unit_price"])))
            section_total += amount
            items.append(
                {
                    **item,
                    "quantity": plain(item["quantity"]),
                    "unit_price": str(money(Decimal(str(item["unit_price"])))),
                    "amount": str(amount),
                }
            )
        subtotal += section_total
        if items:
            sections.append({"title": section["title"], "items": items, "subtotal": str(money(section_total))})

    value = Decimal(str(document["discount_value"]))
    discount = {"none": Decimal(0), "percent": money(subtotal * value / 100), "amount": money(value)}[
        document["discount_type"]
    ]
    if discount > subtotal:
        raise ValueError("The discount is larger than the subtotal")
    taxable = subtotal - discount
    vat = money(taxable * Decimal(str(document["vat_rate"])) / 100) if document["vat_enabled"] else Decimal(0)
    total = taxable + vat
    return {
        **document,
        "sections": sections,
        "discount_value": plain(document["discount_value"]),
        "vat_rate": plain(document["vat_rate"]),
        "totals": {
            "subtotal": str(money(subtotal)),
            "discount": str(discount),
            "taxable": str(money(taxable)),
            "vat": str(vat),
            "total": str(money(total)),
        },
        "total_kobo": int(money(total) * 100),
        "item_count": sum(len(s["items"]) for s in sections),
    }


def plain(value) -> str:
    number = Decimal(str(value)).normalize()
    return format(number.quantize(Decimal(1)) if number == number.to_integral() else number, "f")


def naira(value) -> str:
    return f"₦{Decimal(str(value)):,.2f}"


def _below_thousand(number: int) -> str:
    words = []
    if number >= 100:
        words.append(f"{ONES[number // 100]} hundred")
        number %= 100
        if number:
            words.append("and")
    if number >= 20:
        words.append(TENS[number // 10] + (f"-{ONES[number % 10]}" if number % 10 else ""))
    elif number:
        words.append(ONES[number])
    return " ".join(words)


def _number_words(number: int) -> str:
    if number == 0:
        return "zero"
    parts = []
    for size, name in SCALES:
        if number >= size:
            parts.append(f"{_below_thousand(number // size)} {name}")
            number %= size
    if number:
        parts.append(("and " if parts and number < 100 else "") + _below_thousand(number))
    return ", ".join(parts).replace(", and ", " and ")


def in_words(total) -> str:
    kobo_total = int(money(Decimal(str(total))) * 100)
    whole, kobo = divmod(kobo_total, 100)
    text = f"{_number_words(whole)} naira"
    if kobo:
        text += f", {_number_words(kobo)} kobo"
    return text[0].upper() + text[1:] + " only"
