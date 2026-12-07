"""Build ANALYSIS.md from analysis_results.json."""
import json

r = json.load(open("analysis_results.json"))
def m(v): return f"{v/1e6:.2f}M"
def k(v): return f"{v:,.0f}"

q1s = r["q1_stats"]; q3 = r["q3_table"]; q5 = r["q5_table"]; q6 = r["q6_table"]
q6s = r["q6_slopes"]; q7 = r["q7_table"]; q8 = r["q8_table"]; q9 = r["q9_table"]
q10o = r["q10_over_table"]; q10u = r["q10_under_table"]
ma = r["model"]["A_unseen_makes"]; mb = r["model"]["B_unseen_models"]
age, km = r["q2"]["age_pct_per_year"], r["q4"]["km_pct_per_10k"]
man = r["q5_coef"].get("gb_Manual")

best3 = sorted(q3.items(), key=lambda x: -x[1][1])[:3]
worst3 = sorted(q3.items(), key=lambda x: x[1][1])[:3]
cheap7 = sorted(q7.items(), key=lambda x: x[1][1])[:3]
dear7 = sorted(q7.items(), key=lambda x: -x[1][1])[:3]
top9 = list(q9.items())[:6]

L = []
L.append("# Analysis: the Egyptian used-car market\n")
L.append(f"Built on the cleaned dataset: {r['n_used']:,} used-car listings scraped from Hatla2ee on 7 December 2026. "
         f"New-car ads are excluded from every answer here.\n")
L.append("Every number below says how many rows it rests on. Where the sample is too thin to answer honestly, the answer says so instead of inventing a figure.\n")

if "dates" in r:
    dt = r["dates"]
    months = ", ".join(f"{k} ({v:,})" for k, v in dt["per_month"].items())
    L.append("## When these ads were posted\n")
    L.append(f"The {dt['n_with_date']:,} used-car ads here were published between {dt['first']} and {dt['last']}, "
             f"a median of {dt['median_days_before_snapshot']} days before the 7 December 2026 snapshot. By month: {months}. "
             f"The oldest ad is {dt['oldest_days']} days old at the snapshot.\n")
    L.append(f"That is five months of posting dates, but heavily concentrated: {dt['last_two_months_share_pct']:.0f}% of the ads went up in "
             f"November or December. And it is the date the ad was published, which is not the same as when the car was first listed: ads get "
             f"reposted, and {dt['share_updated_later_pct']:.0f}% of the listings carry an update date later than their posting date. So the data "
             f"can say how recently each ad went up, not how long each car had been for sale.\n")

L.append("## 1. How much is the average used car\n")
L.append(f"**Answer:** the median used car is **{m(q1s['median'])} EGP**; the mean is **{m(q1s['mean'])} EGP**. "
         f"The honest number here is the median. Half of all listings sit between {m(q1s['p25'])} and {m(q1s['p75'])}, "
         f"and the mean is pulled up by {q1s['over_5m']} listings above 5M EGP (Land Rover, Mercedes, BMW). "
         f"Quoting the mean would overstate what a normal car costs by about {m(q1s['mean']-q1s['median'])}. n={q1s['n']:,}.\n")
L.append("![price distribution](charts/q1_price_distribution.png)\n")

L.append("## 2. How much a car loses per year of age\n")
L.append(f"**Answer:** about {abs(age):.1f}% a year, or roughly {k(abs(r['q2']['egp_at_median']))} EGP a year on the median car. "
         f"From a regression of log price on age, mileage, brand, gearbox, fuel and city (n={r['n_used']:,}), so age is not being credited with mileage's effect.\n")
L.append("![price by age](charts/q2_price_by_age.png)\n")

L.append("## 3. Which brands hold their value best\n")
L.append(f"**Answer:** {best3[0][0]} loses the least per year ({abs(best3[0][1][1]):.1f}%, n={best3[0][1][0]}), then "
         f"{best3[1][0]} ({abs(best3[1][1][1]):.1f}%) and {best3[2][0]} ({abs(best3[2][1][1]):.1f}%). "
         f"The fastest fallers are {worst3[0][0]} ({abs(worst3[0][1][1]):.1f}%, n={worst3[0][1][0]}) and {worst3[1][0]} ({abs(worst3[1][1][1]):.1f}%). "
         f"Only brands with 25+ listings and at least four different ages are included, otherwise the slope is noise.\n")
