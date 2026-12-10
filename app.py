"""Is this used car price fair?

A small app over the Hatla2ee snapshot in data/: put in a car's details and its
asking price, and get a verdict with the reasons in two versions - plain words
for anyone, and the model's own numbers for the analyst.

    streamlit run app.py
"""

import numpy as np
import pandas as pd
import streamlit as st

from price_model import CURRENT_YEAR, PriceModel, load_used_cars
from trims_data import TRIM_MAP

st.set_page_config(page_title="Used car price check", page_icon="🚗", layout="centered")

# Gap between the asking price and the model's expected price, low to high.
VERDICT_BANDS = [
    (-1.00, "#0b6b3a", "Good price", "Cheaper than similar cars ask."),
    (-0.10, "#1f6feb", "Fair price", "About what similar cars ask."),
    (0.10, "#8a5a00", "A bit high", "Above what similar cars ask."),
    (0.25, "#a12622", "Overpriced", "Well above what similar cars ask."),
]
CHEAP_WARNING = -0.25
# How each label reads inside the sentence "so the price is ...".
VERDICT_PHRASE = {
    "Good price": "good value",
    "Fair price": "fair",
    "A bit high": "a bit high",
    "Overpriced": "overpriced",
    "Suspiciously cheap": "suspiciously cheap",
}


@st.cache_resource(show_spinner="Fitting the price model on 1,374 listings...")
def get_model():
    frame = load_used_cars()
    return frame, PriceModel().fit_with_error_range(frame)


def verdict_for(gap_pct: float):
    """Colour, label and one-line note for a gap between asking and expected price."""
    if gap_pct <= CHEAP_WARNING:
        return ("#7a3ea8", "Suspiciously cheap",
                "Far below what similar cars ask. That is usually a warning sign, not a bargain.")
    chosen = VERDICT_BANDS[0]
    for band in VERDICT_BANDS:
        if gap_pct > band[0]:
            chosen = band
    return chosen[1], chosen[2], chosen[3]


def egp(value: float) -> str:
    return f"{value:,.0f} EGP"


def trims_in_data(frame: pd.DataFrame) -> dict:
    """Trims per model, read from the listing titles.

    The snapshot carries no trim column and the site's listing pages show only
    brand, model, condition and colour, so this comes out empty for now. When a
    title does carry extra words, they become that model's trim options.
    """
    import re

    out = {}
    for (make, model), rows in frame.groupby(["make", "model"]):
        found = set()
        for name in rows["name"].astype(str):
            rest = name.replace(make, " ").replace(model, " ")
            rest = re.sub(r"\b(19|20)\d{2}\b", " ", rest)
            found.update(w for w in re.findall(r"[A-Za-z][A-Za-z\-]{2,}", rest))
        if found:
            out[f"{make}|{model}"] = sorted(found)
    return out


def trim_options(brand: str, model: str, from_titles: dict) -> list:
    """Trim names for one model: the published ones first, then any seen in titles."""
    key = f"{brand}|{model}"
    out = list(TRIM_MAP.get(key, []))
    seen = {t.lower() for t in out}
    for name in from_titles.get(key, []):
        if name.lower() not in seen:
            out.append(name)
            seen.add(name.lower())
    return out


def comparables(frame: pd.DataFrame, make: str, model: str, year: int, km: float, k: int = 6):
    """Closest real listings: the same model first, then the same brand."""
    pool = frame[(frame["make"] == make) & (frame["model"] == model)].copy()
    label = "the same model"
    if len(pool) < 3:
        pool = frame[frame["make"] == make].copy()
        label = f"other {make} cars, because this model has fewer than three listings"
    if pool.empty:
        return pool, label
    age0 = max(CURRENT_YEAR - year, 0)
    pool["distance"] = (pool["age0"] - age0).abs() * 2.0 + (pool["km"] - km).abs() / 25000.0
    return pool.nsmallest(k, "distance"), label


