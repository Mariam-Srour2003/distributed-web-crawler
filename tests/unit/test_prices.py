import pytest

from crawler.core.prices import (
    PriceText,
    monthly_price,
    parse_price,
    plausible_monthly,
    resolve_period,
)


@pytest.mark.parametrize(
    ("label", "amount", "currency", "period"),
    [
        ("$1,700 / month", 1700, "USD", "month"),
        ("US$12,000 / Yearly", 12000, "USD", "year"),
        ("also for rent: $1,700 / month", 1700, "USD", "month"),
        ("USD 2,500", 2500, "USD", None),
        ("USD 14,400 / year", 14400, "USD", "year"),
        ("$690,000", 690000, "USD", None),
        ("1,500,000 LBP per month", 1500000, "LBP", "month"),
        ("45,000,000 L.L.", 45000000, "LBP", None),
        ("١٢٬٠٠٠ US$ / سنوي", 12000, "USD", "year"),
        ("٨٠٠ $ شهرياً", 800, "USD", "month"),
        ("€ 900 monthly", 900, "EUR", "month"),
        # currencies the project does not use are named, to be rejected by name
        ("AED 60,000", 60000, "AED", None),
        ("130,000 AED / Yearly", 130000, "AED", "year"),
        ("£1,200 pcm", 1200, "GBP", "month"),
        # three capital letters that are not next to the amount are not a currency
        ("FOR RENT 900", 900, None, None),
        ("$ 120 / night", 120, "USD", "day"),
        ("12.000 USD", 12000, "USD", None),
        ("USD 1,250.50 / month", 1250.5, "USD", "month"),
    ],
)
def test_a_price_label_is_read_as_the_site_wrote_it(label, amount, currency, period):
    assert parse_price(label) == PriceText(amount, currency, period)


@pytest.mark.parametrize("label", ["Price on request", "Call for price", "", None, "$0"])
def test_a_label_without_an_amount_gives_no_price(label):
    assert not parse_price(label).has_amount


def resolve(price, text="A bright apartment.", kind="apartment"):
    return resolve_period(
        price,
        listing_text=text,
        property_type=kind,
        home_threshold=10_000,
        commercial_threshold=25_000,
    )


def test_a_period_stated_with_the_price_is_used_and_marked_as_stated():
    resolved = resolve(PriceText(12000, "USD", "year"))

    assert (resolved.period, resolved.source) == ("year", "stated:page")


def test_a_period_stated_in_the_listing_text_is_used():
    resolved = resolve(PriceText(9000, "USD", None), text="Rent 9,000 USD per year, cash.")

    assert (resolved.period, resolved.source) == ("year", "stated:description")


def test_without_any_statement_month_is_inferred_and_marked_as_inferred():
    resolved = resolve(PriceText(650, "USD", None))

    assert resolved.period == "month"
    assert resolved.source == "inferred:default_month"


def test_an_amount_that_is_clearly_not_a_monthly_rent_is_not_guessed():
    # a yearly rent or a sale price left without a period
    resolved = resolve(PriceText(18000, "USD", None))

    assert resolved.period == "unknown"
    assert resolved.source.startswith("none:")


def test_commercial_property_has_its_own_threshold():
    assert resolve(PriceText(18000, "USD", None), kind="office").period == "month"
    assert resolve(PriceText(30000, "USD", None), kind="office").period == "unknown"


def test_words_that_only_mention_a_month_do_not_state_a_period():
    # the brokerage sentence on iSOLD listings
    text = "Brokerage fees: 1 month rental value in case of rent."

    assert resolve(PriceText(650, "USD", None), text=text).source == "inferred:default_month"


def test_a_yearly_price_becomes_a_monthly_price_by_dividing_by_twelve():
    assert monthly_price(12000, "year") == 1000
    assert monthly_price(14400, "year") == 1200
    assert monthly_price(1700, "month") == 1700


@pytest.mark.parametrize("period", ["unknown", "day", "week"])
def test_no_monthly_price_when_the_period_does_not_allow_it(period):
    assert monthly_price(5000, period) is None


def test_no_monthly_price_without_an_amount():
    assert monthly_price(None, "month") is None


def test_a_period_word_counts_only_next_to_an_amount_that_agrees_with_the_price():
    # A real case: the label says USD 2,500 and the Arabic description
    # says "the yearly rent: 30,000 $". The price is monthly.
    text = "شرفتان\nبدل الإيجار السنوي: 30,000$ + عمولة شهر إيجار واحد.\nللمزيد"
    resolved = resolve(PriceText(2500, "USD", None), text=text)
    assert (resolved.period, resolved.source) == ("month", "stated:description")

    # A monthly amount in the text under a yearly label.
    resolved = resolve(PriceText(12000, "USD", None), text="That is 1,000 USD per month.")
    assert (resolved.period, resolved.source) == ("year", "stated:description")

    # A period word next to another amount, or to none, states nothing.
    resolved = resolve(PriceText(900, "USD", None), text="Generator: 150 USD monthly.")
    assert resolved.source == "inferred:default_month"
    resolved = resolve(PriceText(900, "USD", None), text="Maintenance is paid yearly.")
    assert resolved.source == "inferred:default_month"


@pytest.mark.parametrize(
    ("amount", "kind", "plausible"),
    [
        (9_600, "apartment", True),
        (10_000, "apartment", False),
        (60_000, "villa", False),
        (60_000, None, False),
        (18_000, "office", True),
        (25_000, "warehouse", False),
    ],
)
def test_an_amount_can_or_cannot_be_the_rent_of_one_month(amount, kind, plausible):
    assert plausible_monthly(amount, kind, 10_000, 25_000) is plausible


def test_the_period_word_closest_to_the_amount_wins():
    text = "Rental terms: $2,000/month for the first year. Deposit 2,000 paid once, yearly review."
    resolved = resolve(PriceText(2000, "USD", None), text=text)

    assert (resolved.period, resolved.source) == ("month", "stated:description")


def test_the_rent_per_square_metre_decides_when_the_area_is_known():
    from crawler.core.prices import plausible_monthly

    def check(amount, kind, area, stated):
        return plausible_monthly(amount, kind, 10_000, 25_000, area_m2=area, stated=stated)

    # Stated as monthly: large homes at real rents are kept (released by D-069) ...
    assert check(24_000, "villa", 1_120, stated=True)  # 21.4 per m²
    assert check(10_800, "apartment", 650, stated=True)  # 16.6 per m²
    # ... small places at impossible rents are held out, below the thresholds too.
    assert not check(7_000, "chalet", 28, stated=True)  # 250 per m²
    assert not check(1_800, "apartment", 35, stated=True)  # 51 per m²
    # Commercial types may ask up to 100 per m².
    assert check(12_500, "shop", 180, stated=True)  # 69 per m²
    assert not check(11_000, "commercial", 30, stated=True)  # 367 per m²
    # Without a period, the threshold and the area must both agree.
    assert not check(12_000, "villa", 600, stated=False)  # 20 per m², above 10,000
    assert not check(7_750, "chalet", 60, stated=False)  # under 10,000, 129 per m²
    assert check(2_000, "apartment", 120, stated=False)
    # Without an area, only the threshold.
    assert check(9_000, "apartment", None, stated=True)
    assert not check(18_000, "apartment", None, stated=True)


def test_land_never_has_a_monthly_rent():
    from crawler.core.prices import is_land

    assert is_land("land") and is_land("Land")
    assert not is_land("apartment") and not is_land(None)
