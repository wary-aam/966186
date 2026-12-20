from pathlib import Path
import pandas as pd, numpy as np, json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
CLEAN = ROOT / "data/clean"
LIMITS = {"PM2.5": 60, "PM10": 100, "NO2": 80, "SO2": 80, "NH3": 400}
POLLUTANTS = [
    "PM2.5",
    "PM10",
    "NO",
    "NO2",
    "NOx",
    "NH3",
    "CO",
    "SO2",
    "O3",
    "Benzene",
    "Toluene",
    "Xylene",
]
SEASONS = ["Winter", "Pre-monsoon", "Monsoon", "Post-monsoon"]


def season(m):
    return (
        "Winter"
        if m in (12, 1, 2)
        else (
            "Pre-monsoon"
            if m in (3, 4, 5)
            else "Monsoon" if m in (6, 7, 8, 9) else "Post-monsoon"
        )
    )


def prepare():
    CLEAN.mkdir(exist_ok=True)
    log = []
    meta = pd.read_csv(RAW / "stations.csv")
    meta["Status"] = meta.Status.fillna("Unknown")
    assert meta.StationId.is_unique
    lookup = meta[["City", "State"]].drop_duplicates()
    assert lookup.City.is_unique
    city_meta = lookup.merge(
        pd.read_csv(RAW / "city_centres.csv"),
        on="City",
        how="left",
        validate="one_to_one",
    ).merge(
        pd.read_csv(RAW / "population_2011.csv"),
        on="City",
        how="left",
        validate="one_to_one",
    )

    def clean(name, key):
        d = pd.read_csv(RAW / f"{name}.csv.zip")
        original = len(d)
        d[key] = d[key].str.strip()
        d.Date = pd.to_datetime(d.Date, errors="coerce")
        invalid = d.Date.isna().sum()
        d = d.dropna(subset=[key, "Date"])
        duplicates = d.duplicated([key, "Date"]).sum()
        assert duplicates == 0, "Inspect duplicate keys before choosing a record"
        d = d.sort_values([key, "Date"]).reset_index(drop=True)
        neg = {k: int(d[k].lt(0).sum()) for k in POLLUTANTS + ["AQI"]}
        d[POLLUTANTS + ["AQI"]] = d[POLLUTANTS + ["AQI"]].mask(
            d[POLLUTANTS + ["AQI"]].lt(0)
        )
        d["Year"] = d.Date.dt.year
        d["Month"] = d.Date.dt.month
        d["Season"] = d.Month.map(season)
        d["AQI_Over500"] = d.AQI.gt(500)
        d["AQI_Valid"] = d.AQI.where(d.AQI.between(0, 500))
        d["PoorPlus"] = np.where(d.AQI.notna(), d.AQI.gt(200).astype(float), np.nan)
        d["AQI_Band"] = pd.cut(
            d.AQI,
            [-np.inf, 50, 100, 200, 300, 400, np.inf],
            labels=["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"],
        ).astype(object)
        d.loc[d.AQI.isna(), "AQI_Band"] = "Missing"
        d["PollutantsObserved"] = d[POLLUTANTS].notna().sum(axis=1)
        for k, v in LIMITS.items():
            d[f"{k}_Breach"] = np.where(d[k].notna(), (d[k] > v).astype(float), np.nan)
        log.append(
            {
                "table": name,
                "raw_rows": original,
                "clean_rows": len(d),
                "invalid_dates": int(invalid),
                "duplicate_keys": int(duplicates),
                "negative_to_missing": neg,
                "missing": {k: int(d[k].isna().sum()) for k in POLLUTANTS + ["AQI"]},
                "above500": int(d.AQI_Over500.sum()),
            }
        )
        return d

    c = clean("city_day", "City").merge(
        city_meta, on="City", how="left", validate="many_to_one"
    )
    s = clean("station_day", "StationId").merge(
        meta, on="StationId", how="left", validate="many_to_one"
    )
    assert c.State.notna().all() and s.State.notna().all() and c.Latitude.notna().all()
    # City-specific robust anomaly: log AQI, median/MAD; no future forecasting claim. Retain extreme values separately.
    x = np.log1p(c.AQI_Valid)
    med = x.groupby(c.City).transform("median")
    mad = (x - med).abs().groupby(c.City).transform("median")
    c["RobustZ"] = ((x - med) / (1.4826 * mad.replace(0, np.nan))).where(
        x.groupby(c.City).transform("count") >= 30
    )
    c["HighAnomaly"] = c.RobustZ.gt(3.5)
    c["ReviewFlag"] = c.AQI_Over500 | c.HighAnomaly
    # Daily reported station observations, not network availability.
    a = (
        s.groupby(["City", "Date"])
        .agg(ReportingStations=("AQI", "count"), StationRows=("StationId", "size"))
        .reset_index()
    )
    c = c.merge(a, on=["City", "Date"], how="left", validate="one_to_one")
    c[["ReportingStations", "StationRows"]] = (
        c[["ReportingStations", "StationRows"]].fillna(0).astype(int)
    )
    c.to_csv(CLEAN / "city_daily.csv", index=False)
    s.to_csv(CLEAN / "station_daily.csv", index=False)
    city_meta[city_meta.City.isin(c.City)].to_csv(
        CLEAN / "city_lookup.csv", index=False
    )
    meta.to_csv(CLEAN / "station_lookup.csv", index=False)
    (CLEAN / "quality_audit.json").write_text(json.dumps(log, indent=2))
    print(
        json.dumps(
            [
                {
                    k: v
                    for k, v in a.items()
                    if k != "missing" and k != "negative_to_missing"
                }
                for a in log
            ],
            indent=2,
        )
    )
    return c, s


if __name__ == "__main__":
    prepare()