def main() -> None:
    """Draw the page. Streamlit re-runs this on every change."""
    frame, model = get_model()
    trims = trims_in_data(frame)

    makes = sorted(frame["make"].unique())
    models_by_make = {
        make: frame[frame["make"] == make]["model"].value_counts().index.tolist() for make in makes
    }

    st.markdown("## Is this used car price fair?")
    st.caption(
        "1,374 used-car listings from Hatla2ee Egypt, 7 December 2026. These are asking prices, "
        "not sale prices, so leave room to negotiate."
    )

    with st.container(border=True):
        brand = st.selectbox("Brand", makes, index=makes.index("Toyota") if "Toyota" in makes else 0)
        other = "Other model (not in our listings)"
        choice = st.selectbox("Model", models_by_make[brand] + [other], index=0)
        if choice == other:
            typed = st.text_input("Model name", placeholder="e.g. Tipo").strip()
            car_model = next((m for m in models_by_make[brand] if m.lower() == typed.lower()), typed)
        else:
            car_model = choice

        options = trim_options(brand, car_model, trims)
        other = "Other (type it)"
        trim = ""
        if options:
            pick = st.selectbox("الفئة (trim)", ["Not sure"] + options + [other], index=0)
            if pick == other:
                trim = st.text_input("Trim name", placeholder="e.g. Baseline / Topline").strip()
            elif pick != "Not sure":
                trim = pick
        else:
            trim = st.text_input("الفئة (trim), if you know it",
                                 placeholder="e.g. Baseline / Topline").strip()
        trim_note = ("The listings we scraped do not record the trim, so it shows here but does "
                     "not move the estimate yet. The names in the list are the ones the maker uses "
                     "in Egypt today, so pick Other if your car's trim is not there.")

        # Every model year from 2000 to 2027, whether or not the snapshot has one.
        years = list(range(2027, 1999, -1))
        year = st.selectbox("Year", years, index=years.index(2021))
        km = st.number_input("Kilometres driven", min_value=0, max_value=900000,
                             value=120000, step=5000, format="%d")
        gearbox = st.radio("Gearbox", ["Automatic", "Manual"], horizontal=True)
        fuels = ["Benzine", "Diesel", "Natural Gas", "Hybrid", "Electric"]
        fuel = st.selectbox("Fuel", fuels, index=0)
        regions = frame["region"].value_counts().index.tolist()
        region = st.selectbox("Where the car is (governorate)", regions,
                              index=regions.index("Cairo") if "Cairo" in regions else 0)
        asking = st.number_input("Asking price (EGP)", min_value=50000, max_value=60000000,
                                 value=1250000, step=25000, format="%d")

    if trim_note:
        st.caption(trim_note)

    if not car_model:
        st.info("Type the model name to get an estimate.")
        st.stop()

    same_model = frame[(frame["make"] == brand) & (frame["model"] == car_model)]
    n_model = len(same_model)
    n_pair = int((same_model["year"] == year).sum())
    n_year = int((frame["year"] == year).sum())
    coverage = []
    if n_model == 0:
        coverage.append(
            f"No {brand} {car_model} in the 7 December snapshot, so the price level comes from "
            f"{brand} cars in general plus your year and mileage. Treat this one as a rough guide."
        )
    elif n_model < 5:
        coverage.append(
            f"Only {n_model} {brand} {car_model} listings in the snapshot, so the estimate leans "
            f"on the {brand} average."
        )
    if n_model and n_pair == 0:
        coverage.append(
            f"No {car_model} from {year} in the snapshot: the age effect for that year comes from "
            f"the rest of the market."
        )
    if n_year == 0:
        coverage.append(
            f"No cars from {year} at all in the snapshot, so the age curve there is extrapolated "
            f"from the years around it."
        )
    elif n_year < 20:
        coverage.append(
            f"Only {n_year} cars from {year} in the snapshot, so the age curve for that year is thin."
        )
    for line in coverage:
        st.caption(line)

    result = model.explain(brand, car_model, year, km, gearbox, fuel, region)
    expected = result["price"]
    low, high = model.interval(expected)
    gap = asking - expected
    gap_pct = gap / expected
    colour, label, note = verdict_for(gap_pct)
    side = "above" if gap_pct > 0 else "below"
    trim_text = f" {trim}" if trim else ""

    st.markdown(
        f"""
    <div style="border-radius:14px;padding:18px 18px 14px;margin:6px 0 4px;
                background:{colour}12;border:1px solid {colour}55;">
      <div style="font-size:0.82rem;letter-spacing:0.04em;text-transform:uppercase;color:#666;">
        Verdict for {year} {brand} {car_model}{trim_text}, {int(km):,} km, {gearbox.lower()}, {fuel.lower()}
      </div>
      <div style="font-size:1.9rem;font-weight:700;color:{colour};line-height:1.2;margin:4px 0 2px;">
        {label}
      </div>
      <div style="font-size:1.02rem;color:#222;">
        The seller asks <b>{egp(asking)}</b>. A car like this usually asks
        <b>{egp(expected)}</b>, so this is <b>{abs(gap_pct):.0%} {side}</b>
        ({egp(abs(gap))} {side} the usual price).
      </div>
      <div style="font-size:0.9rem;color:#555;margin-top:6px;">
        Most cars like this one go for {egp(low)} to {egp(high)}. {note}
      </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # --------------------------------------------------------------- part one
    st.subheader("Part 1 · Why, in plain words")
    st.caption("For anyone at the desk. No data knowledge needed.")

    by_field = {line["field"]: line for line in result["lines"]}
    typical_age = model.typical["age0"]
    years_old = max(CURRENT_YEAR - year, 0)
    km_per_year = km / max(years_old, 1)
    yearly_drop = -(model._ridge.coef_[0] + 2 * model._ridge.coef_[1] * typical_age / 100.0)


    def money(line: dict) -> str:
        return egp(abs(line["egp"]))


    def direction(line: dict) -> str:
        return "adds" if line["egp"] > 0 else "takes off"


    plain = []
    car_effect = sum(line["log_effect"] for line in result["lines"] if line["field"] in ("brand", "model"))
    car_egp = sum(line["egp"] for line in result["lines"] if line["field"] in ("brand", "model"))
    car_pct = np.exp(car_effect) - 1
    if n_model == 0:
        plain.append(
            f"It is a {brand} {car_model}, and we have no {car_model} listings to compare with, so "
            f"the price level comes from {brand} cars in general: about {egp(abs(car_egp))} "
            f"{'above' if car_egp > 0 else 'below'} the average car here.")
    elif car_pct > 0.25:
        plain.append(
            f"It is a {brand} {car_model}. That model asks much more than the average car in this "
            f"market, about {egp(abs(car_egp))} more, so the estimate starts high.")
    elif car_pct > 0.05:
        plain.append(
            f"It is a {brand} {car_model}. That model asks a bit more than the average car, about "
            f"{egp(abs(car_egp))} more.")
    elif car_pct > -0.05:
        plain.append(
            f"It is a {brand} {car_model}, about the same price level as the average car here.")
    else:
        plain.append(
            f"It is a {brand} {car_model}. That model asks less than the average car, about "
            f"{egp(abs(car_egp))} less.")

    age_line = by_field["age"]
    if abs(age_line["egp"]) < 5000:
        plain.append(
            f"It is a {year} car, {years_old} years old, the typical age in this market, so the age "
            f"does not move the price either way.")
    else:
        plain.append(
            f"It is a {year} car, {years_old} years old. Cars lose about {yearly_drop:.0%} of their "
            f"value for every year of age, so the age alone {direction(age_line)} about "
            f"{money(age_line)} against a typical {typical_age:.0f}-year-old.")

    km_line = by_field["km"]
    if km > model.typical["km"] * 1.15:
        plain.append(
            f"It has {int(km):,} km on it, well above the usual {int(model.typical['km']):,}. "
            f"High mileage {direction(km_line)} about {money(km_line)}: in this market age costs more "
            f"than kilometres do.")
    elif km < model.typical["km"] * 0.85:
        plain.append(
            f"It has {int(km):,} km on it, low for its age against the usual "
            f"{int(model.typical['km']):,}. That {direction(km_line)} about {money(km_line)}.")
    else:
        plain.append(
            f"It has {int(km):,} km on it, about the usual {int(model.typical['km']):,}, so mileage "
            f"barely moves the price.")

    usage_line = by_field["usage"]
    plain.append(
        f"That is about {km_per_year:,.0f} km a year, "
        f"{'more' if km_per_year > model.typical['kmpy'] else 'less'} than the usual "
        f"{model.typical['kmpy']:,.0f}, which {direction(usage_line)} about {money(usage_line)}.")

    gearbox_line = by_field["gearbox"]
    if abs(gearbox_line["egp"]) >= 5000:
        plain.append(
            f"It has {'an' if gearbox[0].lower() in 'aeiou' else 'a'} {gearbox.lower()} gearbox, which "
            f"{direction(gearbox_line)} about {money(gearbox_line)}.")

    fuel_line = by_field["fuel"]
    if abs(fuel_line["egp"]) >= 5000:
        plain.append(
            f"It runs on {fuel.lower()} instead of petrol, which {direction(fuel_line)} about "
            f"{money(fuel_line)}.")

    location_line = by_field["location"]
    if abs(location_line["egp"]) >= 20000:
        plain.append(
            f"It is in {region}, which {direction(location_line)} about {money(location_line)} "
            f"compared with the country average.")

    for sentence in plain:
        st.markdown(f"- {sentence}")

    trim_sentence = (
        f" The {trim} trim is not in the price yet: the listings we scraped do not record trims, "
        f"so this is the estimate for the model as a whole."
        if trim else ""
    )
    st.markdown(
        f"**What this means:** put together, a car like this should ask about **{egp(expected)}**. "
        f"The seller wants {egp(asking)}, which is {abs(gap_pct):.0%} {side} that, so the price is "
        f"**{VERDICT_PHRASE.get(label, label.lower())}**. {note}{trim_sentence}"
    )

    # --------------------------------------------------------------- part two
    st.subheader("Part 2 · Why, with the numbers")
    st.caption("For the analyst. Field names, entered values and each field's effect.")

    metrics = model.metrics
    st.markdown(
        f"""
    **How the estimate is made.** A ridge regression on the log asking price, fitted on
    {model.train_rows:,} used-car listings from the 7 December 2026 snapshot. Age, mileage,
    mileage per year, gearbox and fuel enter directly. Brand, model and location enter as
    smoothed target encodings (a brand needs about five listings before its own average
    outweighs the market average). Every car is scored against a typical car: 5 years old,
    95,000 km, automatic, petrol, average brand and model, average location, which the
    market prices at {egp(model.baseline_price)}.

    **How well it does.** Cross-validated on a random split: median error
    {metrics['median_ape']:.1%}, mean absolute error {egp(metrics['mae'])},
    R² on log price {metrics['r2_log']:.3f}, {metrics['within_15pct']:.0%} of cars within ±15%
    and {metrics['within_25pct']:.0%} within ±25%. Split by brand instead, so the test cars
    come from brands the model has not seen, the median error rises to
    {model.metrics_by_make['median_ape']:.0%}: a brand new to the data is a weak spot.
    """
    )

    if n_model == 0:
        st.markdown(
            f"*{brand} {car_model} has no listings in the snapshot, so its model encoding falls "
            f"back to the market average and the estimate rests on the brand, age and mileage.*"
        )
    st.markdown(
        "**From the typical car to this one.** Each line is that field's effect; the EGP column "
        f"walks from {egp(model.baseline_price)} to {egp(expected)}, so it adds up."
    )
    for line in sorted(result["lines"], key=lambda r: -abs(r["egp"])):
        st.markdown(
            f"**{line['label']}** &nbsp;·&nbsp; {line['entered']} &nbsp;·&nbsp; typical: "
            f"{line['typical']} &nbsp;·&nbsp; **{line['egp']:+,.0f} EGP** "
            f"({line['pct']:+.1%} on its own)",
            unsafe_allow_html=True,
        )

    st.caption(
        f"Predicted {egp(expected)} against the typical car at {egp(model.baseline_price)}: "
        f"a {expected - model.baseline_price:+,.0f} EGP gap. The last column is each field measured "
        "on its own, with the others left at the typical car; those percentages multiply out to the "
        "predicted price. The price range comes from the spread of held-out errors (10th to 90th "
        "percentile), not from the model alone."
    )

    # --------------------------------------------------------------- comparables
    st.subheader("Real cars for sale now")
    st.caption("The closest listings in the snapshot. Asking prices, not sale prices.")
    near, near_label = comparables(frame, brand, car_model, year, km)
    if near.empty:
        st.write("No comparable listings in this snapshot.")
    else:
        header = "| Year | Km | Area | Asking |\n|---|---|---|---|\n"
        rows = "".join(
            f"| [{int(r.year)}]({r.url}) | {int(r.km):,} | {r.city_name} | {r.price:,.0f} |\n"
            for r in near.itertuples()
        )
        st.markdown(header + rows)
        median_near = near["price"].median()
        cheaper = int((near["price"] < asking).sum())
        st.caption(
            f"Tap a year to open the listing. These {len(near)} ask a median of {egp(median_near)}, "
            f"and {cheaper} of {len(near)} ask less than {egp(asking)}."
        )

    st.caption(
        "Caveats: asking prices with room to negotiate; the crawl sees the first page of each "
        "brand and city rather than the whole market; a very low price is a reason to inspect the "
        "car (accident history, rolled-back odometer, missing papers), not a bargain."
    )


if __name__ == "__main__":
    main()
