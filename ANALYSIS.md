# Analysis: the Egyptian used-car market

Built on the cleaned dataset: 1,374 used-car listings scraped from Hatla2ee on 7 December 2026. New-car ads are excluded from every answer here.

Every number below says how many rows it rests on. Where the sample is too thin to answer honestly, the answer says so instead of inventing a figure.

## When these ads were posted

The 1,374 used-car ads here were published between 2026-08-27 and 2026-12-07, a median of 9 days before the 7 December 2026 snapshot. By month: 2026-08 (1), 2026-09 (48), 2026-10 (129), 2026-11 (607), 2026-12 (589). The oldest ad is 102 days old at the snapshot.

That is five months of posting dates, but heavily concentrated: 87% of the ads went up in November or December. And it is the date the ad was published, which is not the same as when the car was first listed: ads get reposted, and 54% of the listings carry an update date later than their posting date. So the data can say how recently each ad went up, not how long each car had been for sale.

## 1. How much is the average used car

**Answer:** the median used car is **1.10M EGP**; the mean is **1.64M EGP**. The honest number here is the median. Half of all listings sit between 0.68M and 1.95M, and the mean is pulled up by 58 listings above 5M EGP (Land Rover, Mercedes, BMW). Quoting the mean would overstate what a normal car costs by about 0.54M. n=1,374.

![price distribution](charts/q1_price_distribution.png)

## 2. How much a car loses per year of age

**Answer:** about 6.3% a year, or roughly 68,992 EGP a year on the median car. From a regression of log price on age, mileage, brand, gearbox, fuel and city (n=1,374), so age is not being credited with mileage's effect.

![price by age](charts/q2_price_by_age.png)

## 3. Which brands hold their value best

**Answer:** Nissan loses the least per year (5.6%, n=81), then Chevrolet (5.9%) and Mitsubishi (6.2%). The fastest fallers are Jeep (12.0%, n=53) and Chery (11.7%). Only brands with 25+ listings and at least four different ages are included, otherwise the slope is noise.

![value retention by brand](charts/q3_value_retention.png)

## 4. How much 10,000 km takes off the price

**Answer:** about 1.1% per 10,000 km, which is 11,881 EGP at the median price, after controlling for age. Mileage matters less than age in this market, which is the opposite of what most people expect: a 2015 car with low mileage is still a 2015 car.

![price by mileage](charts/q4_price_by_mileage.png)

## 5. How much extra an automatic costs

**Answer:** the raw gap is enormous but misleading: automatic cars have a median of 1.20M EGP (n=1258) against 0.35M for manual (n=116), because manuals here are mostly old cheap models. Controlling for age, mileage, brand, fuel and city, manual is worth 12.5% less than automatic, so an automatic is worth roughly 137,500 EGP more on a median car.

![gearbox](charts/q5_gearbox.png)

## 6. Does fuel type change how fast a car loses value as it ages

**Answer:** partly, and only for the fuels with enough rows. Price against age slopes at 8.4% a year for petrol (n=1259), 6.1% for diesel (n=33) and 5.3% for natural gas (n=41). So diesel and gas cars do hold value slightly better than petrol in this sample, though 33 and 41 listings is thin enough that the difference could be composition rather than fuel.

Hybrid and electric cannot be answered: 14 and 14 listings respectively, with too few ages to fit a slope. Their price levels are shown for context only (median 3.10M and 2.65M), and both are luxury-skewed. Nothing here supports a claim about how fast EVs or hybrids depreciate in Egypt.

![fuel depreciation](charts/q6_fuel_depreciation.png)

## 7. Which cities are cheapest

**Answer:** Giza is cheapest at a median 0.61M EGP (n=32), then Alexandria (0.75M) and Cairo (0.84M). The most expensive are Sheikh Zayed City (2.32M, n=93) and Madinaty (1.88M). Caveat worth stating: this is composition, not location premium. New Cairo and Sheikh Zayed listings are newer and more expensive cars, so the gap says more about what is for sale there than about the same car costing more.

![price by city](charts/q7_price_by_city.png)

## 8. What 500k, 1M and 2M EGP buy right now

**0.5M EGP** (n=80 within 10-12% of that price): a 9-year-old car with about 151,000 km, most often Renault, Chevrolet, Hyundai.
**1M EGP** (n=130 within 10-12% of that price): a 5-year-old car with about 91,000 km, most often Nissan, Renault, Peugeot.
**2M EGP** (n=97 within 10-12% of that price): a 4-year-old car with about 70,000 km, most often Mercedes, Skoda, Volkswagen.

![budget bands](charts/q8_budget_bands.png)

## 9. Most listed models, and whether they cost more

