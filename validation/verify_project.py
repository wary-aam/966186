"""Recheck key claims directly against the compressed source files and delivery formats."""

from pathlib import Path
from io import BytesIO
from tempfile import TemporaryDirectory
from pypdf import PdfReader, PdfWriter
import pandas as pd
import json, sys, subprocess, shutil, nbformat

ROOT = Path(__file__).resolve().parents[1]
raw = ROOT / "data/raw"
clean = ROOT / "data/clean"
reports = ROOT / "reports"
sys.path.insert(0, str(ROOT / "src"))

from evidence import counts

c = pd.read_csv(raw / "city_day.csv.zip")
s = pd.read_csv(raw / "station_day.csv.zip")
for base, name, key in [(c, "city", "City"), (s, "station", "StationId")]:
    out = pd.read_csv(clean / f"{name}_daily.csv")
    pd.testing.assert_frame_equal(
        base.sort_values([key, "Date"]).reset_index(drop=True),
        out[base.columns],
        check_dtype=False,
    )
    print("PASS raw-to-clean original columns", name)
pairs = c.dropna(subset=["NO", "CO"]).copy()
same = pairs.CO.eq(pairs.NO)
a = pairs.City.eq("Ahmedabad")
assert (a.sum(), same[a].sum(), (~a).sum(), same[~a].sum()) == (1400, 1317, 24120, 5)
assert (a & same & pairs.AQI.gt(500)).sum() == 412
st = s[s.StationId.eq("GJ001")].dropna(subset=["NO", "CO"])
assert len(st) == 1400 and st.CO.eq(st.NO).sum() == 1317
print("PASS cross-field match rates and station source check")
q = c[c.AQI.gt(200)].dropna(subset=["PM2.5", "PM10"])
assert len(q) == 3266 and (q.PM10.gt(100) & q["PM2.5"].gt(60)).sum() == 2947
print("PASS same-day particulate counts")
q = c[c.City.ne("Ahmedabad") & c.AQI.between(0, 500)]
assert len(q) == 23385
for months, n, p in [([12, 1, 2], 5898, 2372), ([6, 7, 8, 9], 7228, 434)]:
    d = q[pd.to_datetime(q.Date).dt.month.isin(months)]
    assert len(d) == n and d.AQI.gt(200).sum() == p
print("PASS seasonal sensitivity sample and totals")
test = pd.read_csv(clean / "holdout_2019.csv")
assert (
    len(test) == 6359
    and test.ActualPoor.sum() == 1170
    and test.City.nunique() == 22
    and test.Date.str.startswith("2019").all()
)
idx = c.set_index(["City", pd.to_datetime(c.Date)]).AQI
for lag in range(4):
    vals = idx.reindex(
        pd.MultiIndex.from_arrays(
            [test.City, pd.to_datetime(test.Date) - pd.Timedelta(days=lag)]
        )
    ).to_numpy()
    assert ((vals >= 0) & (vals <= 500)).all()
    if lag == 0:
        assert (vals == test.Today).all()
    if lag == 1:
        assert (vals == test.Yesterday).all()
    if lag == 2:
        assert (test.Yesterday - vals == test.Change).all()
    if lag >= 1:
        if lag == 1:
            total = vals.copy()
        else:
            total += vals
assert ((total / 3 - test.ThreeDay).abs() < 1e-8).all()
metric = json.loads((clean / "model_summary.json").read_text())
for k, v in metric["thresholds"].items():
    assert counts(test.ActualPoor, test.TreeScore.ge(int(k) / 100)) == v
assert counts(test.ActualPoor, test.Persistence) == metric["baseline"]
print(
    "PASS holdout dates, preceding calendar days, precision, recall, F1 and threshold counts"
)
catalog = json.loads((ROOT / "figures/chart_catalog.json").read_text(encoding="utf-8"))
assert len(catalog) == 16 and all(
    (ROOT / "figures" / f["file"]).exists() and f["insight"] and f["encoding"]
    for f in catalog
)
nb = nbformat.read(next((ROOT / "notebooks").glob("02*.ipynb")), as_version=4)
assert (
    sum(
        "image/png" in o.get("data", {}) for x in nb.cells for o in x.get("outputs", [])
    )
    == 16
)
print("PASS all 16 figures embedded, captioned and justified")
for name, n in [
    ("Project_Proposal", 2),
    ("User_Guide", 1),
    ("Final_Project_Report", 15),
    ("Data_Story_Report", 7),
    ("Evaluation_and_Ethics", 2),
    ("Data_Dictionary", 4),
]:
    pdf = PdfReader(reports / (name + ".pdf"))
    assert len(pdf.pages) == n
    if name == "Project_Proposal":
        words = len(
            pdf.pages[0]
            .extract_text()
            .split("Problem statement")[1]
            .split("Dataset and suitability")[0]
            .split()
        )
        assert 150 <= words <= 250
        print("PASS problem statement word count", words)
    print("PASS", name, n, "pages")
# Temporary form smoke test. No test values are written to the project PDFs.
with TemporaryDirectory() as folder:
    folder = Path(folder)
    f = reports / "Final_Project_Report.pdf"
    read = PdfReader(f)
    fields = read.get_form_text_fields()
    assert len(fields) == 6
    assert (
        fields
        == PdfReader(reports / "Evaluation_and_Ethics.pdf").get_form_text_fields()
    )
    for name in ("Waryaam Tahir", "SP24-BDS-052", "Sherehyar Khan", "SP24-BDS-034"):
        assert name in read.pages[0].extract_text()
        assert name in read.pages[-1].extract_text()
        assert (
            name in PdfReader(reports / "Project_Proposal.pdf").pages[0].extract_text()
        )
    print("PASS team identity, registration numbers and identical evaluation fields")
    writer = PdfWriter(clone_from=read)
    writer.update_page_form_field_values(
        writer.pages[-2],
        {key: "Form verification only" for key in fields},
        auto_regenerate=False,
    )
    writer.write(folder / f.name)
    assert all(
        v == "Form verification only"
        for v in PdfReader(folder / f.name).get_form_text_fields().values()
    )
    print("PASS editable report fields in temporary copy")
if shutil.which("ffprobe"):
    vid = next((ROOT / "demo").glob("*.mp4"))
    tracks = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_name,duration",
                "-of",
                "json",
                str(vid),
            ]
        )
    )["streams"]
    assert {t["codec_name"] for t in tracks} == {"h264", "aac"} and all(
        abs(float(t["duration"]) - 300) < 0.1 for t in tracks
    )
    print("PASS five-minute video and audio streams", tracks)
