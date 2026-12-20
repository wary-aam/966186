"""Native Dash version. Run from any working directory: python dashboard/app.py."""

from pathlib import Path
import sys, json
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, State, ctx, no_update

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from prepare import LIMITS, SEASONS

C = pd.read_csv(ROOT / "data/clean/city_daily.csv", parse_dates=["Date"])
S = pd.read_csv(ROOT / "data/clean/station_daily.csv", parse_dates=["Date"])
M = pd.read_csv(ROOT / "data/clean/city_lookup.csv")
OUTLINE = json.loads((ROOT / "data/raw/india_outline.json").read_text())
BANDS = [
    "Good",
    "Satisfactory",
    "Moderate",
    "Poor",
    "Very Poor",
    "Severe",
    "Over 500",
    "Missing",
]
P = list(LIMITS)
TEAL = "#007f86"
ORANGE = "#bd541f"
app = Dash(
    __name__,
    title="Air Quality Atlas",
    assets_folder=str(Path(__file__).parent / "assets"),
)
server = app.server


def dropdown(i, options, value="All"):
    return dcc.Dropdown(
        id=i,
        options=[{"label": x, "value": x} for x in options],
        value=value,
        clearable=False,
    )


def graph(i, title, desc):
    return html.Section(
        [
            html.H2(title),
            html.P(desc, className="sub"),
            dcc.Graph(id=i, config={"displaylogo": False, "responsive": True}),
        ],
        className="panel",
    )


def card(title, val, note):
    return html.Article(
        [html.Span(title), html.B(val), html.Small(note)], className="kpi"
    )


def pct(x):
    return f"{x:.1%}" if pd.notna(x) else "—"


def number(x):
    return f"{x:,.0f}" if pd.notna(x) else "—"


def filter_data(d, state, city, start, end, season):
    mask = d.Date.between(
        pd.Timestamp(start or "2015-01-01"), pd.Timestamp(end or "2020-07-01")
    )
    if state != "All":
        mask &= d.State.eq(state)
    if city != "All":
        mask &= d.City.eq(city)
    if season != "All":
        mask &= d.Season.eq(season)
    return d.loc[mask]


def style(f, x=None, y=None):
    f.update_layout(
        template="plotly_white",
        font=dict(family="Segoe UI, Arial", color="#18313c", size=12),
        margin=dict(l=45, r=20, t=18, b=48),
        height=365,
        showlegend=False,
    )
    f.update_xaxes(title=x, automargin=True, gridcolor="#e3eae9")
    f.update_yaxes(title=y, automargin=True, gridcolor="#e3eae9")
    return f


def empty():
    return style(
        go.Figure().add_annotation(
            text="No observations in selection",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )
    )


def bar(x, y, orient="v", color=TEAL):
    return go.Figure(go.Bar(x=x, y=y, orientation=orient, marker_color=color))


def tbl(d):
    return html.Div(
        html.Table(
            [
                html.Thead(html.Tr([html.Th(x) for x in d.columns])),
                html.Tbody(
                    [
                        html.Tr([html.Td(str(x) if pd.notna(x) else "—") for x in row])
                        for row in d.itertuples(index=False, name=None)
                    ]
                ),
            ]
        ),
        className="tablewrap",
    )