L.append("![value retention by brand](charts/q3_value_retention.png)\n")

L.append("## 4. How much 10,000 km takes off the price\n")
L.append(f"**Answer:** about {abs(km):.1f}% per 10,000 km, which is {k(abs(r['q4']['egp_at_median']))} EGP at the median price, "
         f"after controlling for age. Mileage matters less than age in this market, which is the opposite of what most people expect: "
         f"a 2015 car with low mileage is still a 2015 car.\n")
L.append("![price by mileage](charts/q4_price_by_mileage.png)\n")

L.append("## 5. How much extra an automatic costs\n")
L.append(f"**Answer:** the raw gap is enormous but misleading: automatic cars have a median of {m(q5['Automatic'][1])} EGP (n={q5['Automatic'][0]}) "
         f"against {m(q5['Manual'][1])} for manual (n={q5['Manual'][0]}), because manuals here are mostly old cheap models. "
         f"Controlling for age, mileage, brand, fuel and city, manual is worth {abs(man):.1f}% less than automatic, so an automatic is worth "
         f"roughly {k(r['median_price']*abs(man)/100)} EGP more on a median car.\n")
L.append("![gearbox](charts/q5_gearbox.png)\n")

L.append("## 6. Does fuel type change how fast a car loses value as it ages\n")
b = q6s.get("Benzine"); d = q6s.get("Diesel"); g = q6s.get("Natural Gas")
L.append(f"**Answer:** partly, and only for the fuels with enough rows. Price against age slopes at {abs(b[1]):.1f}% a year for petrol "
         f"(n={b[0]}), {abs(d[1]):.1f}% for diesel (n={d[0]}) and {abs(g[1]):.1f}% for natural gas (n={g[0]}). "
         f"So diesel and gas cars do hold value slightly better than petrol in this sample, though 33 and 41 listings is thin enough that "
         f"the difference could be composition rather than fuel.\n")
L.append(f"Hybrid and electric cannot be answered: {q6s['Hybrid'][0]} and {q6s['Electric'][0]} listings respectively, with too few ages to fit a slope. "
         f"Their price levels are shown for context only (median {m(q6['Hybrid'][1])} and {m(q6['Electric'][1])}), and both are luxury-skewed. "
         f"Nothing here supports a claim about how fast EVs or hybrids depreciate in Egypt.\n")
L.append("![fuel depreciation](charts/q6_fuel_depreciation.png)\n")

L.append("## 7. Which cities are cheapest\n")
L.append(f"**Answer:** {cheap7[0][0]} is cheapest at a median {m(cheap7[0][1][1])} EGP (n={cheap7[0][1][0]}), then {cheap7[1][0]} ({m(cheap7[1][1][1])}) and {cheap7[2][0]} ({m(cheap7[2][1][1])}). "
         f"The most expensive are {dear7[0][0]} ({m(dear7[0][1][1])}, n={dear7[0][1][0]}) and {dear7[1][0]} ({m(dear7[1][1][1])}). "
         f"Caveat worth stating: this is composition, not location premium. New Cairo and Sheikh Zayed listings are newer and more expensive cars, "
         f"so the gap says more about what is for sale there than about the same car costing more.\n")
L.append("![price by city](charts/q7_price_by_city.png)\n")

L.append("## 8. What 500k, 1M and 2M EGP buy right now\n")
for x in q8:
    if "age" in x:
        L.append(f"**{x['budget']/1e6:g}M EGP** (n={x['n']} within 10-12% of that price): a {x['age']:.0f}-year-old car with about {k(x['km'])} km, "
                 f"most often {', '.join(x['top_makes'][:3])}.")
    else:
        L.append(f"**{x['budget']/1e6:g}M EGP**: only {x['n']} listings, too few to characterise.")
L.append("")
L.append("![budget bands](charts/q8_budget_bands.png)\n")

