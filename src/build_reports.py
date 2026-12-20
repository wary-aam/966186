from pathlib import Path
import json, textwrap, html as h
import pandas as pd, numpy as np
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from prepare import ROOT, CLEAN, RAW, LIMITS, POLLUTANTS

R = ROOT / "reports"
F = ROOT / "figures"
V = ROOT / "validation"
R.mkdir(exist_ok=True)
TEAM = "Waryaam Tahir (SP24-BDS-052)    /    Sherehyar Khan (SP24-BDS-034)"
# Keep any collected participant evidence when the reports are regenerated.
from pypdf import PdfReader
from io import BytesIO

unrecorded = {
    "participant_1": "Planned student session. Focus on distinguishing the Poor+ share from the number of reports.",
    "participant_2": "Planned teacher session. Focus on explaining the winter PM2.5 denominator and the daily limit.",
    "participant_3": "Planned analyst session. Focus on tracing a station record and verifying the dated CSV export.",
    "findings": "No human sessions are documented. The participant success rate cannot yet be calculated.",
    "change": "No peer-driven change is documented. The three interface changes above arose from technical checks.",
    "retest": "Human retesting is outstanding. The browser checks verified the two card changes and the new review export.",
}
prior = {}
for pdf in ("Final_Project_Report.pdf", "Evaluation_and_Ethics.pdf"):
    if (R / pdf).exists():
        saved = PdfReader(BytesIO((R / pdf).read_bytes())).get_form_text_fields() or {}
        for field_id in (
            "participant_1",
            "participant_2",
            "participant_3",
            "findings",
            "change",
            "retest",
        ):
            val = saved.get(field_id)
            if (
                val
                and val != "No participant evidence recorded."
                and val != unrecorded[field_id]
            ):
                if field_id in prior and prior[field_id] != val:
                    raise ValueError(
                        "Participant fields differ across PDFs. Reconcile the saved forms before rebuilding."
                    )
                prior[field_id] = val

for n, f in [("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf")]:
    pdfmetrics.registerFont(
        TTFont(n, str(Path(__import__("matplotlib").get_data_path()) / "fonts/ttf" / f))
    )
pdfmetrics.registerFontFamily(
    "DV", normal="DV", bold="DV-B", italic="DV", boldItalic="DV-B"
)
INK = HexColor("#112f3e")
TEAL = HexColor("#006e69")
ORANGE = HexColor("#b34c1a")
MUTED = HexColor("#526a73")
PALE = HexColor("#e6f0ee")
LINE = HexColor("#cddbd9")
W, H = A4
M = 42
CW = W - 2 * M
styles = {
    k: ParagraphStyle(
        k,
        fontName="DV" if k != "smallbold" else "DV-B",
        fontSize=s,
        leading=l,
        textColor=INK,
        spaceAfter=0,
    )
    for k, s, l in [
        ("body", 10.2, 15.5),
        ("small", 8.6, 12.4),
        ("smallbold", 8.6, 12.4),
        ("table", 8.1, 11.5),
    ]
}
styles["heading"] = ParagraphStyle(
    "heading", fontName="DV-B", fontSize=13, leading=17, textColor=TEAL
)


class Doc:
    def __init__(self, name, kind):
        self.c = canvas.Canvas(str(R / name), pagesize=A4)
        self.c.setTitle("Air Quality Atlas | " + kind)
        self.c.setAuthor("Waryaam Tahir and Sherehyar Khan | DSC327 Group 02")
        self.kind = kind
        self.n = 0
        self.y = 0

    def page(self, kicker, title, subtitle=""):
        if self.n:
            self.c.showPage()
        self.n += 1
        c = self.c
        c.setFillColor(INK)
        c.rect(0, H - 104, W, 104, fill=1, stroke=0)
        c.setFillColor(HexColor("#2fa89f"))
        c.rect(0, H - 108, W, 4, fill=1, stroke=0)
        c.setFillColor(HexColor("#a8d5d0"))
        c.setFont("DV-B", 9)
        c.drawString(M, H - 29, kicker.upper())
        c.setFillColor(white)
        c.setFont("DV-B", 20)
        c.setFont("DV-B", min(20, 20 * CW / pdfmetrics.stringWidth(title, "DV-B", 20)))
        c.drawString(M, H - 59, title)
        c.setFont("DV-B", 8.3)
        c.drawRightString(W - M, H - 29, "INDIA    /    2015–2020")
        c.bookmarkPage("section" + str(self.n))
        c.addOutlineEntry(title, "section" + str(self.n))
        c.setFont("DV", 9)
        c.setFillColor(HexColor("#d7e6e4"))
        c.drawString(M, H - 80, subtitle)
        c.setStrokeColor(LINE)
        c.line(M, 40, W - M, 40)
        c.setFont("DV", 8)
        c.setFillColor(MUTED)
        c.drawString(
            M,
            25,
            "AIR QUALITY ATLAS    /    GROUP 02    /    Waryaam Tahir & Sherehyar Khan",
        )
        c.drawRightString(W - M, 25, f"{self.kind}  /  {self.n:02d}")
        self.y = H - 130

    def para(self, t, style="body", gap=10):
        p = Paragraph(t, styles[style])
        w, z = p.wrap(CW, 800)
        p.drawOn(self.c, M, self.y - z)
        self.y -= z + gap
        self.check()

    def heading(self, t):
        self.para(t, "heading", 6)

    def box(self, title, body):
        p = Paragraph("<b>" + title + "</b><br/>" + body, styles["body"])
        w, z = p.wrap(CW - 26, 800)
        height = z + 22
        self.c.setFillColor(PALE)
        self.c.roundRect(M, self.y - height, CW, height, 7, fill=1, stroke=0)
        self.c.setFillColor(TEAL)
        self.c.rect(M, self.y - height, 3, height, fill=1, stroke=0)
        p.drawOn(self.c, M + 13, self.y - height + 11)
        self.y -= height + 13
        self.check()

    def table(self, headers, rows, widths=None):
        def p(t, b=False):
            return Paragraph(h.escape(str(t)), styles["smallbold" if b else "table"])

        data = [[p(x, True) for x in headers]] + [[p(x) for x in r] for r in rows]
        t = Table(
            data, colWidths=widths or [CW / len(headers)] * len(headers), repeatRows=1
        )
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PALE),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.6, LINE),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, HexColor("#f7f9f8")]),
                    ("LINEBELOW", (0, -1), (-1, -1), 0.6, LINE),
                ]
            )
        )
        _, z = t.wrap(CW, 800)
        t.drawOn(self.c, M, self.y - z)
        self.y -= z + 14
        self.check()

    def image(self, file, maxh=285, caption=None):
        im = Image.open(file)
        w, hh = im.size
        scale = min(CW / w, maxh / hh)
        dw, dh = w * scale, hh * scale
        self.c.drawImage(str(file), M + (CW - dw) / 2, self.y - dh, dw, dh, mask="auto")
        self.y -= dh + 6
        if caption:
            self.para(caption, "small", 10)
        self.check()

    def check(self):
        if self.y < 46:
            raise ValueError(f"Overflow {self.kind} page {self.n}: {self.y}")

    def save(self):
        self.c.save()
        print(self.kind, self.n, "pages")


