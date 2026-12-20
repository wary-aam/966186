"""Investigate cross-field repetition, matched particles and a chronological holdout."""

import json
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.metrics import confusion_matrix
from prepare import CLEAN, SEASONS


def counts(y, pred):
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    return dict(
        hits=tp,
        false_alarms=fp,
        misses=fn,
        correct_negatives=tn,
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / (tp + fn) if tp + fn else None,
        f1=2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
    )


def evidence():
    c = pd.read_csv(CLEAN / "city_daily.csv", parse_dates=["Date"]).sort_values(
        ["City", "Date"]
    )
    pair = c.dropna(subset=["CO", "NO"]).copy()
    pair["same"] = pair.CO.eq(pair.NO)
    field = pair.groupby("City").same.agg(["count", "sum", "mean"])
    field.columns = ["Paired", "Equal", "EqualShare"]
    field["Above500AndEqual"] = (
        pair.assign(both=pair.same & pair.AQI_Over500).groupby("City").both.sum()
    )
    field.sort_values("EqualShare", ascending=False).to_csv(CLEAN / "field_audit.csv")
    sensitivity = []
    for scenario, d in [
        ("Reported", c),
        ("In range", c[~c.AQI_Over500]),
        ("Other cities", c[c.City.ne("Ahmedabad")]),
        ("Other cities in range", c[c.City.ne("Ahmedabad") & ~c.AQI_Over500]),
    ]:
        for season in ["All"] + SEASONS:
            x = d if season == "All" else d[d.Season.eq(season)]
            sensitivity.append(
                [
                    scenario,
                    season,
                    x.PoorPlus.count(),
                    int(x.PoorPlus.sum()),
                    x.PoorPlus.mean(),
                ]
            )
    pd.DataFrame(
        sensitivity, columns=["Scenario", "Season", "Reported", "PoorDays", "PoorShare"]
    ).to_csv(CLEAN / "sensitivity.csv", index=False)
    paired = c[c.PoorPlus.eq(1)].dropna(subset=["PM2.5", "PM10"])
    print("Matched Poor+ pairs", len(paired))
    print(pd.crosstab(paired["PM2.5_Breach"], paired["PM10_Breach"]))
    # A target day needs 3 prior consecutive in-range days. Explicit calendar
    # reindexing prevents a missing date from being treated as yesterday.
    rows = []
    for city, g in c[c.City.ne("Ahmedabad")].groupby("City"):
        a = g.set_index("Date").AQI_Valid.asfreq("D")
        lag = a.shift(1)
        row = pd.DataFrame(
            dict(
                City=city,
                Today=a,
                Yesterday=lag,
                ThreeDay=lag.rolling(3).mean(),
                Change=lag.diff(),
                CoolSeason=a.index.month.isin([10, 11, 12, 1, 2]).astype(int),
            ),
            index=a.index,
        )
        rows.append(row.dropna().reset_index())
    panel = pd.concat(rows, ignore_index=True)
    train = panel[panel.Date.dt.year.le(2018)]
    test = panel[panel.Date.dt.year.eq(2019)].copy()
    features = ["Yesterday", "ThreeDay", "Change", "CoolSeason"]
    model = DecisionTreeClassifier(max_depth=3, min_samples_leaf=100, random_state=327)
    model.fit(train[features], train.Today.gt(200))
    test["ActualPoor"] = test.Today.gt(200).astype(int)
    test["TreeScore"] = model.predict_proba(test[features])[:, 1]
    test["Persistence"] = test.Yesterday.gt(200).astype(int)
    test.to_csv(CLEAN / "holdout_2019.csv", index=False)
    summary = {
        "train": len(train),
        "test": len(test),
        "cities": test.City.nunique(),
        "poor": int(test.ActualPoor.sum()),
        "baseline": counts(test.ActualPoor, test.Persistence),
        "thresholds": {
            str(t): counts(test.ActualPoor, test.TreeScore.ge(t / 100))
            for t in [20, 35, 50, 65, 80]
        },
        "importance": dict(zip(features, model.feature_importances_)),
        "rules": export_text(model, feature_names=features, show_weights=True),
    }
    (CLEAN / "model_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    evidence()