**Answer:** the most listed single model is Opel Astra with 42 listings at a median 0.62M EGP, followed by Renault Logan (41 at 0.42M) and Kia Sportage (39 at 1.53M). Volume and price are not linked: the most listed models are mid-market family cars, and the expensive brands are listed far less often.

![top models](charts/q9_top_models.png)

## 10. Which listings look mispriced for their age and mileage

**Answer:** 647 listings have at least five comparable cars (same brand and model, within two years of age). Against those comparables, 34 ask 20% or more above the median and 28 ask 20% or more below. The median listing sits +0.0% from its comparables, so most of the market is tightly priced and the two tails are the exceptions.

**Asking far above their comparables**

| listing | asking EGP | comparable median | over | km | city |
| --- | --- | --- | --- | --- | --- |
| Hyundai Elantra 2021 | 1,180,000 | 792,500 | +49% | 105,000 | El Haram, Giza |
| Mini Cooper 2025 | 2,750,000 | 1,850,000 | +49% | 1,000 | Sheikh Zayed City, Giza |
| Opel Astra 2020 | 945,000 | 690,000 | +37% | 18,000 | Cleopatra, Alexandria |
| Mini Cooper 2021 | 1,700,000 | 1,250,000 | +36% | 80,000 | Nasr city, Cairo |
| Opel Mokka 2024 | 1,325,000 | 980,000 | +35% | 50,000 | Tagamo3 - New Cairo, Cairo |
| Land Rover Range Rover Sport 2020 | 5,500,000 | 4,100,000 | +34% | 27,000 | Smouha, Alexandria |
| Land Rover Velar 2024 | 5,150,000 | 3,850,000 | +34% | 17,000 | Tagamo3 - New Cairo, Cairo |
| Skoda Superb 2021 | 2,250,000 | 1,700,000 | +32% | 80,000 | Shibin el Kom , Monufia |

**Asking far below their comparables**

| listing | asking EGP | comparable median | under | km | city |
| --- | --- | --- | --- | --- | --- |
| Chevrolet Optra 2020 | 335,000 | 620,000 | -46% | 130,000 | Giza |
| Peugeot 2008 2020 | 675,000 | 1,150,000 | -41% | 183,000 | El Shorouk, Cairo |
| Jeep Grand Cherokee 2022 | 2,650,000 | 4,500,000 | -41% | 150,000 | Sheikh Zayed City, Giza |
| Mercedes GLC 300 2019 | 2,000,000 | 3,350,000 | -40% | 202,000 | Sheikh Zayed City, Giza |
| Kia Cerato 2008 | 350,000 | 570,000 | -39% | 200,000 | Suez |
| Skoda Kodiaq 2021 | 1,200,000 | 1,900,000 | -37% | 150,000 | Alexandria |
| BMW X5 2018 | 2,200,000 | 3,420,000 | -36% | 177,000 | Cairo |
| MG 5 2022 | 500,000 | 775,000 | -36% | 52,000 | Zagazig, Sharqia |

Read the cheap side as a flag, not a bargain. A price 20% or more under comparable cars usually means something the ad does not say: accident history, a mileage rollback, a missing service record, an unresolved lien, or a seller who needs the money today. The list is cars to inspect and ask questions about, not deals to buy unseen.

Comparables, not a model, because a model that has not seen a rare model will call every rare car mispriced.

![mispriced](charts/q10_mispriced.png)

## The price model

Gradient boosting on log(price), features: year, age, km, brand, model, gearbox, fuel, city. Two honest splits:

- **Brands the model has never seen** (grouped holdout, n=134): median error 651,454 EGP, mean error 1,199,626 EGP, 50% off on average. This is the hard test and it is weak: a brand it never saw (BMW, Cupra, Suzuki) has no price level to learn from.
- **Unseen models of brands it knows** (5-fold grouped by model, n=1374): median error 264,466 EGP, mean error 605,886 EGP, 36% average error, R2 on log price 0.72. That is the realistic number for the app, where a user picks a brand and model that exist in the data.

![model](charts/model_predicted_vs_actual.png)

The error is large in absolute terms because Egyptian used-car prices are wide and the market is thin per model. For a price-check tool the median error is the honest headline: half the estimates land within 264,466 EGP of the asking price.

## Caveats

- Asking prices, not sale prices.
- 1,374 used listings: enough for market-wide averages, thin per model and per fuel type.
- Listings are the ones live at scrape time; sold cars are absent, which flatters expensive cars.
- Posting dates are the ad's publish date, not when the car was first listed; ads get reposted, so the dates cover about a month.
- Coverage is the first page of each brand/model/city filter, not the whole market.