problem = "Urban air pollution varies across cities, seasons and pollutants, but a single average AQI can conceal repeated exceedances, uneven monitoring coverage and extreme readings that require verification. The assigned Indian air-quality dataset records daily city and station observations between January 2015 and July 2020. The decision problem is to determine where environmental officers should investigate first, when seasonal preparedness should begin, and which pollutant measurements deserve closer attention. A public-health researcher also needs a defensible way to compare patterns without interpreting missing observations as clean air or equating city-level monitoring with individual exposure. The project therefore measures Poor-or-worse AQI frequency alongside the completeness of reported observations, compares selected pollutants against compatible 24-hour CPCB standards, and links city risk to station-level evidence. Population from the 2011 Census adds context for a subset of cities rather than a direct estimate of exposed people. Extreme AQI readings above the official range are preserved and flagged for review. The dashboard links an executive overview to pollutant comparisons, station records and an evidence lab where users can challenge the results. The findings support historical planning. Live advice and formal regulatory decisions require current, validated measurements."
questions = [
    (
        "Q1",
        "Which cities have the highest Poor+ share among at least 30 reported AQI days?",
        "City rank, sample size and coverage.",
    ),
    (
        "Q2",
        "Which calendar seasons show the highest Poor+ share and PM2.5 exceedance?",
        "Seasonal rates and city × season matrix.",
    ),
    (
        "Q3",
        "Which measured pollutants exceed compatible daily standards most frequently, including on Poor+ days?",
        "Pollutant-specific denominators and co-occurrence.",
    ),
    (
        "Q4",
        "How does monitoring completeness affect comparisons, and which extreme observations need review?",
        "Coverage, flagged city-date records and sensitivity.",
    ),
    (
        "Q5",
        "Which stations warrant investigation within selected cities, and what population context is available?",
        "City-to-station detail and matched census context.",
    ),
]
kpis = [
    ("Reported AQI days", "Count non-null AQI", "Context: supplied city-day rows"),
    ("Poor+ rate", "Count AQI >200 / reported AQI", "Directional target: 0%"),
    ("Median AQI", "Median AQI between 0 and 500", "100 = satisfactory upper limit"),
    (
        "Pollutant breach rate",
        "Readings above limit / measured days",
        "PM2.5 default, 60 µg/m³",
    ),
    (
        "AQI completeness",
        "Reported AQI / supplied city-day rows",
        "Project target: 90% (not regulatory)",
    ),
]
refs = [
    (
        "Dataset",
        "Rohan Rao / CPCB, Air Quality Data in India (2015–2020). https://www.kaggle.com/datasets/rohanrao/air-quality-data-in-india",
    ),
    (
        "Licence metadata",
        "Transport Data Commons / TUMI catalogue, CC0 1.0: https://portal.transport-data.org/@tumi/urban-air-pollution-india-2015-2020",
    ),
    (
        "Standards",
        "CPCB, National Ambient Air Quality Standards, 18 Nov 2009. https://leap.unep.org/en/akn/in/act/2009/b-29016/20/90/pci-l/eng@2009-11-18",
    ),
    ("AQI", "CPCB, About National AQI. https://airquality.cpcb.gov.in/AQI_All_India/"),
    (
        "Population",
        "NITI Aayog, Urban Reform Agenda Report, Annexure 4, Census 2011 municipal populations. https://www.niti.gov.in/node/2278",
    ),
    (
        "Map",
        "Natural Earth low-resolution admin-0 geometry, public domain. https://www.naturalearthdata.com/ — approximate manually compiled city centres, not station coordinates.",
    ),
    (
        "Tools",
        "Python, pandas, NumPy, Matplotlib, Seaborn, Plotly, Dash, scikit-learn, Jupyter, nbclient, ReportLab, Playwright, FFmpeg and eSpeak NG. Full links in SOURCE_NOTES.md.",
    ),
    ("Course", "DSC327 Lab Project (Final), Fall 2026, Group 02."),
    (
        "AI disclosure",
        "OpenAI ChatGPT assisted with code, analysis, charts, report text, browser testing and the demo script. Narration uses eSpeak NG. AI output provides no participant evidence.",
    ),
]
# Proposal
x = Doc("Project_Proposal.pdf", "Proposal")
x.page(
    "Phase 01 / Project proposal",
    "The decision problem",
    "COMSATS University Islamabad · BS Data Science · BDS-6 · Fall 2026",
)
x.para(
    "<b>Air Quality Atlas</b> &nbsp; / &nbsp; Group 02 &nbsp; / &nbsp; DSC327 Data Visualization Techniques"
)
x.para("<b>" + TEAM + "</b>", "small")
x.heading("Problem statement")
x.para(problem)
x.heading("Dataset and suitability")
x.para(
    "The assigned city-day table has 29,531 records, 16 original attributes and 26 cities. The station-day table has 108,035 records and 110 reporting station IDs; 230 station metadata rows provide city/state lookup. Both include temporal, numerical and categorical attributes. Missingness and out-of-range values provide authentic preparation challenges. A separate 2011 municipal population lookup covers 14 cities."
)
x.box(
    "Scope",
    "Historical observations from 1 January 2015 to 1 July 2020; no live forecasts, alerts or individual-level claims. No personal data.",
)
x.page(
    "Phase 01 / Project proposal",
    "Audience, measures & questions",
    "Two personas · five analytical questions · five KPI definitions",
)
x.table(
    ["Persona", "Goal and literacy", "Decision"],
    [
        (
            "City environment officer",
            "Operational planner; moderate data literacy; wants clear priority list and drill-through.",
            "Prioritize city and season for verification, monitoring and preparedness.",
        ),
        (
            "Public-health researcher",
            "High analytical literacy; needs denominators, quality caveats and reproducibility.",
            "Assess patterns, compare evidence quality and plan follow-up research.",
        ),
    ],
    [110, 190, CW - 300],
)
x.heading("Analytical questions")
x.table(["ID", "Question", "Evidence"], questions, [32, 292, CW - 324])
x.heading("KPIs and benchmarks")
x.table(["KPI", "Formula", "Context"], kpis, [125, 205, CW - 330])
x.save()
# Dictionary
c = pd.read_csv(CLEAN / "city_daily.csv")
s = pd.read_csv(CLEAN / "station_daily.csv")
x = Doc("Data_Dictionary.pdf", "Data dictionary")
x.page(
    "Phase 02 / Data dictionary",
    "Source fields and data types",
    "Original pollutant measurements remain unchanged except invalid negatives (none found).",
)
x.para(
    "City-day key = City + Date. Station-day key = StationId + Date. Blanks represent unknown / unavailable readings, never zero. The five screened pollutants use µg/m³. The project reads CO in mg/m³ and NO in µg/m³. Other unscreened values retain source units. Check original metadata before conversions."
)
defs = {
    "City": "Nominal city label; join key for city lookup.",
    "StationId": "Nominal monitoring station identifier; joins stations.csv.",
    "Date": "Daily calendar date, ISO YYYY-MM-DD.",
    "AQI": "Reported index, unitless; raw values above 500 retained.",
    "AQI_Bucket": "Original category label, blank when AQI missing.",
    "PM2.5": "Fine particulate matter ≤2.5 µm.",
    "PM10": "Particulate matter ≤10 µm.",
    "NO": "Nitric oxide.",
    "NO2": "Nitrogen dioxide.",
    "NOx": "Nitrogen oxides (dataset measure).",
    "NH3": "Ammonia.",
    "CO": "Carbon monoxide (mg/m³).",
    "SO2": "Sulfur dioxide.",
    "O3": "Ozone.",
    "Benzene": "Benzene concentration.",
    "Toluene": "Toluene concentration.",
    "Xylene": "Xylene concentration.",
}
x.table(
    ["Field", "Type / definition", "City missing"],
    [
        (
            k,
            (
                "Text/date · "
                if k in ["City", "StationId", "Date", "AQI_Bucket"]
                else "Numeric · "
            )
            + v,
            str(int(c[k].isna().sum())) if k in c else "n/a",
        )
        for k, v in defs.items()
    ],
    [88, 338, CW - 426],
)
x.page(
    "Phase 02 / Data dictionary",
    "Derived indicators",
    "Shared fields on city-day and station-day unless stated otherwise.",
)
derived = [
    ("Year / Month", "Integer calendar year / month from Date."),
    (
        "Season",
        "Winter Dec–Feb; pre-monsoon Mar–May; monsoon Jun–Sep; post-monsoon Oct–Nov.",
    ),
    ("AQI_Over500", "Boolean: reported AQI > 500; False for missing."),
    ("AQI_Valid", "Numeric AQI only within [0,500]; null outside."),
    ("PoorPlus", "1 when reported AQI >200; 0 otherwise; null when AQI missing."),
    (
        "AQI_Band",
        "Good ≤50, Satisfactory ≤100, Moderate ≤200, Poor ≤300, Very Poor ≤400, Severe >400; Missing otherwise.",
    ),
    ("PollutantsObserved", "Count non-null measurements across 12 pollutant columns."),
    ("PM2.5_Breach", "1 when PM2.5 > 60 µg/m³; 0 otherwise; null if missing."),
    ("PM10_Breach", "Same rule, PM10 >100 µg/m³."),
    ("NO2_Breach", "Same rule, NO2 >80 µg/m³."),
    ("SO2_Breach", "Same rule, SO2 >80 µg/m³."),
    ("NH3_Breach", "Same rule, NH3 >400 µg/m³."),
    (
        "RobustZ",
        "City only. Standardized log(1+AQI_Valid). Missing if fewer than 30 baseline observations or zero MAD.",
    ),
    ("HighAnomaly", "City only: RobustZ >3.5."),
    ("ReviewFlag", "City only: AQI_Over500 OR HighAnomaly."),
    (
        "ReportingStations",
        "City only: count station-day rows with reported AQI on city/date; 0 if none.",
    ),
    (
        "StationRows",
        "City only: count supplied station-day rows on city/date; 0 if none.",
    ),
]
x.table(["Field", "Definition"], derived, [143, CW - 143])
x.page(
    "Phase 02 / Data dictionary",
    "Lookup tables and data lineage",
    "One-to-many relationships preserve fact grain.",
)
x.table(
    ["Field", "Definition / provenance"],
    [
        ("State", "Text; state/territory from stations.csv (city mapping unique)."),
        ("StationName", "Text; original station label."),
        (
            "Status",
            "Text; source metadata status; missing → Unknown; not historical uptime.",
        ),
        (
            "Latitude / Longitude",
            "Numeric degrees; approximate city centre, not station coordinates.",
        ),
        (
            "Population2011",
            "Integer municipal population; 14 city matches, other cities null.",
        ),
        ("PopulationBoundary", "Text; municipal entity represented by 2011 figure."),
        ("StationId", "230 metadata rows; 110 IDs appear in station_day."),
        (
            "city_lookup.csv",
            "26 city keys, state, coordinates and optional municipal population.",
        ),
        (
            "station_lookup.csv",
            "230 station IDs and associated city/state/name/status.",
        ),
        (
            "quality_audit.json",
            "Raw/clean row counts, invalid dates, duplicate keys, negatives, missing and AQI >500 counts.",
        ),
        (
            "city_risk_summary.csv",
            "City-level Poor+ mean and count, minimum 30 reported AQI.",
        ),
        ("season_risk_summary.csv", "Season-level Poor+ mean and count."),
        (
            "pollutant_breach_summary.csv",
            "Per-pollutant daily standard, measured counts, breach counts and rates, Poor+ subset.",
        ),
    ],
    [150, CW - 150],
)
x.box(
    "Relationship rule",
    "City lookup → city_day (1:N); station lookup → station_day (1:N); aggregate station counts by City + Date before joining to city-day (1:1). Never join station facts directly to city facts: that would multiply city-day rows.",
)
x.page(
    "Phase 02 / Data dictionary",
    "Audit and model outputs",
    "Rates in exported analytical CSVs are proportions between 0 and 1.",
)
x.table(
    ["Table or field", "Meaning"],
    [
        (
            "field_audit.csv",
            "City-level cross-field check. Paired counts days with both NO and CO. Equal counts exact numeric matches. EqualShare = Equal / Paired. Above500AndEqual counts matching days with AQI over 500.",
        ),
        (
            "sensitivity.csv",
            "Scenario × Season. Reported is the count of non-null AQI retained. PoorDays counts AQI >200. PoorShare = PoorDays / Reported. Other cities excludes Ahmedabad. In range retains 0–500.",
        ),
        (
            "holdout_2019.csv",
            "One eligible city and target Date per row, 2019 only. Ahmedabad excluded, with four consecutive days of in-range AQI required.",
        ),
        (
            "Today / Yesterday",
            "Target-day and previous-day index. Today is used for scoring only.",
        ),
        (
            "ThreeDay / Change",
            "Mean of the three previous AQI values and yesterday minus two days ago.",
        ),
        (
            "CoolSeason",
            "1 from October through February, else 0. Calendar flag, separate from the four Season categories.",
        ),
        (
            "ActualPoor / Persistence",
            "1 when Today or Yesterday respectively is above 200, otherwise 0.",
        ),
        (
            "TreeScore",
            "Fraction of positive training rows in the assigned decision-tree leaf. This score is uncalibrated.",
        ),
        (
            "model_summary.json",
            "Training and holdout row counts, number of cities and positives, split importance, tree rules, baseline and five threshold confusion tables.",
        ),
        (
            "Confusion measures",
            "Hits = true positives, misses = false negatives, false alarms = false positives. Precision = hits / flags. Recall = hits / positives. F1 is their harmonic mean.",
        ),
        (
            "Selected CSV",
            "The offline export retains 22 audited fields for the current city, state, season and date scope. The pollutant control changes the metric, keeping all five measured columns in the export.",
        ),
    ],
    [142, CW - 142],
)
x.box(
    "Missing values",
    "The heatmap uses a dash when no observations exist. A displayed 0% means there were measurements and no exceedances, subject to display rounding.",
)
x.save()


