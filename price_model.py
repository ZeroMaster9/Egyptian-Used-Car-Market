"""Price model for the Egyptian used-car market.

Fits an asking-price model on the cleaned Hatla2ee snapshot and explains every
prediction one field at a time, so the app can tell a buyer whether a price is
good or bad and why.

The model is a ridge regression on log(price). Brand, model and location enter
as smoothed target encodings, so a brand with five listings is pulled towards
the market average instead of being trusted on its own. Everything else (age,
mileage, gearbox, fuel) enters directly.

Run it to print the scores:

    python price_model.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold, KFold

DATA_PATH = "data/hatla2ee_listings_clean.csv"
CURRENT_YEAR = 2026

# Smoothing weight for the target encodings: a category needs about this many
# listings before its own average outweighs the market average.
SMOOTHING = 5.0

# Fields the app asks for, in the order the explanation shows them.
FIELD_LABELS = {
    "age": "Year",
    "km": "Kilometres",
    "usage": "Kilometres per year",
    "gearbox": "Gearbox",
    "fuel": "Fuel",
    "brand": "Brand",
    "model": "Model",
    "location": "Location",
}


def load_used_cars(path: str = DATA_PATH) -> pd.DataFrame:
    """Read the cleaned snapshot and keep only the used-car listings."""
    df = pd.read_csv(path)
    df = df[df["kind"] == "used"].copy()
    df["fuel"] = df["fuel"].fillna("Unknown")
    df["region"] = df["region"].fillna("Unknown")
    df["age0"] = df["age"].clip(lower=0)
    df["kmpy"] = df["km"] / df["age0"].clip(lower=1)
    df["modelkey"] = df["make"].astype(str) + "|" + df["model"].astype(str)
    return df.reset_index(drop=True)


def _smoothed_means(keys: pd.Series, target: np.ndarray, weight: float):
    """Mean log price per category, pulled towards the overall mean."""
    frame = pd.DataFrame({"k": keys.values, "y": target})
    grouped = frame.groupby("k")["y"]
    means, counts = grouped.mean(), grouped.size()
    overall = float(target.mean())
    smoothed = (means * counts + overall * weight) / (counts + weight)
    return smoothed.to_dict(), overall


class PriceModel:
    """Asking-price model with a per-field explanation of every prediction."""

    def __init__(self, alpha: float = 1.0, smoothing: float = SMOOTHING):
        self.alpha = alpha
        self.smoothing = smoothing

    # ---------------------------------------------------------------- fitting

    def fit(self, df: pd.DataFrame) -> "PriceModel":
        target = np.log(df["price"].values)
        self._fit_encoders(df, target)

        design, self._groups = self._design(df)
        self._ridge = Ridge(alpha=self.alpha).fit(design, target)

        self.baseline_price = float(np.exp(self._ridge.predict(self._baseline_row().reshape(1, -1))[0]))
        self.field_labels = FIELD_LABELS
        self.train_rows = len(df)
        self._set_baseline_factors()
        return self

    def _fit_encoders(self, df: pd.DataFrame, target: np.ndarray) -> None:
        self.make_te, self.overall_log = _smoothed_means(df["make"], target, self.smoothing)
        self.model_te, _ = _smoothed_means(df["modelkey"], target, self.smoothing)
        self.region_te, _ = _smoothed_means(df["region"], target, self.smoothing)
        self.makes = sorted(df["make"].unique())
        self.fuels = ["Diesel", "Electric", "Hybrid", "Natural Gas", "Unknown"]  # Benzine is the reference
        self.reference_make = self.makes[0]
        # Typical car, used as the "compared with" point in the explanation.
        self.typical = {
            "age0": float(df["age0"].median()),
            "km": float(df["km"].median()),
            "auto": 1.0 if (df["gearbox"] == "Automatic").mean() >= 0.5 else 0.0,
            "fuel": "Benzine",
        }
        self.typical["kmpy"] = self.typical["km"] / max(self.typical["age0"], 1.0)
        # Average brand / model / location, so their effects read "against the average".
        self.mean_make_te = float(np.mean([self.make_te.get(m, self.overall_log) for m in df["make"]]))
        self.mean_model_te = float(np.mean([self.model_te.get(k, self.overall_log) for k in df["modelkey"]]))
        self.mean_region_te = float(np.mean([self.region_te.get(r, self.overall_log) for r in df["region"]]))
        self.mean_make_dummies = {
            make: float((df["make"] == make).mean()) for make in self.makes[1:]
        }

    # ------------------------------------------------------------- design rows

    def _row_values(self, make: str, model: str, year: int, km: float,
                    gearbox: str, fuel: str, region: str) -> dict:
        age0 = max(CURRENT_YEAR - int(year), 0)
        return {
            "age0": float(age0),
            "km": float(km),
            "kmpy": float(km) / max(age0, 1),
            "auto": 1.0 if gearbox == "Automatic" else 0.0,
            "fuel": fuel,
            "make": make,
            "modelkey": f"{make}|{model}",
            "region": region,
        }

    def _vector(self, values: dict) -> np.ndarray:
        """Turn one car's values into the design row the ridge model expects."""
        cols = [
            values["age0"],
            values["age0"] ** 2 / 100.0,
            np.log1p(values["km"]),
            values["kmpy"] / 1000.0,
            values["auto"],
        ]
        cols += [1.0 if values["fuel"] == f else 0.0 for f in self.fuels]
        cols.append(self.make_te.get(values["make"], self.overall_log))
        cols += [1.0 if values["make"] == m else 0.0 for m in self.makes[1:]]
        cols.append(self.model_te.get(values["modelkey"], self.overall_log))
        cols.append(self.region_te.get(values["region"], self.overall_log))
        return np.array(cols, dtype=float)

    def _design(self, df: pd.DataFrame) -> tuple[np.ndarray, dict]:
        rows = [self._vector(self._row_values(r.make, r.model, r.year, r.km,
                                             r.gearbox, r.fuel, r.region))
                for r in df.itertuples()]
        design = np.vstack(rows)
        groups = self._group_slices(len(design[0]))
        return design, groups

    def _group_slices(self, width: int) -> dict:
        """Column ranges per explained field, matching _vector's layout."""
        n_fuel = len(self.fuels)
        n_make = len(self.makes) - 1
        start = 0
        out = {}
        out["age"] = slice(start, start + 2); start += 2
        out["km"] = slice(start, start + 1); start += 1
        out["usage"] = slice(start, start + 1); start += 1
        out["gearbox"] = slice(start, start + 1); start += 1
        out["fuel"] = slice(start, start + n_fuel); start += n_fuel
        out["brand"] = slice(start, start + 1 + n_make); start += 1 + n_make
        out["model"] = slice(start, start + 1); start += 1
        out["location"] = slice(start, start + 1); start += 1
        assert start == width, "design width does not match the field layout"
        return out

    def _baseline_row(self) -> np.ndarray:
        typical = self.typical
        values = {
            "age0": typical["age0"],
            "km": typical["km"],
            "kmpy": typical["kmpy"],
            "auto": typical["auto"],
            "fuel": typical["fuel"],
            "make": None,
            "modelkey": None,
            "region": None,
        }
        cols = [
            values["age0"],
            values["age0"] ** 2 / 100.0,
            np.log1p(values["km"]),
            values["kmpy"] / 1000.0,
            values["auto"],
        ]
        cols += [1.0 if values["fuel"] == f else 0.0 for f in self.fuels]
        cols.append(self.mean_make_te)
        cols += [self.mean_make_dummies.get(m, 0.0) for m in self.makes[1:]]
        cols.append(self.mean_model_te)
        cols.append(self.mean_region_te)
        return np.array(cols, dtype=float)

    def _set_baseline_factors(self) -> None:
        """Price of the typical car, and the model's own average effects."""
        self.baseline_vector = self._baseline_row()
        self.baseline_log_price = float(self._ridge.predict(self.baseline_vector.reshape(1, -1))[0])

    # -------------------------------------------------------------- predicting

    def predict_price(self, make: str, model: str, year: int, km: float,
                      gearbox: str, fuel: str, region: str) -> float:
        values = self._row_values(make, model, year, km, gearbox, fuel, region)
        return float(np.exp(self._ridge.predict(self._vector(values).reshape(1, -1))[0]))

    def explain(self, make: str, model: str, year: int, km: float,
                gearbox: str, fuel: str, region: str) -> dict:
        """Predicted price, the typical car's price, and one line per field.

        Each line holds the field's own effect in log price (`log_effect`, `pct`)
        and its share of the walk from the typical car's price to this car's
        price (`egp`). The EGP figures add up to the gap; the percentages are
        each field measured on its own.
        """
        values = self._row_values(make, model, year, km, gearbox, fuel, region)
        vector = self._vector(values)
        log_price = float(self._ridge.predict(vector.reshape(1, -1))[0])
        price = float(np.exp(log_price))
        coefs = self._ridge.coef_
        diff = vector - self.baseline_vector

        entered = {
            "age": f"{int(year)} ({values['age0']:.0f} years old)",
            "km": f"{int(km):,} km",
            "usage": f"{values['kmpy']:,.0f} km/year",
            "gearbox": gearbox,
            "fuel": fuel,
            "brand": make,
            "model": model,
            "location": region,
        }
        typical = {
            "age": f"{CURRENT_YEAR - int(self.typical['age0'])} ({self.typical['age0']:.0f} years old)",
            "km": f"{int(self.typical['km']):,} km",
            "usage": f"{self.typical['kmpy']:,.0f} km/year",
            "gearbox": "Automatic" if self.typical["auto"] else "Manual",
            "fuel": self.typical["fuel"],
            "brand": "the average brand",
            "model": "the average model",
            "location": "the average location",
        }

        lines = []
        for field, sl in self._groups.items():
            log_effect = float(np.dot(coefs[sl], diff[sl]))
            lines.append({
                "field": field,
                "label": self.field_labels[field],
                "entered": entered[field],
                "typical": typical[field],
                "log_effect": log_effect,
                "pct": float(np.exp(log_effect) - 1),
            })
        lines.sort(key=lambda r: r["log_effect"], reverse=True)
        # Walk from the typical car's price to this car's price one field at a
        # time, so the EGP figures add up to the gap exactly.
        running = self.baseline_price
        for line in lines:
            step = running * (float(np.exp(line["log_effect"])) - 1)
            line["egp"] = step
            running += step
        return {"price": price, "typical_price": self.baseline_price,
                "gap": price - self.baseline_price, "lines": lines}

    # ----------------------------------------------------------------- scoring

    def interval(self, price: float, low_q: float = 0.10, high_q: float = 0.90) -> tuple[float, float]:
        """Price range from the spread of past errors, not from the model alone."""
        if not hasattr(self, "residual_quantiles"):
            return price, price
        lo, hi = self.residual_quantiles
        return price * float(np.exp(lo)), price * float(np.exp(hi))

    def score(self, df: pd.DataFrame, by_make: bool = False) -> dict:
        """Cross-validated error. Re-fits the encodings inside every fold."""
        folds = GroupKFold(5).split(df, groups=df["make"]) if by_make else KFold(5, shuffle=True, random_state=1).split(df)
        predicted = np.zeros(len(df))
        for train_idx, test_idx in folds:
            fold_model = PriceModel(alpha=self.alpha, smoothing=self.smoothing).fit(df.iloc[train_idx])
            test = df.iloc[test_idx]
            predicted[test_idx] = [
                fold_model.predict_price(r.make, r.model, r.year, r.km, r.gearbox, r.fuel, r.region)
                for r in test.itertuples()
            ]
        actual = df["price"].values
        error = predicted - actual
        log_actual = np.log(actual)
        log_pred = np.log(predicted)
        return {
            "mae": float(np.mean(np.abs(error))),
            "median_ape": float(np.median(np.abs(error) / actual)),
            "r2_log": float(1 - np.sum((log_pred - log_actual) ** 2) / np.sum((log_actual - log_actual.mean()) ** 2)),
            "within_15pct": float(np.mean(np.abs(error) / actual <= 0.15)),
            "within_25pct": float(np.mean(np.abs(error) / actual <= 0.25)),
            "n": int(len(df)),
            "residuals": log_actual - log_pred,
        }

    def fit_with_error_range(self, df: pd.DataFrame) -> "PriceModel":
        """Fit on everything, then store the spread of held-out errors for the range."""
        result = self.score(df)
        self.residual_quantiles = tuple(np.percentile(result["residuals"], [10, 90]))
        self.metrics = {k: v for k, v in result.items() if k != "residuals"}
        self.metrics_by_make = {k: v for k, v in self.score(df, by_make=True).items() if k != "residuals"}
        return self.fit(df)


def build_model(df: pd.DataFrame | None = None) -> PriceModel:
    df = load_used_cars() if df is None else df
    return PriceModel().fit_with_error_range(df)


if __name__ == "__main__":
    frame = load_used_cars()
    model = build_model(frame)
    print(f"rows used: {model.train_rows}")
    print(f"typical car: {model.baseline_price:,.0f} EGP")
    print("random 5-fold:   " + ", ".join(f"{k} {v:,.3f}" if isinstance(v, float) else f"{k} {v}"
                                         for k, v in model.metrics.items()))
    print("grouped by make: " + ", ".join(f"{k} {v:,.3f}" if isinstance(v, float) else f"{k} {v}"
                                         for k, v in model.metrics_by_make.items()))
    print("error range: x%.2f to x%.2f" % tuple(np.exp(model.residual_quantiles)))
    demo = model.explain("Toyota", "Corolla", 2021, 120000, "Automatic", "Benzine", "Cairo")
    print(f"\nToyota Corolla 2021, 120,000 km: {demo['price']:,.0f} EGP")
    for line in demo["lines"]:
        print(f"  {line['label']:20s} {line['entered']:22s} {line['pct']:+7.1%}  {line['egp']:+12,.0f} EGP")