L.append("## 9. Most listed models, and whether they cost more\n")
L.append(f"**Answer:** the most listed single model is {top9[0][0]} with {top9[0][1][0]} listings at a median {m(top9[0][1][1])} EGP, "
         f"followed by {top9[1][0]} ({top9[1][1][0]} at {m(top9[1][1][1])}) and {top9[2][0]} ({top9[2][1][0]} at {m(top9[2][1][1])}). "
         f"Volume and price are not linked: the most listed models are mid-market family cars, and the expensive brands are listed far less often.\n")
L.append("![top models](charts/q9_top_models.png)\n")

L.append("## 10. Which listings look mispriced for their age and mileage\n")
L.append(f"**Answer:** {r['q10_n_comparable']} listings have at least five comparable cars (same brand and model, within two years of age). "
         f"Against those comparables, {r['q10_n_over20']} ask 20% or more above the median and {r['q10_n_under20']} ask 20% or more below. "
         f"The median listing sits {r['q10_median_gap_pct']:+.1f}% from its comparables, so most of the market is tightly priced and the two "
         f"tails are the exceptions.\n")
L.append("**Asking far above their comparables**\n")
L.append("| listing | asking EGP | comparable median | over | km | city |\n| --- | --- | --- | --- | --- | --- |")
for x in q10o:
    L.append(f"| {x['name']} | {k(x['price'])} | {k(x['comp_median'])} | +{x['gap_pct']:.0f}% | {k(x['km'])} | {x['city']} |")
L.append("\n**Asking far below their comparables**\n")
L.append("| listing | asking EGP | comparable median | under | km | city |\n| --- | --- | --- | --- | --- | --- |")
for x in q10u:
    L.append(f"| {x['name']} | {k(x['price'])} | {k(x['comp_median'])} | {x['gap_pct']:.0f}% | {k(x['km'])} | {x['city']} |")
L.append("\nRead the cheap side as a flag, not a bargain. A price 20% or more under comparable cars usually means something the ad does not "
         "say: accident history, a mileage rollback, a missing service record, an unresolved lien, or a seller who needs the money today. "
         "The list is cars to inspect and ask questions about, not deals to buy unseen.\n")
L.append("Comparables, not a model, because a model that has not seen a rare model will call every rare car mispriced.\n")
L.append("![mispriced](charts/q10_mispriced.png)\n")

L.append("## The price model\n")
L.append("Gradient boosting on log(price), features: year, age, km, brand, model, gearbox, fuel, city. Two honest splits:\n")
L.append(f"- **Brands the model has never seen** (grouped holdout, n={ma['n_test']}): median error {k(ma['median_ae_egp'])} EGP, "
         f"mean error {k(ma['mae_egp'])} EGP, {ma['mape_pct']:.0f}% off on average. This is the hard test and it is weak: "
         f"a brand it never saw (BMW, Cupra, Suzuki) has no price level to learn from.")
L.append(f"- **Unseen models of brands it knows** (5-fold grouped by model, n={mb['n']}): median error {k(mb['median_ae_egp'])} EGP, "
         f"mean error {k(mb['mae_egp'])} EGP, {mb['mape_pct']:.0f}% average error, R2 on log price {mb['r2_log']:.2f}. "
         f"That is the realistic number for the app, where a user picks a brand and model that exist in the data.")
L.append("")
L.append("![model](charts/model_predicted_vs_actual.png)\n")
L.append("The error is large in absolute terms because Egyptian used-car prices are wide and the market is thin per model. "
         "For a price-check tool the median error is the honest headline: half the estimates land within "
         f"{k(mb['median_ae_egp'])} EGP of the asking price.\n")
L.append("## Caveats\n")
L.append("- Asking prices, not sale prices.\n- 1,374 used listings: enough for market-wide averages, thin per model and per fuel type.\n"
         "- Listings are the ones live at scrape time; sold cars are absent, which flatters expensive cars.\n"
         "- Posting dates are the ad's publish date, not when the car was first listed; ads get reposted, so the dates cover about a month.\n"
         "- Coverage is the first page of each brand/model/city filter, not the whole market.\n")
open("ANALYSIS.md", "w").write("\n".join(L))
print("written", len("\n".join(L)))