def field(x, name, label, height=26, limit=85):
    x.para(label, "smallbold", 4)
    x.c.acroForm.textfield(
        name=name,
        tooltip=label,
        value=prior.get(name, unrecorded[name]),
        x=M,
        y=x.y - height,
        width=CW,
        height=height,
        fillColor=HexColor("#f2f7f7"),
        textColor=INK,
        borderWidth=0.65,
        borderColor=HexColor("#759b9c"),
        fontName="Helvetica",
        fontSize=9,
        maxlen=limit,
        fieldFlags="multiline" if height > 27 else "",
    )
    x.y -= height + 5
    x.check()


def evaluation(x):
    x.page(
        "Phase 07 / Evaluation 1 of 2",
        "What the checks establish",
        "Ethics, accessibility and technical verification",
    )
    x.table(
        ["Check", "Evidence and limits"],
        [
            (
                "Source bias",
                "Reported AQI covers 84.1% of supplied rows. Start dates vary across cities. A comparable-city analysis and four sample definitions show how conclusions depend on coverage.",
            ),
            (
                "Missing values",
                "Blank readings stay missing. The pollutant comparison reports paired days and the 3,190 Poor+ days without a complete particle pair.",
            ),
            (
                "Selection and axes",
                "Overview ranks the top ten with at least 30 reports. Full city rates are supplied in CSV. Share bars start at zero and use the full 0–100% scale. The 2020 period ends on 1 July.",
            ),
            (
                "Privacy",
                "Measurements describe cities and stations. Participant notes use anonymous codes and omit contact details. Omit identifying feedback from any shared repository.",
            ),
            (
                "Colour and contrast",
                "Teal and orange distinguish priority and context. Numbers accompany rates. Anomaly marks differ in shape. Dark header and light body backgrounds maintain contrast. Colour-vision testing with users remains open.",
            ),
            (
                "Accessible controls",
                "Named controls, visible keyboard focus, heatmap buttons, station links, date selector, alternative text and plain-language summaries supplement hover. Full screen-reader conformance has not been assessed.",
            ),
            (
                "Technical regression",
                "Chromium opened the packaged HTML without network calls. Automated tests exercised KPI totals, filters, actual chart clicks, all 583 flags, export and the model controls. The separate Dash server passed local callback and export tests.",
            ),
            (
                "Corrections verified",
                "Fixed Dash charts that collapsed vertically and hidden plots that retained desktop width after resizing. All four offline views passed page-width checks at 390, 768 and 1,150 pixels.",
            ),
        ],
        [119, CW - 119],
    )
    x.box(
        "Boundary of this evaluation",
        "Browser checks verify that the controls and calculations behave as expected. Observing people use the interface is necessary to assess discoverability, comprehension and task difficulty.",
    )
    x.para(
        "Reproduction files are in validation/. The Python scripts fail on an unexpected result. Screenshots document the four offline views.",
        "small",
    )
    x.page(
        "Phase 07 / Evaluation 2 of 2",
        "Usability findings and changes",
        "Browser walkthroughs and participant observations are evaluated separately.",
    )
    x.heading("Automated walkthroughs")
    x.para(
        "Chromium ran these three scenarios on both builds. The roles describe tasks, with no human participants.",
        "small",
        6,
    )
    x.table(
        [
            "Scenario",
            "Issue found in the prior build",
            "Change verified in the revised build",
        ],
        [
            (
                "Student  /  read a ranking",
                "The card used Poor+ and a numeric threshold without spelling out the category.",
                "The card explains Poor or worse and AQI above 200. Ahmedabad leads with 1,334 reports.",
            ),
            (
                "Teacher  /  explain winter",
                "The card showed 65.5% and a sample size but omitted the count above the threshold.",
                "Winter shows 4,111 of 6,273 PM2.5 readings above 60 µg/m³. Missing readings stay outside the denominator.",
            ),
            (
                "Analyst  /  audit a date",
                "The review table showed one Ahmedabad record for 19 February 2018. The only export saved all 2,009 city-days.",
                "Review CSV exports that one row. The NO and CO values both read 132.47. City CSV retains the wider selection.",
            ),
        ],
        [104, 184, CW - 288],
    )
    x.heading("Human usability test")
    x.para(
        "Protocol for three consenting users. Start each task from reset. T1 asks for the leading city and report count in 60 seconds. T2 covers the winter PM2.5 rate and limit. T3 asks for the leading Delhi station and count. T4 asks why an above-range reading is retained. Allow 90 seconds each for T2–T4.",
        "small",
        6,
    )
    for i in range(1, 4):
        field(
            x,
            "participant_" + str(i),
            f"P{i}    Role, T1–T4 outcomes and observation",
            32,
            154,
        )
    field(x, "findings", "Unassisted task success and main finding", 32, 158)
    field(x, "change", "Participant evidence and change made", 32, 158)
    field(x, "retest", "Retest outcome and remaining limitation", 32, 158)
    x.para(
        "P = unassisted pass within the time limit, A = assisted, F = failed or over time. Only P counts toward the task total. The automated checks above are excluded.",
        "small",
        3,
    )


