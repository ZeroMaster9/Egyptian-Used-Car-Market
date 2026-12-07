"""Tidy the raw Hatla2ee scrape into one analysis-ready CSV.

  python scraper/clean_data.py --raw data/raw/hatla2ee_raw.tsv --out data/hatla2ee_listings_clean.csv
"""
import argparse
import os
import numpy as np
import pandas as pd

COLS = ["id","kind","name","year","km","gearbox","fuel","price","city","url"]

def num(s):
    return pd.to_numeric(s.astype(str).str.replace(r"[^\d.]", "", regex=True).replace("", np.nan),
                         errors="coerce")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/hatla2ee_raw.tsv")
    ap.add_argument("--out", default="data/hatla2ee_listings_clean.csv")
    ap.add_argument("--year", type=int, default=2026)
    ap.add_argument("--dates", default="data/raw/hatla2ee_dates.tsv",
                    help="url -> posted/updated date table from the detail-page pass (optional)")
    ap.add_argument("--sample", default="data/sample_200.csv",
                    help="write a fixed 200-row sample here (empty string to skip)")
    args = ap.parse_args()

    df = pd.read_csv(args.raw, sep="\t", names=COLS, dtype=str, quoting=3, on_bad_lines="skip")
    raw = len(df)
    df = df.drop_duplicates(subset=["id"], keep="first")
    unique = len(df)

    df["price"], df["km"], df["year"] = num(df["price"]), num(df["km"]), num(df["year"])
    df["name"] = df["name"].fillna("").str.strip()
    base = df["name"].str.replace(r"\s*\d{4}$", "", regex=True).str.strip()
    multi = ["Land Rover", "Alfa Romeo", "Aston Martin", "Great Wall", "Mercedes Benz"]
    df["make"] = base.str.split().str[0]
    df["model"] = base.str.split().str[1:].str.join(" ")
    for m in multi:
        hit = base.str.startswith(m)
        df.loc[hit, "make"] = m
        df.loc[hit, "model"] = base[hit].str.slice(len(m)).str.strip()
    df["city"] = df["city"].fillna("").str.strip()
    df["city_name"] = df["city"].str.split(",").str[0].str.strip()
    df["region"] = df["city"].str.split(",").str[-1].str.strip()

    df = df[df["price"].notna() & df["year"].notna() & df["km"].notna()]
    df = df[(df["price"] >= 50000) & (df["price"] <= 60000000)]
    df = df[(df["year"] >= 1990) & (df["year"] <= args.year + 1)]
    df = df[df["km"] <= 900000]
    df = df[df["name"].str.len() > 2]
    df = df[df["gearbox"].isin(["Automatic", "Manual"])]
    df["kind"] = df["kind"].fillna("used")
    df["age"] = args.year - df["year"]
    df = df.reset_index(drop=True)
    for c in ["price", "km", "year", "age"]:
        df[c] = df[c].astype("Int64")

    # posting dates come from a second pass over the detail pages (scraper/fetch_dates_in_browser.js)
    if args.dates and os.path.exists(args.dates):
        dd = pd.read_csv(args.dates, sep="\t", dtype=str).drop_duplicates("url")
        df = df.merge(dd[["url", "posted_date", "updated_date"]], on="url", how="left")
        print(f"dates: {df['posted_date'].notna().sum()} of {len(df)} rows matched")
    else:
        df["posted_date"] = None
        df["updated_date"] = None
    for c in ["posted_date", "updated_date"]:
        df[c] = pd.to_datetime(df[c], errors="coerce").dt.strftime("%Y-%m-%d")

    df.to_csv(args.out, index=False)
    if args.sample:
        df.sample(n=min(200, len(df)), random_state=7).to_csv(args.sample, index=False)
    print(f"raw_rows={raw} unique_ids={unique} kept={len(df)}")
    print(df.isna().sum().to_string())
    print(df["price"].describe(percentiles=[.05, .5, .95]).round(0).to_string())

if __name__ == "__main__":
    main()
