"""Build a single offline HTML file from the audited CSVs and Plotly.js."""

import json
import pandas as pd
from plotly.offline import get_plotlyjs
from prepare import LIMITS, ROOT, CLEAN, RAW

D = ROOT / "dashboard"


def read(path):
    return path.read_text(encoding="utf-8")


def arr(df, cols):
    return df[cols].to_json(orient="values", double_precision=5)


c = pd.read_csv(CLEAN / "city_daily.csv")
s = pd.read_csv(CLEAN / "station_daily.csv")
m = pd.read_csv(CLEAN / "city_lookup.csv").sort_values("City")
p = list(LIMITS)
city_cols = (
    [
        "City",
        "Date",
        "Season",
        "AQI_Band",
        "AQI",
        "PoorPlus",
        "AQI_Valid",
        "ReviewFlag",
        "ReportingStations",
    ]
    + [x + "_Breach" for x in p]
    + p
    + ["NO", "CO", "RobustZ"]
)
station_cols = ["City", "Date", "Season", "StationId", "AQI", "PoorPlus"]
parts = {
    "CSS": read(D / "assets/style.css"),
    "APPSTYLE": read(D / "atlas.css"),
    "PLOTLY": get_plotlyjs(),
    "DATA": arr(c, city_cols),
    "ST": arr(s, station_cols),
    "COLUMNS": json.dumps(city_cols),
    "NAMES": s.drop_duplicates("StationId")
    .set_index("StationId")
    .StationName.to_json(),
    "META": arr(m, ["City", "State", "Latitude", "Longitude", "Population2011"]),
    "OUTLINE": read(RAW / "india_outline.json"),
    "MODEL": read(CLEAN / "model_summary.json"),
    "JS": read(D / "engine.js"),
}
t = read(D / "template.html")
for k, v in parts.items():
    t = t.replace("__" + k + "__", v)
(D / "Air_Quality_Atlas.html").write_text(t, encoding="utf-8")