x = Doc("Evaluation_and_Ethics.pdf", "Evaluation")
evaluation(x)
x.save()
x = Doc("User_Guide.pdf", "User guide")
x.page(
    "Dashboard / Quick start",
    "From national view to station record",
    "Extract the full ZIP and open dashboard/Air_Quality_Atlas.html in Chrome or Edge.",
)
x.image(
    V / "overview.png",
    220,
    "The offline dashboard opens with 24,850 reported AQI days and 26.0% Poor+. No installation is needed.",
)
x.table(
    ["View", "Try this"],
    [
        (
            "01   Overview",
            "Check ≥90% complete. Only the ranking changes. Select Delhi, choose Winter and look for 94.3% Poor+. Reset all restores filters on this tab.",
        ),
        (
            "02   Pollutants",
            "Choose PM10 or click its bar. A grid cell selects city and season. Choose a review date or select a point for flagged readings. A dash means no measurement.",
        ),
        (
            "03   Map & stations",
            "Select Delhi from City or use the map. Scroll to the station table and select DL028 for monthly detail. Use the City control if dots overlap.",
        ),
        (
            "04   Evidence lab",
            "Compare the four fixed historical samples and change the tree threshold. This view uses its own controls. Inspect Ahmedabad records opens the flagged rows.",
        ),
    ],
    [116, CW - 116],
)
x.heading("Read the denominators")
x.para(
    "Poor+ means AQI above 200 among reported days. Coverage divides reported AQI by supplied rows. The pollutant card uses only observations of that pollutant. City CSV saves all selected city-days. Review CSV saves only the flagged rows displayed for the review date.",
    "small",
)
x.para(
    "The separate Python Dash version has three core views and exports all cleaned columns. Install requirements, run python dashboard/app.py and open http://127.0.0.1:8050. Use the offline version for the evidence lab.",
    "small",
)
x.save()
x = Doc("Final_Project_Report.pdf", "Final report")
x.page(
    "01 / Executive summary",
    "Air Quality Atlas",
    "COMSATS University Islamabad  ·  DSC327 Data Visualization Techniques  ·  BDS-6  ·  Group 02",
)
x.para("<b>" + TEAM + "</b>", "small")
x.heading("Which city should receive the first field visit?")
x.para(
    "Ahmedabad leads the raw ranking. Delhi has stronger reporting coverage. Those two observations call for different actions. Audit the Ahmedabad source files and start the station review in Delhi before winter."
)
x.table(
    ["Historical measure", "Result", "How to read it"],
    [
        ("Cities and supplied days", "26  /  29,531", "1 January 2015 to 1 July 2020"),
        ("Reported AQI", "24,850 days", "84.1% of the supplied city-days"),
        ("Poor or worse", "6,456 days", "26.0% of reported AQI values exceed 200"),
        ("Median in-range AQI", "116", "Excludes 543 values above 500"),
        (
            "PM2.5 above 60 µg/m³",
            "9,736 days",
            "39.0% of 24,933 available measurements",
        ),
    ],
    [156, 110, CW - 266],
)
x.box(
    "The result that changed the recommendation",
    "Ahmedabad’s CO and NO columns contain the same number on 1,317 of 1,400 paired dates. In the other 25 cities combined, just 5 of 24,120 pairs match. Check the station export before acting on the city rank.",
)
x.heading("The seasonal result survives")
x.para(
    "Excluding Ahmedabad and all AQI readings above 500 leaves 23,385 reports. The winter Poor+ rate remains 40.2% against 6.0% in monsoon. A seasonal monitoring plan remains justified by this historical comparison."
)
x.heading("What the researcher should compare")
x.para(
    "On the 3,266 Poor+ days with both particle readings, 2,947 exceeded both daily limits. The overlap points to a joint monitoring priority. Additional weather and emissions data are needed to explain the cause."
)
x.para(
    "The data describe historical city observations. They cannot measure personal exposure or establish current air quality. Team contributions and sources appear on page 15.",
    "small",
)
x.page(
    "02 / Problem framing",
    "Stakeholders & objectives",
    "A decision-first approach follows the assigned G2 problem.",
)
x.para(problem)
x.table(
    ["Persona", "Need", "Dashboard path"],
    [
        (
            "City environment officer",
            "Moderate literacy; prioritization, short read and evidence review.",
            "Executive → Geographic → station detail.",
        ),
        (
            "Public-health researcher",
            "High literacy; comparability, denominators, source traceability.",
            "Analytical → anomalies → export + notebooks.",
        ),
    ],
    [126, 205, CW - 331],
)
x.heading("Measurable analytical questions")
x.table(["ID", "Question"], [(q[0], q[1]) for q in questions], [35, CW - 35])
x.page(
    "03 / Data description",
    "Three source tables, two grains",
    "Headline metrics use all supplied observations.",
)
x.table(
    ["Table", "Rows × fields", "Grain / purpose"],
    [
        ("city_day.csv", "29,531 × 16", "City + Date; principal analysis."),
        ("station_day.csv", "108,035 × 16", "StationId + Date; local drill-through."),
        ("stations.csv", "230 × 5", "StationId; city/state/name/status."),
        ("city_centres.csv", "26 × 3", "Approximate city coordinate lookup."),
        ("population_2011.csv", "14 × 3", "Municipal population context."),
        ("india_outline.json", "1 polygon", "Low-resolution background only."),
    ],
    [145, 107, CW - 252],
)
x.heading("Relational design")
x.box(
    "Fact separation",
    "Station metadata (1) → (N) station-day; city lookup (1) → (N) city-day; station-day aggregated by city/date → (1:1) city-day for station counts. This avoids multiplying city observations.",
)
x.para(
    "City-day and station-day both cover 1 January 2015 to 1 July 2020, with uneven start dates across locations. Population is a historical census reference, not contemporary city size. City/state mapping comes from the supplied station metadata. No personal identifiers appear."
)
x.heading("Data requirements")
x.para(
    "The assigned dataset exceeds 5,000 rows and 10 attributes, contains categorical, numeric, temporal and geographic fields, and has authentic missing and extreme values. The TUMI catalogue lists CC0 1.0 for the source dataset; see references."
)
x.page(
    "04 / Data preparation",
    "Preserve evidence, audit exceptions",
    "Reproducible ETL: src/prepare.py and Notebook 01.",
)
x.table(
    ["Decision", "Justification and result"],
    [
        (
            "Parse Date; strip keys",
            "Invalid dates: 0 in both tables; key duplicates: 0.",
        ),
        ("Negative concentrations", "Would become missing; zero negatives found."),
        (
            "Missing numeric readings",
            "Retained, not imputed. Denominators use observed values.",
        ),
        ("Station metadata", "Unknown status for blanks; unique StationId verified."),
        (
            "Out-of-range AQI",
            "543 city / 1,883 station rows above 500 retained and flagged.",
        ),
        (
            "AQI categories",
            "Computed bands agree with original labels for reported city AQI.",
        ),
        (
            "Derived features",
            "Year, month, season, PoorPlus, observed count and daily breach flags.",
        ),
        (
            "Joins",
            "Validated many-to-one lookups; 26 city coordinates, 14 population matches.",
        ),
        (
            "Outlier screening",
            "Log AQI median/MAD per city; ≥30 baseline readings; robust z >3.5.",
        ),
    ],
    [147, CW - 147],
)
x.image(
    F / "12_missingness.png",
    235,
    "Figure 1. City missingness is not uniform: 15.9% AQI, 37.7% PM10, 61.3% Xylene.",
)
x.page(
    "05 / Measurement framework",
    "KPI and threshold definitions",
    "Each pollutant has its own denominator of measured city-days.",
)
x.table(["KPI", "Formula", "Benchmark"], kpis, [125, 205, CW - 330])
x.heading("Five compatible daily concentration standards")
x.table(
    ["Pollutant", "24h limit (µg/m³)", "Observed days", "Breach rate"],
    [
        (p, v, f"{c[p].count():,}", f'{c[p+"_Breach"].mean():.1%}')
        for p, v in LIMITS.items()
    ],
    [120, 135, 120, CW - 375],
)
x.para(
    "CPCB NAAQS (2009) daily standards are used only for PM2.5, PM10, NO2, SO2 and NH3. CO and O3 standards are based on shorter averaging periods; no daily breach flags are inferred. Other pollutants have no compatible daily limit in this comparison. AQI >200 is the Poor-or-worse category boundary, not a pollutant concentration standard."
)
x.box(
    "Important denominator rule",
    "A daily pollutant breach is measured value > threshold. Divide by observed values of that pollutant, not all rows. An annual station-level compliance claim would require the regulatory sampling rules and valid site data.",
)
x.page(
    "06 / City and season",
    "Two rankings, two decisions",
    "Q1 and Q2  /  The reporting threshold applies only to the ranking.",
)
x.image(
    F / "03_city_rank.png",
    252,
    "Figure 2. Sorted bars compare the leading 15 cities using a shared zero baseline. The dashboard foregrounds ten.",
)
x.table(
    ["City", "Poor+ / reported", "Coverage", "AQI >500", "In-range Poor+"],
    [
        (
            k,
            f"{int(a.PoorPlus.sum()):,} / {a.AQI.count():,}",
            f"{a.AQI.count()/len(a):.1%}",
            str(a.AQI_Over500.sum()),
            f'{a.loc[a.AQI_Valid.notna(),"PoorPlus"].mean():.1%}',
        )
        for k in ["Ahmedabad", "Delhi", "Patna"]
        for a in [c[c.City.eq(k)]]
    ],
    [105, 116, 93, 86, CW - 400],
)
x.para(
    "A minimum of 30 reports keeps tiny samples out of the ranking. A separate 90% completeness check makes Delhi the leader. This project benchmark checks supplied rows only. It cannot detect absent calendar dates outside the reporting period.",
    "small",
)
x.table(
    ["Season", "Poor+ / reports", "Poor+ share", "PM2.5 breach", "PM10 breach"],
    [
        (
            k,
            f"{int(g.PoorPlus.sum()):,} / {g.AQI.count():,}",
            f"{g.PoorPlus.mean():.1%}",
            f'{g["PM2.5_Breach"].mean():.1%}',
            f"{g.PM10_Breach.mean():.1%}",
        )
        for k, g in c.groupby("Season")
    ],
    [110, 112, 91, 99, CW - 412],
)
x.para(
    "Within Delhi, winter reached 94.3% (482/511) versus monsoon at 26.6% (168/631). This is a calendar comparison. The archive does not measure weather effects.",
    "small",
)
x.page(
    "07 / Pollutants",
    "Two particles often cross together",
    "Q3  /  Compare like days before interpreting the ranking.",
)
x.image(
    F / "11_pollutants.png",
    210,
    "Figure 3. PM10 crossed its limit on 96.2% of 3,357 measured Poor+ days. PM2.5 crossed on 89.3% of 6,358.",
)
x.image(
    F / "16_paired_particles.png",
    201,
    "Figure 4. On the same 3,266 days, PM10 exceeded its limit on 96.3% and PM2.5 on 91.2%.",
)
x.box(
    "Why matching matters",
    "Only 50.6% of the 6,456 Poor+ days have both measurements. A single day can cross both limits. Counting the overlap once avoids confusing two pollutant events with two days.",
)
x.para(
    "PM10 and PM2.5 correlate with in-range AQI at 0.86 and 0.83 on their respective pairs. AQI itself incorporates pollutants. These associations identify measurements for follow-up and cannot establish an emissions source.",
    "small",
)
x.page(
    "08 / Time and geography",
    "What changed with the city mix?",
    "Q5  /  Compare time and place while retaining the size of each reporting base.",
)
x.image(
    F / "06_trend.png",
    190,
    "Figure 5. January 2015 is based on only 34 reports. The final year ends on 1 July. Seasonal peaks recur as the network changes.",
)
x.para(
    "The pooled Poor+ rate fell from 28.2% in 2018 to 22.5% in 2019. Restricting the comparison to 13 cities with at least 270 reports in each year gives 28.9% and 24.4% respectively. The decline is 4.6 percentage points before rounding. Different coverage still affects the result.",
    "small",
)
x.image(
    F / "09_map.png",
    254,
    "Figure 6. Markers locate approximate city centres. Colour shows Poor+ share and area represents reported days. No interpolation is used.",
)
x.para(
    "The population bubble plot covers 14 of 26 municipalities. Mumbai had a larger 2011 population than Delhi but a lower observed Poor+ share (4.6% versus 65.1%). Their monitoring periods differ. Municipal population is context, never a count of people exposed.",
    "small",
)
x.page(
    "09 / Source integrity",
    "Why Ahmedabad needs an audit",
    "Q4  /  A cross-field check reveals a recurring anomaly in the underlying records.",
)
x.para(
    "On 19 February 2018 the Ahmedabad series records an AQI of 2,049. Its nitric oxide and carbon monoxide columns both read 132.47. The same numeric value across distinct units prompts a field-by-field check against the source."
)
x.table(
    ["City sample", "Paired days", "Exact matches", "Match share"],
    [
        ("Ahmedabad", "1,400", "1,317", "94.07%"),
        ("Other 25 cities", "24,120", "5", "0.02%"),
        ("Ahmedabad, AQI >500", "412", "412", "100.00%"),
    ],
    [183, 111, 110, CW - 404],
)
x.para(
    "The pattern also occurs in station GJ001 at Maninagar. These series may share a source. Agreement between them is insufficient independent confirmation. Exact matches stop after 9 April 2020 in this file. Dropping only matching dates would therefore change the time mix.",
    "small",
)
x.image(
    F / "15_sensitivity.png",
    206,
    "Figure 7. Other cities omits Ahmedabad. Both checks also drops AQI over 500. Winter remains higher under all four definitions.",
)
x.box(
    "Preserve the raw evidence",
    "Request original station exports, units and field mapping for GJ001. The equality pattern cannot establish which field is wrong or explain how the reported AQI was calculated. Keep the observation and its flag together.",
)
x.page(
    "10 / Dashboard design",
    "From overview to station history",
    "Executive summary first, then linked exploration and geographic detail.",
)
x.image(
    V / "overview.png",
    246,
    "Figure 8. The offline dashboard places the denominator, decision and controls above the first two charts.",
)
x.table(
    ["Interaction", "Design rationale"],
    [
        (
            "Rank and timeline",
            "Horizontal lengths compare rates on a 0–100% scale. Position over time shows peaks. Gaps preserve missing months.",
        ),
        (
            "Pollutants",
            "The matrix labels every observed rate. A cell sets city and season together. The distribution marks the daily limit. The scatter displays up to 4,000 systematically spaced pairs.",
        ),
        (
            "Map and stations",
            "City centres provide context. A linked table and station history let a user verify a rate. The extra table also resolves overlapping markers.",
        ),
        (
            "Evidence lab",
            "The fixed sample controls are separate from ordinary filters. This preserves the study population for sensitivity checks and the 2019 holdout.",
        ),
    ],
    [124, CW - 124],
)
x.para(
    "The exploratory notebook includes 16 figures with captions and encoding choices. A treemap sizes cities by Poor+ count within state groups. The population bubble chart uses area for reported days. Neither chart replaces the common-scale ranking for precise comparisons.",
    "small",
)
x.page(
    "11 / Anomaly review",
    "Follow a warning to the record",
    "Q4 and Q5  /  A flag is a request for verification.",
)
x.image(
    F / "13_anomalies.png",
    215,
    "Figure 9. Of 583 flagged city-days, 543 were above 500 and 40 were unusually high within the index range.",
)
x.heading("Two separate checks")
x.para(
    "For each city, take x = ln(1 + AQI) for readings between 0 and 500. Let m be the city median of x and MAD the median of |x − m|. Flag a day when (x − m) / (1.4826 × MAD) exceeds 3.5. Require 30 baseline observations and nonzero MAD. Flag raw AQI above 500 separately."
)
x.para(
    "This historical rule uses the full city baseline, including later dates. It can miss sustained high readings or reflect seasonal changes. No verified incident labels are available to estimate its false-positive rate.",
    "small",
)
x.table(
    ["Delhi station", "Poor+ days", "Reports", "Share", "AQI >500"],
    [
        (
            k,
            f"{int(g.PoorPlus.sum()):,}",
            f"{g.AQI.count():,}",
            f"{g.PoorPlus.mean():.1%}",
            str(g.AQI_Over500.sum()),
        )
        for k in ["DL028", "DL002", "DL021"]
        for g in [s[s.StationId.eq(k)]]
    ],
    [140, 98, 95, 84, CW - 417],
)
x.box(
    "Local follow-up",
    "Review Punjabi Bagh (DL028) and Anand Vihar (DL002). Compare their monthly records, counts and range flags with maintenance logs before scheduling a field visit.",
)
x.page(
    "12 / Emerging trends",
    "Can the model beat yesterday?",
    "An explainable tree tested against a one-day persistence rule.",
)
x.para(
    "A planner wants advance notice of days above 200. A depth-three tree uses yesterday’s AQI, its change from the day before, the previous three-day mean and an October–February flag. Each leaf has at least 100 training rows. Its score is the fraction of training days in that leaf above 200."
)
x.table(
    ["Study choice", "Reason"],
    [
        (
            "2015–18 training",
            "11,479 eligible rows. All features use earlier readings or the calendar.",
        ),
        (
            "2019 holdout",
            "6,359 rows across 22 cities, 1,170 Poor+ outcomes. The partial year 2020 is excluded.",
        ),
        (
            "Eligibility",
            "Exclude Ahmedabad for the field anomaly. Require in-range AQI on the target and each of the three prior calendar days. Missing dates break the sequence.",
        ),
        (
            "Benchmark",
            "Predict Poor+ when yesterday was Poor+. Compare on exactly the same rows.",
        ),
    ],
    [130, CW - 130],
)
x.heading("How the review threshold changes workload")
model = json.loads((CLEAN / "model_summary.json").read_text())
x.table(
    ["Rule", "Hits", "False flags", "Misses", "Precision", "Recall", "F1"],
    [
        (
            label,
            a["hits"],
            a["false_alarms"],
            a["misses"],
            f"{a['precision']:.1%}",
            f"{a['recall']:.1%}",
            f"{a['f1']:.3f}",
        )
        for label, a in [("Repeat", model["baseline"])]
        + [("Tree " + k + "%", v) for k, v in model["thresholds"].items()]
    ],
    [85, 57, 83, 66, 78, 73, CW - 442],
)
x.para(
    "Yesterday accounts for 99.2% of training split importance. The mean accounts for 0.8%. The other inputs were unused. This describes the fitted tree. Correlated features can compete for the same information.",
    "small",
)
x.box(
    "Keep the simple benchmark",
    "At 50%, tree F1 trails persistence by about 0.001. At 20%, it misses 117 fewer days but creates 216 extra false flags. A staffing decision needs explicit costs and a new validation period. This is an exploratory historical test.",
)
evaluation(x)
x.page(
    "15 / Accountability",
    "Sources and team contributions",
    "Group 02  /  Fall 2026  /  DSC327",
)
for label, ref in refs:
    if label != "Course":
        x.para("<b>" + label + "</b> &nbsp; " + h.escape(ref), "small", 6)
