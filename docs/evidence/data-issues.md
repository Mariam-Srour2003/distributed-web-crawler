# Inconsistencies found in the listings (P14, P16)

Found while checking the ten manual answers of P14
(`docs/architecture/answers.md`, question 8). Nothing was changed in the
data: both are written here as the sites publish them.

## PBM: an office at US$15,600 a month

| | |
|---|---|
| Document | 1337 (`pbm`) |
| Page | https://pbm-leb.com/en/property/85422541 |
| Versions | 1 and 2, both "US$15,600 / Month" |
| Listing | office for rent in Badaro, Beirut, 130 m² |
| Stored | `price_amount` 15600, `price_period` month, `price_monthly` empty, `area_m2` 130 |

15,600 a month for 130 m² is 120 USD per m², above the limit of 100 USD
per m² for commercial types (`price-rules.md`, rule 3), so Phase 1
already keeps this listing out of every comparison of monthly rents.
The other PBM offices in Badaro are priced per year (US$15,000 and
US$18,000 "/ Yearly" for 170 and 175 m²), so the label most likely
should say "Yearly". The answers read the listing's text, not the
filtered field: an answer that copies "$15,600 a month" is faithful to
the source and wrong about the world. In P15 the model once wrote
"US$15,600/year" for it instead (job 30593); the figure check does not
catch a changed period, only figures (D-096).

## iSOLD: 2,600 in the price field, 2,500 in the description

| | |
|---|---|
| Document | 836 (`isold`) |
| Page | https://www.isoldrealestate.com/real-estate/property/39883-office-for-rent-badaro |
| Version | 1, stored on 2026-12-01 |
| Listing | office for rent in Badaro, Beirut, 300 m² |
| Stored | `price_amount` 2600 USD, `price_period` month, `price_monthly` 2600; source of the price: `stated:page` (the page's price field) |
| Description on the same page | "PRICE: 2,500$ per month (30,000 $ per year)" |

Phase 1 takes the price from the page's price field, which says 2,600;
the agent's description says 2,500 and gives the matching yearly sum.
The site contradicts itself; the extraction is right about the field it
reads. The P14 answer said $2,500, from the description it was given.

## What follows from them

- The evaluation questions (P15) avoid both listings as expected
  answers.
- Neither is a crawler fault, so neither is fixed in the data. A rule
  that prefers the description's price when it disagrees with the field
  was considered and not added: it would make a selector depend on free
  text, against the Phase 1 design.

# Four more, found with the graph mode (P16, 2026-12-10)

Found by Mariam while asking new questions in graph mode and checking
the answers of the graph evaluation run by hand (prompt log entry #81).
Nothing was changed in the data. Each was read again in the stored
page (`raw_bodies`) before it was written here.

## PBM reference 11031173: two yearly rents for one warehouse

| | |
|---|---|
| Documents | 516 (English page) and 731 (Arabic page), `pbm`, one variant group |
| Pages | https://pbm-leb.com/en/property/87259463 and https://pbm-leb.com/ar/property/87259463 |
| Listing | warehouse for rent in Antelias, 1,300 m² |
| Stored, English page | `price_amount` 117000 USD, `price_period` year, `price_monthly` 9750; the page says "US$117,000 / Yearly" |
| Stored, Arabic page | `price_amount` 36000 USD, `price_period` year, `price_monthly` 3000 |

The site gives two prices for one reference, one on each language's
page. The resolver folds the Arabic page into the English one
(`same_listing`), so the graph and its answers show US$117,000 a year;
a text search that lands on the Arabic page shows US$36,000. Which one
is right cannot be told from the pages.

## PBM reference 11031042: a sale price on a rental page

| | |
|---|---|
| Documents | 251 (English page) and 696 (Arabic page), `pbm` |
| Page | https://pbm-leb.com/en/property/87174418 |
| Listing | "Apartment for rent in Beirut, Marfaa", 500 m² |
| Stored | `price_amount` 3200000 USD, `price_period` unknown, no `price_monthly` |

The page is in the site's rental section and shows "US$3,200,000" with
no period. It reads as a sale price. Phase 1 keeps it out of every
rent comparison (no monthly price); the graph mode's `Fields` line now
says "no period stated" for it.

## iSOLD NE15.C.37: 7,000 a month in the price field, 7,500 a year in the description

| | |
|---|---|
| Document | 600 (`isold`) |
| Page | https://www.isoldrealestate.com/real-estate/property/53004-chalet-for-rent-kaslik |
| Listing | chalet for rent in Kaslik, 28 m², 1 bedroom |
| Stored | `price_amount` 7000 USD, `price_period` month, no `price_monthly` (`none:stated, not plausible`: 250 USD per m²) |
| Price field on the page | "$7,000 / month" (also in the page title and its JSON-LD) |
| Description on the same page | "Yearly rent : 7500$ (1 year in advance)" |

The crawler's period is what the price field says: the fault is the
site's. The price rule already held the listing out of comparisons,
but a graph answer of 2026-12-10 still gave "7,000 USD per month" from
the `Fields` line. The line now says that the crawler keeps this price
out of rent comparisons, and the prompt (`answer_graph.v2`, rule 6)
asks for such a price to be given as what the price field says, with
the text's own price next to it.

## iSOLD MT12.V.2: the monthly figure is the site's, the yearly one too

| | |
|---|---|
| Document | 2263 (`isold`) |
| Page | https://www.isoldrealestate.com/real-estate/property/47418-villa-for-rent-bikfaya |
| Listing | villa for rent in Bikfaya, 400 m² |
| Stored | `price_amount` 5834 USD, `price_period` month, `price_monthly` 5834 |
| Price field on the page | "$5,834 / month" |
| Description on the same page | "*Rental Price: $70.000,/year" |

Not an inconsistency (70,000 / 12 = 5,833.33), and not a figure the
crawler computed: the site itself states the rent both ways. It is
listed here because the hand check of evaluation answer M02 read
"$5,834 monthly" as a computed figure; the answer copied the site's
price field. Its other fault in M02 stands: a villa among apartments.
