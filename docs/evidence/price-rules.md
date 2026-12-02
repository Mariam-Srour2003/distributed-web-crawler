# Which prices count as monthly rents

The comparison of rents by place only means something if every price
in it is the rent of one month in US dollars. The sites do not make
that easy: PBM states yearly rents, iSOLD monthly ones, Confidence often
none at all; some listings on a rental list carry a sale price; some
are labelled "per month" with a yearly amount. These rules decide,
listing by listing, without exceptions made by hand.

## The rules, in order

1. **Currency** (D-066). Only USD and LBP are accepted. A price in any
   other currency rejects the listing, with a reason that names the
   currency (12 Confidence listings priced in AED, properties abroad).
2. **Period** (D-036, D-057). The period stated on the price label; or
   the period stated in the listing's own text, next to an amount that
   agrees with the price; or, if neither, "month", marked as
   inferred.
3. **Plausible as one month's rent** (D-053, D-069):
   - With the area known, the rent per square metre decides: at most
     50 USD for homes, 100 USD for commercial types (office, shop,
     warehouse, commercial, factory, building, showroom).
   - A price the site states as monthly is judged by the area alone
     when the area is known.
   - A price without a stated period must also stay below 10,000 USD
     for homes and 25,000 USD for commercial types.
   - Without the area, only those two thresholds decide.
   - A price that fails keeps its stated amount and period but gets no
     monthly price, so it stays out of the comparison.
4. **Land** is never compared as a rental, whatever its price.

## What the rule per square metre changed (2 December 2026)

Applied to the 2,677 stored listings of the three sites, compared with
a snapshot taken just before:

| Change | Confidence | iSOLD | PBM | All |
|--------|---:|---:|---:|---:|
| Released into the comparison | 1 | 4 | 1 | 6 |
| Newly held out | 6 | 3 | 3 | 12 |
| Land held out | 16 | 13 | 7 | 36 |

Afterwards 2,568 listings have a monthly price.

Released: five large homes whose "monthly" price is real for their
size (a 650 m² apartment at 10,800, villas of 750 and 1,120 m² at
12,500 and 24,000, two listings without a type at 15,000 for 600 m²
and 25,000 for 1,780 m²: 14 to 25 USD per m²), and the edge case below.

Held out: small places at impossible monthly rents, for example a
chalet of 28 m² at 7,000 a month (250 USD per m²) or a 30 m² shop at
11,000 (367 USD per m²).

## Edge case: 98 USD per m²

One listing was released by the commercial limit of 100 USD per m²
with almost no room to spare:

| Site | Type | Place | Price stated | Area | Per m² |
|------|------|-------|--------------|-----:|-------:|
| PBM | commercial | Dbayeh | 60,000 USD per month | 613 m² | 98 |

It counts as a monthly rent of 60,000, because the rule applies the
same way to every listing and no exception is made by hand (Mariam,
prompt log entry #31).

What the data around it suggests, without changing anything: PBM
lists seven other commercial spaces at exactly 60,000 USD, all of them
**per year** (140 to 600 m², in Beirut, Baabda and the Metn). This one
may be a yearly rent with the wrong label. If so, it lifts the top of
the commercial range in the Metn; with 186 commercial listings there,
it does not move the median (1,500 USD with it and without it). A reader of the comparison should know
that the upper quartile of commercial rents carries such cases.