x.heading("Team contribution statement")
x.para(
    "<b>Waryaam Tahir</b> (SP24-BDS-052)    /    <b>Sherehyar Khan</b> (SP24-BDS-034)",
    "small", 6,
)
x.para(
    "We submit Air Quality Atlas jointly. The table records our contributions as a team and links each part of the project to the work available for review.",
    "small",
)
x.table(
    ["Area", "Group 02 contribution", "Evidence"],
    [
        ("Preparation", "Preserved the original readings, checked city and station keys and separated missing values from measured zeroes.", "Notebook 01 and data dictionary"),
        ("Analysis", "Compared the rankings at different coverage levels and tested whether the winter pattern survived the exclusion of suspect records.", "Notebook 02 and figures 03, 13 and 15"),
        ("Dashboard", "Linked city rankings to station histories and added a separate export for the selected records under review.", "Map and stations view, Review CSV"),
        ("Evaluation", "Compared the decision tree with persistence, checked the browser workflows and designed four timed usability tasks.", "Notebook 03 and pages 12–14"),
        ("Communication", "Presented the field-visit decision through seven story chapters and a narrated demonstration.", "Web story, report and five-minute video"),
    ],
    [100, 266, CW - 366],
)
x.para(
    "<b>Attribution</b> &nbsp; The build history documents software revisions. It does not measure individual workload. The AI disclosure above applies across the project.",
    "small",
)
x.para(
    "<b>Next steps for research</b> &nbsp; Obtain independent station exports, align municipal boundaries and include meteorology. Evaluate any chosen warning threshold on a new year before operational use.",
    "small",
)
x.save()
# The same decisions drive the web narrative and the seven-page PDF.
scenes = [
    (
        "The first field visit",
        "A city officer can inspect one set of stations before winter. A researcher wants to know whether the ranking is reliable enough to guide that visit. Both start with the same daily records.",
        "01_histogram",
        "The median AQI in the 0–500 range is 116. The long right tail contains many days above 200.",
        "6,456 of 24,850 reports",
        "One in four reported city-days falls in the Poor+ group. A further 4,681 supplied days have no AQI. They carry no evidence of clean air.",
    ),
    (
        "The leader changes with coverage",
        "Ahmedabad has the highest measured Poor+ share. But only 1,334 of its 2,009 supplied days have an AQI. Delhi reported an index on 1,999 of the same number of supplied days.",
        "03_city_rank",
        "Ahmedabad leads at 81.9%. Delhi follows at 65.1%, with 665 more reported days.",
        "One control changes the decision",
        "Require 90% completeness for ranking and Delhi moves to the top. Keep Ahmedabad in the audit queue. A reporting threshold is a choice about evidence quality.",
    ),
    (
        "One date raises a question",
        "On 19 February 2018 the Ahmedabad AQI reads 2,049. In the same row, the NO and CO fields both read 132.47. Their different units make this a useful prompt to check the source.",
        "13_anomalies",
        "Ahmedabad accounts for 412 of the 543 above-range AQI readings in the archive.",
        "1,317 of 1,400 pairs match",
        "The other 25 cities have just five exact matches among 24,120 paired dates. The Maninagar station file repeats the pattern. Request original GJ001 exports and the column mapping before drawing conclusions.",
    ),
    (
        "Winter survives both checks",
        "The original winter Poor+ share is 43.0% versus 10.6% in monsoon. We repeat that comparison with only in-range values, without Ahmedabad, and with both restrictions together.",
        "15_sensitivity",
        "Even the combined restriction leaves a 34.2 percentage point gap. Other cities excludes Ahmedabad.",
        "Prepare before the winter rise",
        "Under both checks, 2,372 of 5,898 winter reports exceed 200. In monsoon, 434 of 7,228 do. Arrange station checks in advance. Calendar season cannot tell us which weather pattern or emission caused a spike.",
    ),
    (
        "A fairer particle comparison",
        "The PM10 breach rate on measured Poor+ days is 96.2%, against 89.3% for PM2.5. These rates use different days. What happens if both measurements must exist together?",
        "16_paired_particles",
        "The identical-day comparison includes 3,266 Poor+ days. Both limits were exceeded on 2,947.",
        "Measure both particles together",
        "A researcher should document the 3,190 Poor+ days missing at least one particle reading. The two pollutants frequently coincide. Their separate breach percentages cannot be added or read as emissions shares.",
    ),
    (
        "Start in Punjabi Bagh",
        "Within Delhi, winter Poor+ reaches 94.3% across 511 reports. The station view helps an officer narrow the first review to a smaller set of locations.",
        "14_station",
        "DL028 recorded 1,164 Poor+ days across 1,472 observations. DL002 recorded 1,207 across 1,583.",
        "Choose the measure before the visit",
        "Punjabi Bagh has the higher rate. Anand Vihar has more observed Poor+ days. Compare paired dates, check equipment logs and retain both sites in the review.",
    ),
    (
        "Choose a defensible rule",
        "A decision tree offers a second way to plan staffing. On eligible days in 2019 it narrowly trails the simple rule of repeating yesterday at the default threshold. The evidence lab makes the cost of a different threshold visible.",
        "model",
        "At a 20% tree threshold, 117 fewer days are missed than with persistence. The price is 216 additional false flags.",
        "Two actions for the next review",
        "The officer should audit Ahmedabad and prepare Delhi station checks before winter. The researcher should verify source columns, compare paired particle readings and validate any new warning rule on an independent year.",
    ),
]
x = Doc("Data_Story_Report.pdf", "Data story")
for i, (title, intro, img, caption, point, action) in enumerate(scenes, 1):
    x.page(
        f"Story {i:02d} / "
        + ("Context" if i == 1 else "Resolution" if i == 7 else "Investigation"),
        title,
        "Air Quality Atlas   /   India, 1 January 2015 to 1 July 2020",
    )
    x.para(intro)
    if img == "model":
        x.table(
            ["Rule", "Correct flags", "False flags", "Missed days", "F1"],
            [
                ("Repeat yesterday", 931, 234, 239, "0.797"),
                ("Tree at 50%", 926, 230, 244, "0.796"),
                ("Tree at 20%", 1048, 450, 122, "0.786"),
            ],
            [125, 105, 100, 100, CW - 430],
        )
        x.para(
            "The test covers 6,359 city-days. It omits Ahmedabad and requires four consecutive days with AQI in range. Testing new thresholds on these records is exploratory. Operational use would require independent evaluation.",
            "small",
        )
        x.para(caption)
    else:
        x.image(F / (img + ".png"), 300, caption)
    x.box(point, action)
    if i == 7:
        x.para(
            "Sources include Rohan Rao’s CPCB archive, the 2009 National Ambient Air Quality Standards and 2011 municipal populations via NITI Aayog. Methods, full links, software credits and AI disclosure appear in the final report and SOURCE_NOTES.md.",
            "small",
        )
    else:
        x.para("Next    /    " + scenes[i][0], "smallbold")
x.save()
# Build the narrative as an offline, keyboard-navigable webpage.
import json

(R.parent / "story.html").write_text(
    (ROOT / "src/story_template.html")
    .read_text(encoding="utf-8")
    .replace("__CHAPTERS__", json.dumps(scenes, ensure_ascii=False)),
    encoding="utf-8",
)
