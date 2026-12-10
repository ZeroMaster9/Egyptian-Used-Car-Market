# Egyptian Used Car Market

**Live app:** [Check the link here 🔗](https://egyptian-used-car-market-gqjdyy26xcycey3ewphesm.streamlit.app/)

A dataset and a price model for the Egyptian used-car market, built from listings on
Hatla2ee Egypt (eg.hatla2ee.com). Scraped, tidied, and ready to model.

## Questions this answers

Ten questions, each answered in [ANALYSIS.md](ANALYSIS.md) with its chart and its row count.

**[How much is the average used car?](ANALYSIS.md#1-how-much-is-the-average-used-car)**
Median 1.10M EGP, mean 1.64M. Half of all listings sit between 0.68M and 1.95M.

**[How much a car loses per year of age?](ANALYSIS.md#2-how-much-a-car-loses-per-year-of-age)**
About 6.3% a year, roughly 68,992 EGP on the median car, with mileage and the rest held equal.

**[Which brands hold their value best?](ANALYSIS.md#3-which-brands-hold-their-value-best)**
Nissan loses least at 5.6% a year, Jeep the most at 12.0%.

**[How much 10,000 km takes off the price?](ANALYSIS.md#4-how-much-10000-km-takes-off-the-price)**
About 1.1%, or 11,881 EGP at the median price. Age costs more than mileage in this market.

**[How much extra an automatic costs?](ANALYSIS.md#5-how-much-extra-an-automatic-costs)**
About 137,500 EGP more than a manual on the median car, once age, mileage and brand are held equal.

**[Does fuel type change how fast a car loses value as it ages?](ANALYSIS.md#6-does-fuel-type-change-how-fast-a-car-loses-value-as-it-ages)**
Petrol 8.4% a year, diesel 6.1%, natural gas 5.3%. Hybrid and electric have too few listings to answer.

**[Which cities are cheapest?](ANALYSIS.md#7-which-cities-are-cheapest)**
Giza at a median 0.61M EGP against 2.32M in Sheikh Zayed City. Mostly what is for sale there, not a location premium.

**[What 500k, 1M and 2M EGP buy right now?](ANALYSIS.md#8-what-500k-1m-and-2m-egp-buy-right-now)**
0.5M: a 9-year-old with about 151,000 km. 1M: 5 years old, 91,000 km. 2M: 4 years old, 70,000 km.

**[Most listed models, and whether they cost more?](ANALYSIS.md#9-most-listed-models-and-whether-they-cost-more)**
Opel Astra leads with 42 listings at a median 0.62M. Volume and price do not track each other.

**[Which listings look mispriced for their age and mileage?](ANALYSIS.md#10-which-listings-look-mispriced-for-their-age-and-mileage)**
34 of 647 listings with comparables ask 20% or more over them, 28 ask 20% or more under. The widest gaps are +49% and -46%.

## What is in here

```
scraper/scrape_hatla2ee.py   Playwright scraper (the one that produced the data)
scraper/clean_data.py        cleaning script: types, dedupe, junk filters, derived columns
scraper/fetch_dates_in_browser.js  second pass that pulls each ad's posting date (run in the browser)
data/hatla2ee_listings_clean.csv   the cleaned dataset
data/sample_200.csv          a 200-row sample
data/raw/                    raw scrape output (git-ignored, regenerate with the scraper)
ANALYSIS.md                  ten questions answered from the data, one chart each;
                             Q10 lists the listings asking far above or far below comparable cars
analysis.py                  produces the charts and the numbers in ANALYSIS.md
gen_analysis_md.py           rebuilds ANALYSIS.md from analysis_results.json
charts/                      the eleven charts
analysis_results.json        every number quoted in ANALYSIS.md
price_model.py               the price model behind the app: fit, scores, per-field reasons
app.py                       the price checker (streamlit run app.py)
trims_data.py                trim names per model, for the trim dropdown
requirements.txt             what the app needs
```

## The snapshot in this repo

Scraped 7 December 2026: 2,223 raw cards, 1,992 unique listings, 1,976 kept after
cleaning. 1,374 are used cars and 602 are new-car unit ads. 72 makes, 109 cities.
Median asking price 1,355,000 EGP (5th percentile 380,000, 95th 5,950,000). Model years
1990-2027, median odometer 44,000 km. Missing values: `fuel` 73 rows, `city` 602 (all
new-car ads, which do not carry a location).

Ad posting dates run from 27 August to 7 December 2026, but they are concentrated:
87% of the used-car ads went up in November or December (1 in August, 48 in September,
129 in October, 607 in November, 589 in December). The oldest ad is 102 days old at the
snapshot. All 1,976 rows carry a date.

## Where the data came from

Everything comes from public listing pages on https://eg.hatla2ee.com, one of Egypt's
two big used-car marketplaces. No account, no API key, no paid service.

What is collected from the listing card: make and model, model year, mileage, gearbox,
fuel, asking price in EGP, city/area, the listing id and its URL. The posting date is
not on the card, so it comes from a second pass over each listing's own detail page
(below). Seller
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

### Where the posting dates came from

The cards do not carry a date, so a second pass opened each listing's detail page once:
1,976 requests, 2 at a time with a 400 ms pause, all answered 200, no block. Each detail
page states the date twice, and the machine-readable one is used: JSON-LD
`datePublished` / `dateModified` in the server-rendered HTML (the same values the page
shows as "Posted On" and "Last Updated" in its Car Details block). The result is
`data/raw/hatla2ee_dates.tsv`, which `clean_data.py` merges in on `url`.

What the date means matters: it is when the ad was published, not when the car was first
listed. Ads get reposted, so a car that has been for sale for months can carry a recent
date, and 55% of the rows here have an update date later than their posting date. Read it
as how recently each ad went up, not as time on market.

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
| `posted_date` | date the ad was published, from its detail page (`datePublished` in the page's JSON-LD, shown as "Posted On") |
| `updated_date` | date the ad was last updated (`dateModified`, shown as "Last Updated") |

## Cleaning rules

Deduplicated on listing id, prices parsed to integers, and dropped: listings without a
price, year or mileage, prices under 50,000 or over 60,000,000 EGP, model years outside
1990-2027, odometers over 900,000 km, and rows without a recognisable gearbox.

## The price checker

`app.py` takes a car's details and an asking price and says whether that price is good or
bad, and why. Type in brand, model, trim (فئة), year, kilometres, gearbox, fuel, governorate
and the asking price; the app answers with a verdict and two blocks of reasons.

Coverage: the brand list is every brand in the snapshot and the model list is every model the
snapshot has for that brand, plus an "Other model" entry with a text box for any model the
snapshot does not carry. The year picker runs 2000 to 2027 whatever the snapshot holds. Where
the car sits outside the data the app says so rather than pretending: no listings for that
model means the price level comes from the brand average, and a year with no listings means
the age effect is extrapolated from the years around it.

- **Part 1, plain words.** Sentences for anyone at the desk, with no data vocabulary:
  "It is a 2016 car, 10 years old. Cars lose about 6% of their value for every year of age,
  so the age alone takes off about 415,796 EGP."
- **Part 2, with the numbers.** The method, the cross-validated error, and one line per
  field with the value entered, the typical value, the effect in EGP and the field's own
  percentage effect.

Under both sits the closest real listings in the snapshot, with links, so the answer can be
checked against cars for sale right now.

```bash
pip install -r requirements.txt
streamlit run app.py
```

To deploy on Streamlit Community Cloud: new app, repository `ZeroMaster9/Egyptian-Used-Car-Market`,
branch `main`, main file path `app.py`. `requirements.txt` is pinned to the versions the app was
tested on, `.python-version` asks for Python 3.12, and `.streamlit/config.toml` turns off the usage
stats and the deploy toolbar. Nothing else to configure: the app fits the model from
`data/hatla2ee_listings_clean.csv` on first load (about a second and 210 MB of memory, cached for
the session), so there is no model file to keep in sync.

The model is `price_model.py`: a ridge regression on the log asking price, fitted on the
1,374 used-car listings. Age, mileage, mileage per year, gearbox and fuel enter directly;
brand, model and governorate enter as smoothed target encodings, so a brand with five
listings is pulled towards the market average instead of being trusted on its own. Every
car is scored against a typical car (5 years old, 95,000 km, automatic, petrol, average
brand and model), and each field's effect is measured as the move from that typical car to
this one.

Cross-validated on a random split: median error 14.6%, mean absolute error 381,727 EGP,
R² 0.863 on log price, 51% of cars within ±15%. Split by brand instead, so the test cars
come from brands the model has not seen, the median error rises to 45%. `python
price_model.py` prints those numbers and one worked example.

Trim (فئة) is a dropdown of the trim names the maker uses for that model in Egypt, from
`trims_data.py`. Those names are the classes Hatla2ee publishes for each model, read on
10 December 2026, not something inferred from the listings: the scrape carries no trim column
and the listing pages show only brand, model, condition and colour. 62 of the 101 models with
five or more listings have a list; every list ends with "Other (type it)", and a model with no
published classes keeps a free-text box. The trim still does not move the estimate, because
there is no trim price data to learn from, and the app says that under the field.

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
- `posted_date` is the ad's publish date, not when the car was first listed. Reposted
  ads reset it, so it measures ad freshness, not time on market.
- The mispricing list in ANALYSIS.md covers both directions: cars asking 20% or more
  above comparable listings, and cars asking 20% or more below. A big discount is a
  reason to inspect the car, not a bargain: it usually means accident history, a mileage
  rollback, missing service records or a seller in a hurry.

## Regenerating

```bash
pip install playwright pandas
playwright install chromium
python scraper/scrape_hatla2ee.py --out data/raw/hatla2ee_raw.tsv
python scraper/clean_data.py --raw data/raw/hatla2ee_raw.tsv --out data/hatla2ee_listings_clean.csv
```

`clean_data.py` also writes `data/sample_200.csv` (fixed seed, so it is reproducible) and
merges `data/raw/hatla2ee_dates.tsv` if that file exists. The dates file comes from
`scraper/fetch_dates_in_browser.js`, which is not a standalone script: it is pasted into
the browser console on a Hatla2ee page, fetches the detail pages same-origin, and returns
`[url, status, datePublished, dateModified, bytes]` rows.
