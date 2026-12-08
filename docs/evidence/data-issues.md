# Two inconsistencies found in the listings (P14)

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
