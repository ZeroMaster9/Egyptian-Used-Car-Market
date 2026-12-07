"""EDA for the Egyptian used-car dataset: ten questions, one chart each.

  python analysis.py --csv data/hatla2ee_listings_clean.csv --out charts

Every answer is printed with the number of rows it rests on, and the same numbers
go into ANALYSIS.md.
"""
import argparse, json, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression

plt.rcParams.update({"figure.dpi": 130, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25})
ACC = "#1f6feb"; ACC2 = "#d29922"; GREY = "#8b949e"


def save(fig, out, name):
    path = os.path.join(out, name)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/hatla2ee_listings_clean.csv")
    ap.add_argument("--out", default="charts")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    df = pd.read_csv(a.csv)
    used = df[df["kind"] == "used"].copy()
    used["age"] = used["age"].clip(lower=0)
    N = len(used)
    med = int(used["price"].median())
    res = {"n_used": N, "median_price": med}

    # ---------- when the ads were posted ----------
    if "posted_date" in used.columns and used["posted_date"].notna().any():
        posted = pd.to_datetime(used["posted_date"], errors="coerce")
        updated = pd.to_datetime(used["updated_date"], errors="coerce")
        snap = pd.Timestamp("2026-12-07")
        res["dates"] = {
            "n_with_date": int(posted.notna().sum()), "n_used": int(N),
            "first": str(posted.min().date()), "last": str(posted.max().date()),
            "per_month": {str(k): int(v) for k, v in posted.dt.to_period("M").value_counts().sort_index().items()},
            "median_days_before_snapshot": int((snap - posted).dt.days.median()),
            "share_updated_later_pct": round(float((updated.dt.date > posted.dt.date).mean() * 100), 1),
            "last_two_months_share_pct": round(float((posted > pd.Timestamp("2026-10-31")).mean() * 100), 1),
            "oldest_days": int((snap - posted).dt.days.max()),
        }

    # ---------- Q1 what the average used car costs ----------
    mean_price = float(used["price"].mean())
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.hist(used["price"] / 1e6, bins=60, range=(0, 12), color=ACC, alpha=.85)
    ax.axvline(med / 1e6, color="black", lw=1.4, label=f"median {med/1e6:.2f}M")
    ax.axvline(mean_price / 1e6, color=ACC2, lw=1.4, ls="--", label=f"mean {mean_price/1e6:.2f}M")
    ax.set_xlabel("asking price (M EGP)"); ax.set_ylabel("listings")
    ax.legend(frameon=False)
    ax.set_title(f"Q1  What a used car costs (n={N:,}): median {med/1e6:.2f}M, mean {mean_price/1e6:.2f}M")
    res["q1"] = save(fig, a.out, "q1_price_distribution.png")
    res["q1_stats"] = {"median": med, "mean": int(mean_price), "n": N,
                       "p25": int(used["price"].quantile(.25)), "p75": int(used["price"].quantile(.75)),
                       "over_5m": int((used["price"] > 5e6).sum())}
    res["q1_table"] = {}

    # joint model: log price ~ age + km + make + gearbox + fuel + city
    def design(d):
        X = pd.DataFrame(index=d.index)
        X["age"] = d["age"]; X["km10"] = d["km"] / 10000
        X = pd.concat([X,
                       pd.get_dummies(d["make"], prefix="mk", drop_first=True),
                       pd.get_dummies(d["gearbox"], prefix="gb", drop_first=True),
                       pd.get_dummies(d["fuel"].fillna("unknown"), prefix="fu", drop_first=True),
                       pd.get_dummies(d["city_name"].fillna("unknown"), prefix="ct", drop_first=True)], axis=1)
        return X.astype(float)
    X, y = design(used), np.log(used["price"])
    lr = LinearRegression().fit(X, y)
    coef = dict(zip(X.columns, lr.coef_))
    age_pct = (np.exp(coef["age"]) - 1) * 100
    km_pct = (np.exp(coef["km10"]) - 1) * 100
    res["q2"] = {"age_pct_per_year": round(float(age_pct), 1), "egp_at_median": int(med * age_pct / 100)}
    res["q4"] = {"km_pct_per_10k": round(float(km_pct), 1), "egp_at_median": int(med * km_pct / 100)}
    gb = {k: round(float((np.exp(v) - 1) * 100), 1) for k, v in coef.items() if k.startswith("gb_")}
    fu = {k.replace("fu_", ""): round(float((np.exp(v) - 1) * 100), 1) for k, v in coef.items() if k.startswith("fu_")}
    res["q5_coef"] = gb; res["q6_coef"] = fu

    # ---------- Q2 loss per year ----------
    by_age = used.groupby("age").agg(n=("price", "size"), med=("price", "median"))
    by_age = by_age[by_age["n"] >= 10]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.plot(by_age.index, by_age["med"] / 1e6, "o-", color=ACC)
    ax.set_xlabel("car age (years)"); ax.set_ylabel("median asking price (M EGP)")
    ax.set_title(f"Q2  Price by age: about {abs(age_pct):.1f}% a year, or {abs(med*age_pct/100):,.0f} EGP at the median car")
    res["q2_chart"] = save(fig, a.out, "q2_price_by_age.png")

    # ---------- Q3 makes that hold value best ----------
    rows = []
    for m, g in used.groupby("make"):
        if len(g) >= 25 and g["age"].nunique() >= 4:
            s = LinearRegression().fit(g[["age"]].values, np.log(g["price"]).values).coef_[0]
            rows.append((m, len(g), (np.exp(s) - 1) * 100))
    hold = pd.DataFrame(rows, columns=["make", "n", "pct_per_year"]).sort_values("pct_per_year")
    fig, ax = plt.subplots(figsize=(8, 4))
    cols = [ACC if v > -20 else ACC2 for v in hold["pct_per_year"]]
    ax.barh(hold["make"], hold["pct_per_year"], color=cols)
    ax.set_xlabel("price change per year of age (%)"); ax.set_title("Q3  Value retention by brand (25+ listings; right = holds value)")
    res["q3"] = save(fig, a.out, "q3_value_retention.png")
    res["q3_table"] = {r["make"]: [int(r["n"]), round(r["pct_per_year"], 1)] for _, r in hold.iterrows()}

    # ---------- Q4 mileage ----------
    bands = pd.cut(used["km"], [0, 20000, 50000, 100000, 150000, 200000, 1e9],
                   labels=["0-20k", "20-50k", "50-100k", "100-150k", "150-200k", "200k+"])
    kmb = used.groupby(bands, observed=True).agg(n=("price", "size"), med=("price", "median"))
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.bar(kmb.index.astype(str), kmb["med"] / 1e6, color=ACC)
    for i, (n, v) in enumerate(zip(kmb["n"], kmb["med"])):
        ax.text(i, v / 1e6 + .04, f"n={n}", ha="center", fontsize=8, color=GREY)
    ax.set_xlabel("odometer band (km)"); ax.set_ylabel("median asking price (M EGP)")
    ax.set_title(f"Q4  Mileage: {abs(km_pct):.1f}% per 10,000 km, about {abs(med*km_pct/100):,.0f} EGP at the median")
    res["q4_chart"] = save(fig, a.out, "q4_price_by_mileage.png")

    # ---------- Q5 automatic ----------
    gbstat = used.groupby("gearbox").agg(n=("price", "size"), med=("price", "median"))
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(gbstat.index, gbstat["med"] / 1e6, color=[ACC, ACC2][:len(gbstat)])
    for i, (n, v) in enumerate(zip(gbstat["n"], gbstat["med"])):
        ax.text(i, v / 1e6 + .05, f"n={n}", ha="center", fontsize=9, color=GREY)
    ax.set_ylabel("median asking price (M EGP)"); ax.set_title("Q5  Automatic vs manual (raw medians, no controls)")
    res["q5"] = save(fig, a.out, "q5_gearbox.png")
    res["q5_table"] = {k: [int(v["n"]), int(v["med"])] for k, v in gbstat.iterrows()}

    # ---------- Q6 does fuel change how fast value drops ----------
    fu_stat = used.assign(fuel=used["fuel"].fillna("unknown")).groupby("fuel").agg(
        n=("price", "size"), med=("price", "median"))
    slopes = {}
    for f, g in used.assign(fuel=used["fuel"].fillna("unknown")).groupby("fuel"):
        if len(g) >= 30 and g["age"].nunique() >= 4:
            sl = LinearRegression().fit(g[["age"]].values, np.log(g["price"]).values).coef_[0]
            slopes[f] = (int(len(g)), round(float((np.exp(sl) - 1) * 100), 1))
        else:
            slopes[f] = (int(len(g)), None)
    res["q6_slopes"] = slopes
    res["q6_table"] = {k: [int(v["n"]), int(v["med"])] for k, v in fu_stat.iterrows()}
    order = sorted(slopes.items(), key=lambda x: x[1][0], reverse=True)
    fig, ax = plt.subplots(figsize=(8, 4))
    names = [k for k, _ in order]
    vals = [v[1] if v[1] is not None else 0 for _, v in order]
    cols = [ACC if v[1] is not None else "#c9c9c9" for _, v in order]
    ax.barh(names[::-1], vals[::-1], color=cols[::-1])
    for i, (k_, v) in enumerate(order[::-1]):
        lbl = f"{v[1]:.1f}%/yr  n={v[0]}" if v[1] is not None else f"too few to estimate  n={v[0]}"
        ax.text(0.2, i, lbl, va="center", fontsize=8, color=GREY)
    ax.set_xlabel("price change per year of age (%)")
    ax.set_title("Q6  Does fuel change how fast value drops? (slope of price against age, by fuel)")
    res["q6"] = save(fig, a.out, "q6_fuel_depreciation.png")

    # ---------- Q7 cities ----------
    ct = used.groupby("city_name").agg(n=("price", "size"), med=("price", "median")).query("n >= 20").sort_values("med")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(ct.index, ct["med"] / 1e6, color=ACC)
    for i, (n, v) in enumerate(zip(ct["n"], ct["med"])):
        ax.text(v / 1e6 + .03, i, f"n={n}", va="center", fontsize=8, color=GREY)
    ax.set_xlabel("median asking price (M EGP)"); ax.set_title("Q7  Cheapest cities for used cars (20+ listings)")
    res["q7"] = save(fig, a.out, "q7_price_by_city.png")
    res["q7_table"] = {k: [int(v["n"]), int(v["med"])] for k, v in ct.iterrows()}

    # ---------- Q8 what the money buys ----------
    bands8 = [(500000, .12), (1000000, .10), (2000000, .10)]
    out8 = []
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    for ax, (budget, tol) in zip(axes, bands8):
        sel = used[(used["price"] >= budget * (1 - tol)) & (used["price"] <= budget * (1 + tol))]
        if len(sel) < 5:
            ax.set_title(f"{budget/1e6:g}M EGP: only {len(sel)} listings"); ax.axis("off")
            out8.append({"budget": budget, "n": len(sel)}); continue
        top = sel["make"].value_counts().head(5)
        ax.barh(top.index[::-1], top.values[::-1], color=ACC)
        ax.set_title(f"{budget/1e6:g}M EGP\nn={len(sel)}, median age {sel['age'].median():.0f}y, {sel['km'].median():,.0f} km", fontsize=9)
        out8.append({"budget": budget, "n": int(len(sel)), "age": float(sel["age"].median()),
                     "km": int(sel["km"].median()), "top_makes": top.index.tolist()})
    fig.suptitle("Q8  What 500k, 1M and 2M EGP buy today (top makes in each band)", y=1.02)
    res["q8"] = save(fig, a.out, "q8_budget_bands.png"); res["q8_table"] = out8

    # ---------- Q9 most listed models ----------
    md = used.groupby(["make", "model"]).agg(n=("price", "size"), med=("price", "median")).query("n >= 8").sort_values("n", ascending=False).head(12)
    labels = [f"{m} {mo}" for m, mo in md.index]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.bar(labels, md["n"], color=ACC)
    for i, v in enumerate(md["med"]):
        ax.text(i, md["n"].iloc[i] + .3, f"{v/1e6:.2f}M", ha="center", fontsize=8, color=GREY)
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    ax.set_ylabel("listings"); ax.set_title("Q9  Most listed models (labels show median price, M EGP)")
    res["q9"] = save(fig, a.out, "q9_top_models.png")
    res["q9_table"] = {f"{m} {mo}": [int(v["n"]), int(v["med"])] for (m, mo), v in md.iterrows()}

    # ---------- price model + Q10 overpriced ----------
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.model_selection import GroupShuffleSplit, GroupKFold
    feats = ["year", "km", "age", "make", "model", "gearbox", "fuel", "city_name"]
    d = used.copy(); d["fuel"] = d["fuel"].fillna("unknown"); d["city_name"] = d["city_name"].fillna("unknown")
    cats = ["make", "model", "gearbox", "fuel", "city_name"]
    Xm = d[feats].copy()
    for c in cats:
        Xm[c] = Xm[c].astype("category")
    cat_idx = [feats.index(c) for c in cats]

    def fit_predict(tr, te):
        m = HistGradientBoostingRegressor(categorical_features=cat_idx, max_iter=400,
                                          learning_rate=.06, random_state=42)
        m.fit(Xm.iloc[tr], np.log(d["price"].iloc[tr]))
        return m, np.exp(m.predict(Xm.iloc[te]))

    # A: makes the model has never seen (the honest generalisation test)
    gss = GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42)
    trA, teA = next(gss.split(Xm, d["price"], groups=d["make"]))
    _, predA = fit_predict(trA, teA)
    actA = d["price"].iloc[teA].values
    maeA = float(np.mean(np.abs(predA - actA))); mdaeA = float(np.median(np.abs(predA - actA)))
    mapeA = float(np.mean(np.abs(predA - actA) / actA) * 100)

    # B: unseen models of makes it knows, out of fold - used for the overpriced list
    oof = np.full(len(d), np.nan)
    for tr, te in GroupKFold(n_splits=5).split(Xm, groups=d["model"]):
        _, p = fit_predict(tr, te); oof[te] = p
    mask = ~np.isnan(oof)
    actB = d["price"].values[mask]; predB = oof[mask]
    maeB = float(np.mean(np.abs(predB - actB))); mdaeB = float(np.median(np.abs(predB - actB)))
    mapeB = float(np.mean(np.abs(predB - actB) / actB) * 100)
    r2B = float(1 - np.sum((np.log(predB) - np.log(actB)) ** 2) / np.sum((np.log(actB) - np.log(actB).mean()) ** 2))
    res["model"] = {"A_unseen_makes": {"n_test": int(len(teA)), "mae_egp": int(maeA), "median_ae_egp": int(mdaeA),
                                       "mape_pct": round(mapeA, 1), "unseen_makes": sorted(set(d["make"].iloc[teA]) - set(d["make"].iloc[trA]))[:12]},
                    "B_unseen_models": {"n": int(mask.sum()), "mae_egp": int(maeB), "median_ae_egp": int(mdaeB),
                                        "mape_pct": round(mapeB, 1), "r2_log": round(r2B, 3)}}

    fig, ax = plt.subplots(figsize=(5.8, 5))
    ax.scatter(actB / 1e6, predB / 1e6, s=12, alpha=.55, color=ACC)
    lim = max(actB.max(), predB.max()) / 1e6 * 1.05
    ax.plot([0, lim], [0, lim], "--", color=GREY, lw=1)
    ax.set_xlabel("asking price (M EGP)"); ax.set_ylabel("predicted (M EGP)")
    ax.set_title(f"Price model, unseen models of known makes\nmedian error {mdaeB:,.0f} EGP, R2(log) {r2B:.2f}", fontsize=10)
    res["model_chart"] = save(fig, a.out, "model_predicted_vs_actual.png")

    # comparable-based mispricing, both directions: same make+model, age within 2 years, 5+ comps
    comp = []
    for (mk_, md_), g in used.groupby(["make", "model"]):
        if len(g) < 6:
            continue
        for i, r in g.iterrows():
            peers = g[(g["age"] - r["age"]).abs() <= 2].drop(index=i)
            if len(peers) < 5:
                continue
            med_c = peers["price"].median()
            comp.append({"name": r["name"], "price": int(r["price"]), "comps": int(len(peers)),
                         "comp_median": int(med_c), "gap_pct": round((r["price"] / med_c - 1) * 100, 1),
                         "km": int(r["km"]), "city": r["city"], "url": r["url"]})
    compdf = pd.DataFrame(comp)
    cols_q10 = ["name", "price", "comp_median", "gap_pct", "km", "city", "comps"]
    over = compdf[compdf["gap_pct"] >= 20].sort_values("gap_pct", ascending=False)
    under = compdf[compdf["gap_pct"] <= -20].sort_values("gap_pct")
    n_over, n_under = int(len(over)), int(len(under))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1, 1.5]})
    ax1.hist(compdf["gap_pct"], bins=50, color=GREY, alpha=.55)
    ax1.axvline(0, color="black", lw=.8)
    ax1.axvspan(20, max(compdf["gap_pct"].max(), 21), color=ACC2, alpha=.12)
    ax1.axvspan(min(compdf["gap_pct"].min(), -21), -20, color=ACC, alpha=.12)
    ax1.set_xlabel("asking price vs comparable listings (%)"); ax1.set_ylabel("listings")
    ax1.set_title(f"n={len(compdf)}; {n_over} ask 20%+ over, {n_under} ask 20%+ under", fontsize=10)
    over_u, under_u = over.drop_duplicates("name"), under.drop_duplicates("name")
    ex = pd.concat([under_u.head(8), over_u.head(8)]).sort_values("gap_pct")
    ax2.barh([n[:32] for n in ex["name"]], ex["gap_pct"],
             color=[ACC if v < 0 else ACC2 for v in ex["gap_pct"]])
    lo, hi = min(ex["gap_pct"].min(), -21), max(ex["gap_pct"].max(), 21)
    ax2.set_xlim(lo - 16, hi + 16)
    for i, (v, c) in enumerate(zip(ex["gap_pct"], ex["comps"])):
        ax2.text(v + (1.5 if v > 0 else -1.5), i, f"{v:+.0f}%  n={c}", va="center",
                 ha="left" if v > 0 else "right", fontsize=7.5, color=GREY)
    ax2.axvline(0, color="black", lw=.8)
    ax2.set_xlabel("gap to comparable median (%)")
    ax2.set_title("Widest gaps, 8 each side (n = comparables used)", fontsize=10)
    fig.suptitle("Q10  Which listings look mispriced for their age and mileage", y=1.01)
    res["q10"] = save(fig, a.out, "q10_mispriced.png")
    res["q10_n_comparable"] = int(len(compdf))
    res["q10_n_over20"] = n_over
    res["q10_n_under20"] = n_under
    res["q10_median_gap_pct"] = round(float(compdf["gap_pct"].median()), 1)
    res["q10_over_table"] = over.drop_duplicates("name")[cols_q10].head(8).to_dict("records")
    res["q10_under_table"] = under.drop_duplicates("name")[cols_q10].head(8).to_dict("records")

    with open(os.path.join(a.out, "..", "analysis_results.json"), "w") as f:
        json.dump(res, f, indent=2, default=str)
    print(json.dumps({k: res[k] for k in ["n_used", "median_price", "q2", "q4", "q5_coef", "q6_coef", "model",
                                          "q10_n_comparable", "q10_n_over20", "q10_n_under20", "q10_median_gap_pct"]}, indent=2, default=str))
    print("\nq10 over:", json.dumps(res["q10_over_table"], indent=1)[:900])
    print("\nq10 under:", json.dumps(res["q10_under_table"], indent=1)[:900])


if __name__ == "__main__":
    main()
