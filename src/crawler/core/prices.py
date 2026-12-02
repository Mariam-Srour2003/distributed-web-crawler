"""Reading a price as a site wrote it, and making prices comparable.

The original amount, currency and period are always kept. A monthly
price is derived only when the period is known. Amounts in different
currencies are never mixed, and nothing is converted (data model,
section 5).
"""

import re
from dataclasses import dataclass

# Arabic-Indic digits, and the Arabic thousands and decimal separators.
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٬٫", "01234567890123456789,.")

_CURRENCIES = [
    ("USD", re.compile(r"US\s?\$|USD|\$|دولار", re.IGNORECASE)),
    ("LBP", re.compile(r"LBP|L\.\s?L\.?|\bLL\b|ل\.\s?ل\.?|ليرة", re.IGNORECASE)),
    ("EUR", re.compile(r"EUR|€", re.IGNORECASE)),
]
# Any other currency, so that a rejected price can say which one it was:
# a symbol, or a three-letter code next to the amount ("AED 60,000").
_OTHER_SYMBOLS = {"£": "GBP", "¥": "JPY", "₺": "TRY", "درهم": "AED", "ريال": "SAR"}
_OTHER_CODE = re.compile(r"(?<![A-Za-z])([A-Z]{3})\s?\d|\d\s?([A-Z]{3})(?![A-Za-z])")
_AMOUNT = re.compile(r"\d[\d,.\s]*\d|\d")


def _other_currency(text: str) -> str | None:
    for symbol, code in _OTHER_SYMBOLS.items():
        if symbol in text:
            return code
    match = _OTHER_CODE.search(text)
    return (match.group(1) or match.group(2)) if match else None


_PERIODS = [
    ("month", re.compile(r"month|/\s?mo\b|\bpcm\b|شهري", re.IGNORECASE)),
    ("year", re.compile(r"year|annual|/\s?yr\b|سنوي", re.IGNORECASE)),
    ("week", re.compile(r"week|أسبوع", re.IGNORECASE)),
    ("day", re.compile(r"\bday\b|daily|night|يوم", re.IGNORECASE)),
]
# A period written in the listing's own text, close to how prices are stated.
_PERIOD_IN_TEXT = [
    ("year", re.compile(r"per\s+year|/\s?year|yearly|annually|per\s+annum|سنوي", re.IGNORECASE)),
    ("month", re.compile(r"per\s+month|/\s?month|monthly|شهري", re.IGNORECASE)),
]


@dataclass(frozen=True)
class PriceText:
    """A price exactly as a page states it."""

    amount: float | None
    currency: str | None
    period: str | None

    @property
    def has_amount(self) -> bool:
        return self.amount is not None


def parse_price(text: str | None) -> PriceText:
    """Read amount, currency and period from a price label.

    "US$12,000 / Yearly" -> 12000, USD, year
    "$1,700 / month"     -> 1700, USD, month
    "USD 2,500"          -> 2500, USD, no period
    "AED 60,000"         -> 60000, AED, no period (rejected later: not a rent in Lebanon)
    "Price on request"   -> nothing
    """
    if not text:
        return PriceText(None, None, None)
    western = text.translate(_DIGITS)

    currency = next((code for code, pattern in _CURRENCIES if pattern.search(western)), None)
    currency = currency or _other_currency(western)
    period = next((name for name, pattern in _PERIODS if pattern.search(western)), None)

    amount = None
    match = _AMOUNT.search(western)
    if match:
        digits = re.sub(r"[,\s]", "", match.group())
        # "12.000" with a dot as thousands separator, but "12.5" is a decimal.
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", digits):
            digits = digits.replace(".", "")
        try:
            amount = float(digits)
        except ValueError:
            amount = None
    if amount is not None and amount <= 0:
        amount = None
    return PriceText(amount, currency if amount is not None else None, period)


_NUMBER_IN_TEXT = re.compile(r"\d[\d,.]*\d|\d")
_NEAR = 60  # characters around a period word, on the same line


def _numbers(text: str) -> list[tuple[int, int, float]]:
    """The numbers of a text, with where each one starts and ends."""
    found = []
    for match in _NUMBER_IN_TEXT.finditer(text.translate(_DIGITS)):
        # "30,000" and "30.000" are thirty thousand; "2.5" is two and a half.
        digits = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", match.group()).replace(",", ".")
        try:
            found.append((match.start(), match.end(), float(digits)))
        except ValueError:
            continue
    return found