app.layout = html.Div(
    [
        html.Header(
            [
                html.Small("DSC327 · GROUP 02 · WARYAAM TAHIR & SHEREHYAR KHAN"),
                html.H1("Air Quality Atlas"),
                html.P(
                    "India · Historical evidence for city environment officers and public-health researchers"
                ),
            ]
        ),
        html.Main(
            [
                html.Div(
                    [
                        html.Div(
                            [
                                html.Label("State"),
                                dropdown("state", ["All"] + sorted(M.State.unique())),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("City"),
                                dropdown("city", ["All"] + sorted(M.City.unique())),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Inclusive dates"),
                                dcc.DatePickerRange(
                                    id="date",
                                    min_date_allowed="2015-01-01",
                                    max_date_allowed="2020-07-01",
                                    start_date="2015-01-01",
                                    end_date="2020-07-01",
                                    display_format="YYYY-MM-DD",
                                ),
                            ]
                        ),
                        html.Div(
                            [
                                html.Label("Season"),
                                dropdown("season", ["All"] + SEASONS),
                            ]
                        ),
                        html.Div(
                            [html.Label("Pollutant"), dropdown("poll", P, "PM2.5")]
                        ),
                        html.Div(
                            [
                                html.Button("Reset all", id="reset"),
                                html.Button("Export selected", id="export"),
                                dcc.Download(id="download"),
                            ]
                        ),
                    ],
                    className="filters dashfilters",
                ),
                dcc.Tabs(
                    id="view",
                    value="v0",
                    children=[
                        dcc.Tab(label="01 Executive overview", value="v0"),
                        dcc.Tab(label="02 Analytical exploration", value="v1"),
                        dcc.Tab(label="03 Geographic & station detail", value="v2"),
                    ],
                ),
                html.Div(id="summary", className="callout", role="status"),
                html.Div(id="cards", className="cards"),
                html.Div(
                    [
                        graph(
                            "rank",
                            "City priority ranking",
                            "Poor+ share; at least 30 reported AQI days. Click a bar to link all views.",
                        ),
                        graph(
                            "trend",
                            "Monthly risk trend",
                            "Pooled city-day rate; missing months remain gaps.",
                        ),
                        graph(
                            "seasonfig",
                            "Seasonal risk",
                            "Calendar seasons; not observed weather.",
                        ),
                        graph(
                            "bands",
                            "Reported AQI categories",
                            "Missing is separate; above 500 shown separately.",
                        ),
                    ],
                    id="v0",
                    className="grid",
                ),
                html.Div(
                    [
                        graph(
                            "breach",
                            "Pollutant exceedance rates",
                            "Observed denominator per pollutant; click a bar to select it.",
                        ),
                        graph(
                            "heat",
                            "City × season breach matrix",
                            "Click a cell to select its city.",
                        ),
                        graph(
                            "dist",
                            "Concentration distribution",
                            "Dashed line marks the daily standard.",
                        ),
                        graph(
                            "scatter",
                            "Pollutant and AQI co-occurrence",
                            "Valid-range AQI only; systematic display sample up to 5,000 pairs.",
                        ),
                        html.Section(
                            [
                                html.H2("Historical anomaly review"),
                                html.P(
                                    "City-specific robust high anomaly or AQI > 500. Click a date to inspect.",
                                    className="sub",
                                ),
                                dcc.Graph(id="anomaly"),
                                html.Div(id="review"),
                            ],
                            className="panel wide",
                        ),
                    ],
                    id="v1",
                    className="grid",
                ),
                html.Div(
                    [
                        graph(
                            "map",
                            "Geographic pattern",
                            "Approximate city centres; marker color = risk; area = observed days. Click to drill through.",
                        ),
                        graph(
                            "pop",
                            "Population context",
                            "Census 2011 matched municipal populations only; not exposure.",
                        ),
                        html.Section(
                            [
                                html.H2("Station drill-through"),
                                html.P(
                                    "Select a city above or click map. Station-day records are separate.",
                                    className="sub",
                                ),
                                dcc.Graph(id="station"),
                                html.Div(id="stationtable"),
                            ],
                            className="panel wide",
                        ),
                    ],
                    id="v2",
                    className="grid",
                ),
                html.Footer(
                    "Historical data only · CPCB standards (2009) · Kaggle / Rohan Rao · Census 2011 via NITI Aayog · No causal or real-time claim"
                ),
            ],
            className="main",
        ),
    ]
)


@app.callback(
    Output("v0", "style"),
    Output("v1", "style"),
    Output("v2", "style"),
    Input("view", "value"),
)
def show(v):
    return tuple({} if v == x else {"display": "none"} for x in ["v0", "v1", "v2"])


@app.callback(
    Output("state", "value"),
    Output("city", "value"),
    Output("date", "start_date"),
    Output("date", "end_date"),
    Output("season", "value"),
    Output("poll", "value"),
    Input("reset", "n_clicks"),
    Input("rank", "clickData"),
    Input("heat", "clickData"),
    Input("map", "clickData"),
    Input("pop", "clickData"),
    Input("breach", "clickData"),
    prevent_initial_call=True,
)
def link(reset, rank, heat, mp, pop, breach):
    trigger = ctx.triggered_id
    if trigger == "reset":
        return "All", "All", "2015-01-01", "2020-07-01", "All", "PM2.5"
    ev = {"rank": rank, "heat": heat, "map": mp, "pop": pop, "breach": breach}.get(
        trigger
    )
    if not ev:
        return (no_update,) * 6
    p = ev["points"][0]
    if trigger == "breach":
        return no_update, no_update, no_update, no_update, no_update, p["x"]
    city = p.get("customdata") if trigger in ("map", "pop") else p.get("y")
    if city not in set(M.City):
        return (no_update,) * 6
    return "All", city, no_update, no_update, no_update, no_update


