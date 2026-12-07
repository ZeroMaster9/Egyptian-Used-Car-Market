# Egyptian Used Car Market

A dataset and a price model for the Egyptian used-car market, built from listings on
Hatla2ee Egypt (eg.hatla2ee.com). Scraped, tidied, and ready to model.

## What is in here

```
scraper/scrape_hatla2ee.py   Playwright scraper (the one that produced the data)
scraper/clean_data.py        cleaning script: types, dedupe, junk filters, derived columns
data/hatla2ee_listings_clean.csv   the cleaned dataset
data/sample_200.csv          a 200-row sample
data/raw/                    raw scrape output (git-ignored, regenerate with the scraper)
ANALYSIS.md                  ten questions answered from the data, one chart each
analysis.py                  produces the charts and the numbers in ANALYSIS.md
gen_analysis_md.py           rebuilds ANALYSIS.md from analysis_results.json
charts/                      the eleven charts
analysis_results.json        every number quoted in ANALYSIS.md
```

## The snapshot in this repo

Scraped 7 December 2026: 2,223 raw cards, 1,992 unique listings, 1,976 kept after
cleaning. 1,374 are used cars and 602 are new-car unit ads. 72 makes, 109 cities.
Median asking price 1,355,000 EGP (5th percentile 380,000, 95th 5,950,000). Model years
1990-2027, median odometer 44,000 km. Missing values: `fuel` 73 rows, `city` 602 (all
new-car ads, which do not carry a location).

## Where the data came from

Everything comes from public listing pages on https://eg.hatla2ee.com, one of Egypt's
two big used-car marketplaces. No account, no API key, no paid service.

What is collected is the listing card only: make and model, model year, mileage,
gearbox, fuel, asking price in EGP, city/area, the listing id and its URL. Seller
names and phone numbers are deliberately not collected: they are personal data under
Egypt's data protection law (151/2020) and are useless for a price model.

## How it was collected, politely

- About one request per second, with a pause after every page.
- Only ordinary listing pages. The site's `/api/` and `/_next/` paths are disallowed in
  its robots.txt and were never requested.
- robots.txt allows listing pages for all user agents (`User-agent: * / Allow: /`, with
  only search-query URLs, account pages, `/api/` and `/_next/` disallowed).
- A real browser is used because the listing grid is rendered client-side and
  Cloudflare rejects plain HTTP clients. Nothing is signed in and nothing is written.

One thing worth knowing about the site: `?page=N` is ignored for anonymous requests, so
every `/en/car?page=N` URL returns the same 40 cards. Real pagination runs client-side
through an endpoint robots.txt disallows. Distinct listings therefore come from filter
pages instead (brand, brand + model, city), each of which serves its own set of up to
40 cards. The scraper walks those.

## Columns

| column | meaning |
| --- | --- |
| `id` | listing id from the URL |
| `kind` | `used` for marketplace listings, `new` for new-car unit ads that appear in the same grid |
| `name` | listing title as shown, e.g. `Mercedes C 180 2026` |
| `year` | model year |
| `km` | odometer in km (0 for new cars) |
| `gearbox` | Automatic / Manual |
| `fuel` | Benzine / Diesel / Hybrid / Electric (empty when the card omits it) |
| `price` | asking price in EGP |
| `city` | city/area as shown, e.g. `Sheikh Zayed City, Giza` |
| `city_name`, `region` | the two halves of `city` |
| `make`, `model` | split out of `name` |
| `age` | 2026 minus model year |
| `url` | listing URL |

## Cleaning rules

Deduplicated on listing id, prices parsed to integers, and dropped: listings without a
price, year or mileage, prices under 50,000 or over 60,000,000 EGP, model years outside
1990-2027, odometers over 900,000 km, and rows without a recognisable gearbox.

## What the model will do

A price model: predict the asking price of a car from make, model, year, mileage,
gearbox, fuel and city. Gradient boosting (LightGBM or XGBoost) on log(price), with
categorical handling for make/model/city, evaluated with a grouped split by make or
model so the score reflects cars the model has not seen. Then a small Streamlit app:
pick a car's details, get an estimated price and how it compares with similar listings.

Beyond that the dataset supports: price depreciation curves by model, how much mileage
costs in EGP per make, and regional price gaps between Cairo, Giza and Alexandria.

## Caveats

- Asking prices, not sale prices. Egyptian listings often leave room to negotiate.
- The sample is the listings that were live at scrape time; sold cars disappear.
- New-car unit ads (`kind = new`) are mixed into the used grid. Filter them out before
  fitting a used-car price model.
- Coverage is partial by design: the site serves a fixed set of cards per filter page,
  so the crawl sees the first page of each brand/model/city rather than the entire
  inventory.

## Regenerating

```bash
pip install playwright pandas
playwright install chromium
python scraper/scrape_hatla2ee.py --out data/raw/hatla2ee_raw.tsv
python scraper/clean_data.py --raw data/raw/hatla2ee_raw.tsv --out data/hatla2ee_listings_clean.csv
```