def period_in_text(amount: float, text: str) -> str | None:
    """The period the listing's own text states for this price, if it does.

    A period word alone proves nothing: a description may say "yearly
    rent: 30,000 $" under a price label of 2,500. The word counts only
    next to an amount that agrees with the price:

    - the same amount: that period;
    - twelve times the price, called yearly: the price is monthly;
    - a twelfth of the price, called monthly: the price is yearly.

    When several statements agree with the price, the one whose period
    word is closest to its amount wins: in "$2,000/month for the first
    year, then 2,000 more yearly" the price is monthly.
    """
    best: tuple[int, str] | None = None
    for name, pattern in _PERIOD_IN_TEXT:
        for match in pattern.finditer(text):
            start = max(text.rfind("\n", 0, match.start()) + 1, match.start() - _NEAR)
            line_end = text.find("\n", match.end())
            end = min(len(text) if line_end == -1 else line_end, match.end() + _NEAR)
            for number_start, number_end, number in _numbers(text[start:end]):
                if _same(number, amount):
                    period = name
                elif name == "year" and _same(number, amount * 12):
                    period = "month"
                elif name == "month" and _same(number * 12, amount):
                    period = "year"
                else:
                    continue
                gap = max(
                    match.start() - (start + number_end), (start + number_start) - match.end(), 0
                )
                if best is None or gap < best[0]:
                    best = (gap, period)
    return best[1] if best else None


def _same(first: float, second: float) -> bool:
    return abs(first - second) <= 0.005 * max(first, second, 1)


@dataclass(frozen=True)
class ResolvedPeriod:
    period: str  # month | year | week | day | unknown
    source: str  # stated:page | stated:description | inferred:default_month | none:...


def resolve_period(
    price: PriceText,
    *,
    listing_text: str,
    property_type: str | None,
    home_threshold: float,
    commercial_threshold: float,
    area_m2: float | None = None,
) -> ResolvedPeriod:
    """Decide the period of a rental price (decision D-036).

    1. The price label states it: use it.
    2. The listing's own text states it, next to this very amount (or
       next to twelve times it, or a twelfth of it): use it.
    3. The amount is clearly a yearly or a sale amount: leave it unknown,
       so that the listing stays out of monthly comparisons. No guess.
    4. Otherwise infer "month", and say that it was inferred.
    """
    if price.period:
        return ResolvedPeriod(price.period, "stated:page")
    if price.amount is None:
        return ResolvedPeriod("unknown", "none:no price")
    stated = period_in_text(price.amount, listing_text)
    if stated is not None:
        return ResolvedPeriod(stated, "stated:description")
    if not plausible_monthly(
        price.amount, property_type, home_threshold, commercial_threshold, area_m2=area_m2
    ):
        return ResolvedPeriod("unknown", "none:amount too high to be a monthly rent")
    return ResolvedPeriod("month", "inferred:default_month")


NOT_PLAUSIBLE = "none:stated, not plausible"


# The highest monthly rent per square metre taken as plausible (decision
# D-069, prompt log entry #30). Above it, a "monthly" price is a yearly
# rent with the wrong label, a sale price, or a typing error.
HOME_PER_M2 = 50.0
COMMERCIAL_PER_M2 = 100.0

LAND_IS_NOT_RENTED = "none:land is not a rental type"


def is_land(property_type: str | None) -> bool:
    """Land is never compared as a rental, whatever its price (entry #28)."""
    return (property_type or "").lower() == "land"


def plausible_monthly(
    amount: float,
    property_type: str | None,
    home_threshold: float,
    commercial_threshold: float,
    *,
    area_m2: float | None = None,
    stated: bool = False,
) -> bool:
    """Can this amount be the rent of one month?

    Used for prices without a period, and for prices that a site states
    as monthly: "US$60,000 / Month" for a villa is a yearly rent with
    the wrong label. Such a price is kept as stated and stays out of
    the monthly comparisons (decisions D-053 and D-069).

    - With the area known, the rent per square metre decides: at most
      50 USD for homes, 100 USD for commercial types.
    - A price the site states as monthly is judged by the area alone
      when the area is known: a villa of 1,120 m² can ask 24,000 a
      month. Without the area, the threshold decides.
    - A price without a period must pass both.
    """
    commercial = (property_type or "").lower() in COMMERCIAL_TYPES
    under_threshold = amount < (commercial_threshold if commercial else home_threshold)
    if area_m2 is None or area_m2 <= 0:
        return under_threshold
    under_per_m2 = amount / area_m2 <= (COMMERCIAL_PER_M2 if commercial else HOME_PER_M2)
    return under_per_m2 if stated else (under_threshold and under_per_m2)


COMMERCIAL_TYPES = frozenset(
    {
        "office",
        "shop",
        "store",
        "retail",
        "warehouse",
        "commercial",
        "factory",
        "building",
        "land",
        "showroom",
    }
)


def monthly_price(amount: float | None, period: str) -> float | None:
    """The price per month, or nothing when it cannot be known."""
    if amount is None:
        return None
    if period == "month":
        return round(amount, 2)
    if period == "year":
        return round(amount / 12, 2)
    return None