@app.callback(
    Output("download", "data"),
    Input("export", "n_clicks"),
    State("state", "value"),
    State("city", "value"),
    State("date", "start_date"),
    State("date", "end_date"),
    State("season", "value"),
    prevent_initial_call=True,
)
def export(n, state, city, start, end, season):
    return dcc.send_data_frame(
        filter_data(C, state, city, start, end, season).to_csv,
        "selected_city_days.csv",
        index=False,
    )


@app.callback(
    [Output("cards", "children"), Output("summary", "children")]
    + [
        Output(x, "figure")
        for x in [
            "rank",
            "trend",
            "seasonfig",
            "bands",
            "breach",
            "heat",
            "dist",
            "scatter",
            "anomaly",
            "map",
            "pop",
            "station",
        ]
    ]
    + [Output("review", "children"), Output("stationtable", "children")],
    Input("state", "value"),
    Input("city", "value"),
    Input("date", "start_date"),
    Input("date", "end_date"),
    Input("season", "value"),
    Input("poll", "value"),
    Input("anomaly", "clickData"),
)
def update(state, city, start, end, season, poll, click):
    d = filter_data(C, state, city, start, end, season)
    s = filter_data(S, state, city, start, end, season)
    n = d.AQI.count()
    coverage = n / len(d) if len(d) else np.nan
    cards = [
        card("Reported AQI days", number(n), f"of {len(d):,} supplied rows"),
        card("Poor+ city-days", pct(d.PoorPlus.mean()), "AQI > 200 · goal: 0%"),
        card(
            "Median AQI (0–500)",
            number(d.AQI_Valid.median()),
            "100 = Satisfactory upper bound",
        ),
        card(
            poll + " breach rate",
            pct(d[poll + "_Breach"].mean()),
            f"24h limit {LIMITS[poll]} µg/m³",
        ),
        card("AQI completeness", pct(coverage), "90% project benchmark"),
    ]
    if d.empty:
        return (
            cards,
            "No matching city-days. Reset or change filters.",
            *([empty()] * 12),
            html.P("No records"),
            html.P("No records"),
        )
    g = (
        d.groupby("City")
        .PoorPlus.agg(["mean", "count"])
        .reset_index()
        .merge(M, on="City")
    )
    r = g[g["count"] >= 30].sort_values("mean", ascending=False)
    summary = (
        f"{len(d):,} city-days selected. "
        + (
            f'{r.iloc[0].City} leads eligible cities ({pct(r.iloc[0]["mean"])} Poor+).'
            if len(r)
            else "No city has 30 reported days."
        )
        + f" {d.ReviewFlag.sum():,} records flagged. Historical screening, not compliance certification."
    )
    a = r.head(15).iloc[::-1]
    rank = style(bar(a["mean"] * 100, a.City, "h"), "Poor+ share (%)")
    rank.update_xaxes(range=[0, 100])
    tr = d.set_index("Date").PoorPlus.resample("MS").mean() * 100
    trend = style(
        go.Figure(
            go.Scatter(
                x=tr.index,
                y=tr,
                mode="lines+markers",
                line_color=TEAL,
                connectgaps=False,
            )
        ),
        None,
        "Poor+ share (%)",
    )
    trend.update_yaxes(range=[0, 100])
    se = style(
        bar(SEASONS, d.groupby("Season").PoorPlus.mean().reindex(SEASONS) * 100),
        None,
        "Poor+ share (%)",
    )
    se.update_yaxes(range=[0, 100])
    bands = style(
        bar(
            BANDS,
            d.AQI_Band.mask(d.AQI_Over500, "Over 500")
            .value_counts()
            .reindex(BANDS, fill_value=0),
            color=[TEAL] * 3 + [ORANGE] * 4 + ["#72858b"],
        ),
        None,
        "City-days",
    )
    b = style(
        bar(
            P,
            [d[x + "_Breach"].mean() * 100 for x in P],
            color=[ORANGE if x == poll else TEAL for x in P],
        ),
        None,
        "Breach share (%)",
    )
    b.update_yaxes(range=[0, 100])
    h = d.pivot_table(
        index="City", columns="Season", values=poll + "_Breach", aggfunc="mean"
    ).reindex(columns=SEASONS)
    heat = style(
        go.Figure(
            go.Heatmap(
                z=h.values * 100,
                x=h.columns,
                y=h.index,
                zmin=0,
                zmax=100,
                colorscale=[[0, "#eff7f6"], [1, TEAL]],
                colorbar=dict(title="%"),
            )
        )
    )
    heat.update_layout(height=440)
    dist = style(
        go.Figure(go.Histogram(x=d[poll].dropna(), nbinsx=45, marker_color=TEAL)),
        poll + " (µg/m³)",
        "City-days",
    )
    dist.add_vline(x=LIMITS[poll], line_dash="dash", line_color=ORANGE)
    q = d.dropna(subset=[poll, "AQI_Valid"])
    q = q.iloc[:: max(1, int(np.ceil(len(q) / 5000)))]
    scatter = style(
        go.Figure(
            go.Scatter(
                x=q[poll],
                y=q.AQI_Valid,
                mode="markers",
                text=q.City,
                marker=dict(color=TEAL, opacity=0.45, size=5),
            )
        ),
        poll + " (µg/m³)",
        "AQI (0–500)",
    )
    f = d[d.ReviewFlag]
    anomaly = style(
        go.Figure(
            go.Scatter(
                x=f.Date,
                y=f.AQI,
                mode="markers",
                text=f.City,
                marker=dict(color=np.where(f.AQI_Over500, ORANGE, TEAL), size=7),
            )
        ),
        None,
        "Reported AQI",
    )
    review = f
    if ctx.triggered_id == "anomaly" and click:
        review = f[f.Date.eq(pd.Timestamp(click["points"][0]["x"]).normalize())]
    review = (
        review.assign(
            Reason=np.where(
                review.AQI_Over500, "Above official range", "Robust high anomaly"
            )
        )
        .sort_values("AQI", ascending=False)[["City", "Date", "AQI", "Reason"]]
        .head(100)
    )
    review.Date = review.Date.dt.strftime("%Y-%m-%d")
    mp = go.Figure()
    for poly in OUTLINE:
        mp.add_trace(
            go.Scatter(
                x=[p[0] for p in poly],
                y=[p[1] for p in poly],
                mode="lines",
                line=dict(color="#a5b6b6", width=1),
                fill="toself",
                fillcolor="#e4edeb",
                hoverinfo="skip",
            )
        )
    m = g[g["count"] > 0]
    mp.add_trace(
        go.Scatter(
            x=m.Longitude,
            y=m.Latitude,
            mode="markers",
            text=m.City,
            customdata=m.City,
            marker=dict(
                size=np.maximum(6, np.sqrt(m["count"]) * 0.64),
                color=m["mean"] * 100,
                cmin=0,
                cmax=100,
                colorscale=[[0, "#a9d7d3"], [1, ORANGE]],
                showscale=True,
                colorbar=dict(title="Poor+ %"),
                line=dict(color="#18313c", width=1),
            ),
            hovertemplate="%{text} · %{marker.color:.1f}% Poor+<extra></extra>",
        )
    )
    mp = style(mp, "Longitude (°E)", "Latitude (°N)")
    mp.update_xaxes(range=[67, 98])
    mp.update_yaxes(range=[7, 37], scaleanchor="x")
    mp.update_layout(height=450)
    p = m.dropna(subset=["Population2011"])
    pop = style(
        go.Figure(
            go.Scatter(
                x=p.Population2011 / 1e6,
                y=p["mean"] * 100,
                mode="markers+text",
                text=p.City.where(
                    p.City.isin(["Ahmedabad", "Delhi", "Patna", "Mumbai"]), ""
                ),
                customdata=p.City,
                textposition="top center",
                marker=dict(
                    color=TEAL,
                    size=np.maximum(6, np.sqrt(p["count"]) * 0.65),
                    opacity=0.7,
                ),
            )
        ),
        "2011 population (millions)",
        "Poor+ share (%)",
    )
    pop.update_yaxes(range=[0, 100])
    pop.update_layout(height=450)
    st = (
        s.groupby(["StationId", "City"])
        .PoorPlus.agg(["mean", "count"])
        .reset_index()
        .sort_values("mean", ascending=False)
    )
    a = st[st["count"] >= 30].head(15).iloc[::-1]
    station = style(bar(a["mean"] * 100, a.StationId, "h"), "Poor+ share (%)")
    station.update_xaxes(range=[0, 100])
    st["Poor+ share"] = st["mean"].map(pct)
    return (
        cards,
        summary,
        rank,
        trend,
        se,
        bands,
        b,
        heat,
        dist,
        scatter,
        anomaly,
        mp,
        pop,
        station,
        tbl(review),
        tbl(
            st[["StationId", "City", "count", "Poor+ share"]].rename(
                columns={"count": "Reported days"}
            )
        ),
    )


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
