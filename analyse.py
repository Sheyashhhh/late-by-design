"""Did the traffic light warn anyone? Each row pair asks: given this year's rating, did the end date move by next year?"""
import json
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import clean

SLIP_DAYS, SPLIT = 90, 2021  # a quarter's delay counts as a slip; models learn from reports before SPLIT
COLOUR = {1: "Green", 2: "Amber/Green", 3: "Amber", 4: "Amber/Red", 5: "Red"}


def pairs(d):
    d = d.sort_values(["key", "year"]).copy()
    g = d.groupby("key")
    d["next_year"], d["next_end"] = g.year.shift(-1), g.end.shift(-1)
    d["prev_end"], d["prev_year"] = g.end.shift(1), g.year.shift(1)
    d["slip"] = (d.next_end - d.end).dt.days
    past = (d.end - d.prev_end).dt.days.where(d.year - d.prev_year == 1)
    d["slipped_before"] = (past > SLIP_DAYS).astype(int)
    d["years_left"] = (d.end - pd.to_datetime(d.year.astype(str) + "-03-31")).dt.days / 365.25
    d["planned_years"] = (d.end - d.start).dt.days / 365.25
    ok = (d.next_year - d.year == 1) & d.slip.notna() & d.slip.abs().lt(365 * 30) & (d.years_left > 0)
    return d[ok].assign(slipped=lambda x: (x.slip > SLIP_DAYS).astype(int))


def rate(x):
    """Share with a 95% Wilson interval."""
    n, p, z = len(x), x.mean(), 1.96
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return {"n": n, "rate": float(p), "lo": float(mid - half), "hi": float(mid + half)}


def auc_ci(d, y, s, n=600, seed=3):
    """Resamples whole projects, because one project's years are not independent."""
    groups = [g.index.to_numpy() for _, g in d.groupby("key")]
    rng, out = np.random.default_rng(seed), []
    for _ in range(n):
        i = np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))])
        if d.loc[i, y].nunique() == 2:
            out.append(roc_auc_score(d.loc[i, y], d.loc[i, s]))
    return [float(roc_auc_score(d[y], d[s])), *map(float, np.percentile(out, [2.5, 97.5]))]


def main():
    d = clean.load()
    p = pairs(d)
    rated = p[p.rating.notna()]
    out = {"projects": int(d.key.nunique()), "reports": len(d), "first": int(d.year.min()), "last": int(d.year.max()), "pairs": len(p),
           "slip_overall": rate(p.slipped), "median_slip_when_slipped_days": float(p[p.slipped == 1].slip.median()),
           "pulled_forward": float((p.slip < -SLIP_DAYS).mean()),
           "by_rating": {COLOUR[int(k)]: rate(g.slipped) for k, g in rated.groupby("rating")}}
    big = rated[rated.slip > 365]
    out["year_plus_slips"] = {"n": len(big), "warned_share": float((big.rating >= 4).mean()), "green_or_amber": float((big.rating <= 3).mean()),
                              "ratings": {COLOUR[int(k)]: int(v) for k, v in big.rating.value_counts().sort_index().items()}}

    m = rated.dropna(subset=["years_left", "planned_years"]).query("planned_years > 0").reset_index(drop=True)
    m["near_end"] = (m.years_left < 1).astype(int)
    train, test = m[m.year < SPLIT], m[m.year >= SPLIT].copy()
    x = ["years_left", "planned_years", "slipped_before", "near_end"]
    for name, cols in {"facts": x, "facts_and_rating": x + ["rating"]}.items():
        fit = make_pipeline(StandardScaler(), LogisticRegression()).fit(train[cols], train.slipped)
        test[name] = fit.predict_proba(test[cols])[:, 1]
    test = test.reset_index(drop=True)
    out["warning_test"] = {"train": len(train), "test": len(test), "auc": {k: auc_ci(test, "slipped", k) for k in ("rating", "facts", "facts_and_rating")}}
    out["slipped_before"] = {str(k): rate(g.slipped) for k, g in p.groupby("slipped_before")}

    # Reference class: compare the first end date ever published with the last.
    g = d[d.end.notna()].sort_values("year").groupby("key")
    ref = pd.DataFrame({"first": g.end.first(), "last": g.end.last(), "y0": g.year.first(), "y1": g.year.last(), "start": g.start.first()})
    ref = ref[ref.y1 - ref.y0 >= 3]
    delay = (ref["last"] - ref["first"]).dt.days / 365.25
    delay = delay[delay.abs() < 30]
    out["reference_class"] = {"n": len(delay), "years_late": {f"p{q}": float(np.percentile(delay, q)) for q in (10, 25, 50, 75, 80, 90)}, "late_share": float((delay > .25).mean())}
    out["slips"] = [[int(r.year), int(r.rating) if r.rating == r.rating else 0, int(r.slip)] for r in p.itertuples()]
    json.dump(out, open(clean.HERE / "results/results.json", "w"))
    out.pop("slips"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
