from pathlib import Path
import pandas as pd, numpy as np, json, nbformat

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "data/clean"
d = pd.read_csv(C / "city_daily.csv")
s = pd.read_csv(C / "station_daily.csv")
m = pd.read_csv(C / "city_lookup.csv")
checks = []


def check(name, cond):
    assert bool(cond), name
    checks.append(name)
    print("PASS:", name)


check("city row count", len(d) == 29531)
check("station row count", len(s) == 108035)
check("city grain", not d.duplicated(["City", "Date"]).any())
check("station grain", not s.duplicated(["StationId", "Date"]).any())
check(
    "26 cities and 110 observed stations",
    d.City.nunique() == 26 and s.StationId.nunique() == 110,
)
check(
    "complete state/coordinate join",
    d[["State", "Latitude", "Longitude"]].notna().all().all() and s.State.notna().all(),
)
check("14 municipal population matches", m.Population2011.notna().sum() == 14)
check("reported AQI 24850", d.AQI.count() == 24850)
check(
    "Poor+ count and denominator",
    d.PoorPlus.sum() == 6456 and d.PoorPlus.count() == 24850,
)
check(
    "valid AQI range and median",
    d.AQI_Valid.dropna().between(0, 500).all() and d.AQI_Valid.median() == 116,
)
check(
    "543 above range, 583 review flags",
    d.AQI_Over500.sum() == 543 and d.ReviewFlag.sum() == 583,
)
check(
    "bucket consistency",
    d.loc[d.AQI.notna(), "AQI_Band"].equals(d.loc[d.AQI.notna(), "AQI_Bucket"]),
)
check("no imputed missing AQI", d.AQI.isna().equals(d.PoorPlus.isna()))
for k, v in {"PM2.5": 60, "PM10": 100, "NO2": 80, "SO2": 80, "NH3": 400}.items():
    check(
        k + " measured denominator and thresholds",
        d[k].isna().equals(d[k + "_Breach"].isna())
        and (d.loc[d[k].notna(), k + "_Breach"] == d.loc[d[k].notna(), k].gt(v)).all(),
    )
for p in sorted((ROOT / "notebooks").glob("*.ipynb")):
    nb = nbformat.read(p, as_version=4)
    check(
        p.name + " all code executed and error free",
        all(
            c.get("execution_count") is not None
            and not any(o.output_type == "error" for o in c.outputs)
            for c in nb.cells
            if c.cell_type == "code"
        ),
    )
print(len(checks), "checks passed.")
