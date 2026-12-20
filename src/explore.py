"""Static exploratory figures, analytical tables and evidence captions (all city-day data)."""

from pathlib import Path
import json, numpy as np, pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Rectangle
from prepare import ROOT, CLEAN, RAW, LIMITS, SEASONS, POLLUTANTS

FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)
TEAL = "#007f86"
ORANGE = "#b34c1a"
INK = "#18313c"
GRAY = "#819399"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.titlecolor": INK,
        "axes.titleweight": "bold",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.grid": False,
        "savefig.facecolor": "white",
    }
)


def explore():
    c = pd.read_csv(CLEAN / "city_daily.csv", parse_dates=["Date"])
    s = pd.read_csv(CLEAN / "station_daily.csv", parse_dates=["Date"])
    m = pd.read_csv(CLEAN / "city_lookup.csv")
    facts = []

    def plot(name, title, caption, rationale, draw, figsize=(10.2, 5.2)):
        fig, ax = plt.subplots(figsize=figsize)
        draw(ax)
        ax.set_title(title, loc="left", pad=15)
        fig.tight_layout(pad=2)
        fig.savefig(FIG / (name + ".png"), dpi=170, bbox_inches="tight")
        plt.close(fig)
        facts.append(
            {
                "file": name + ".png",
                "title": title,
                "insight": caption,
                "encoding": rationale,
            }
        )

    rank = (
        c.groupby("City")
        .PoorPlus.agg(["mean", "count"])
        .sort_values("mean", ascending=False)
    )
    r = rank[rank["count"] >= 30]
    p = list(LIMITS)
    br = c[[x + "_Breach" for x in p]].mean() * 100

    def hist(ax):
        ax.hist(
            c.AQI_Valid.dropna(),
            bins=np.arange(0, 525, 25),
            color=TEAL,
            edgecolor="white",
        )
        ax.axvline(200, color=ORANGE, ls="--", label="Poor begins above 200")
        ax.set(xlabel="Reported AQI (valid range 0–500)", ylabel="City-days")
        ax.legend(frameon=False)

    plot(
        "01_histogram",
        "Most valid-range AQI readings cluster below 200",
        "Median valid-range AQI = 116; 543 readings above 500 are kept separately.",
        "Equal-width 25-point bins show distribution without hiding the threshold.",
        hist,
    )

    def box(ax):
        sns.boxplot(
            data=c,
            x="Season",
            y="AQI_Valid",
            order=SEASONS,
            ax=ax,
            color="#8ac5c2",
            fliersize=1.5,
        )
        ax.axhline(200, color=ORANGE, ls="--")
        ax.set(xlabel="", ylabel="AQI (0–500)")

    plot(
        "02_boxplot",
        "Winter and post-monsoon show higher AQI distributions",
        "Winter has the highest pooled Poor+ share (43.0%); monsoon has 10.6%.",
        "Boxes encode median, quartiles and spread; points retain outliers within the valid range.",
        box,
    )

    def rankplot(ax):
        a = r.head(15).iloc[::-1]
        ax.barh(
            a.index,
            a["mean"] * 100,
            color=[ORANGE if x == r.index[0] else TEAL for x in a.index],
        )
        ax.bar_label(ax.containers[0], fmt="%.1f%%", padding=3, fontsize=9)
        ax.set(xlim=(0, 100), xlabel="Poor+ share of reported AQI (%)")
        ax.grid(axis="x", alpha=0.2)

    plot(
        "03_city_rank",
        "Ahmedabad leads reported Poor+ share; Delhi follows",
        "Ahmedabad 81.9% (n=1,334; 412 values above 500); Delhi 65.1% (n=1,999).",
        "Sorted horizontal bars use a common zero baseline; ≥30 observations for ranking.",
        rankplot,
        (10.2, 6.2),
    )

    def scatter(ax):
        q = c.dropna(subset=["PM2.5", "AQI_Valid"])
        ax.scatter(
            q["PM2.5"], q.AQI_Valid, s=5, alpha=0.17, color=TEAL, rasterized=True
        )
        ax.axvline(60, color=ORANGE, ls="--")
        ax.axhline(200, color=ORANGE, ls=":")
        ax.set(xlabel="PM2.5 (µg/m³)", ylabel="AQI (0–500)")

    plot(
        "04_scatter",
        "PM2.5 and AQI tend to rise together",
        "Pearson r=0.83 on paired valid-range AQI and PM2.5 observations; not a causal estimate.",
        "Position on two continuous scales and transparency reveal association and density.",
        scatter,
    )

    def corr(ax):
        z = c[["AQI_Valid"] + p].corr()
        sns.heatmap(
            z,
            annot=True,
            fmt=".2f",
            vmin=-1,
            vmax=1,
            cmap="vlag",
            center=0,
            ax=ax,
            square=True,
            cbar_kws={"label": "Pearson r"},
        )
        ax.set_xticklabels(["AQI"] + p, rotation=30, ha="right")
        ax.set_yticklabels(["AQI"] + p, rotation=0)

    plot(
        "05_correlation",
        "Particulate matter has the strongest AQI associations",
        "PM10 r=0.86 and PM2.5 r=0.83; pairwise samples differ and AQI is derived from pollutants.",
        "Diverging, fixed -1 to +1 color scale plus numbers preserve sign and magnitude.",
        corr,
        (8.2, 6.2),
    )

    def trend(ax):
        q = c.set_index("Date").PoorPlus.resample("MS").mean() * 100
        ax.plot(q.index, q, color=TEAL, lw=2)
        ax.scatter(q.index, q, s=9, color=TEAL)
        ax.set(ylim=(0, 100), ylabel="Poor+ share (%)", xlabel="Month")
        ax.grid(axis="y", alpha=0.25)
        ax.text(
            0.99,
            0.94,
            "2020 ends 1 July",
            ha="right",
            transform=ax.transAxes,
            color=INK,
        )

    plot(
        "06_trend",
        "Recurring peaks are visible in the pooled monthly risk series",
        "The annual pooled rate fell from 41.9% in 2015 to 10.4% in partial 2020; the monitored city mix changed.",
        "Time on x-axis and lines communicate seasonality; no future extrapolation.",
        trend,
    )

    def bubble(ax):
        g = r.reset_index().merge(m, on="City").dropna(subset=["Population2011"])
        ax.scatter(
            g.Population2011 / 1e6,
            g["mean"] * 100,
            s=g["count"] * 0.15,
            clip_on=False,
            alpha=0.65,
            color=TEAL,
            edgecolor=INK,
        )
        [
            ax.annotate(
                x.City,
                (x.Population2011 / 1e6, x["mean"] * 100),
                xytext=(4, 4),
                textcoords="offset points",
                fontsize=8,
            )
            for _, x in g.iterrows()
            if x.City
            in ["Ahmedabad", "Delhi", "Patna", "Mumbai", "Bengaluru", "Lucknow"]
        ]
        ax.set(
            xlabel="2011 municipal population (millions)",
            ylabel="Poor+ share (%)",
            ylim=(0, 100),
        )
        ax.grid(alpha=0.15)

    plot(
        "07_bubble",
        "Large cities do not necessarily have the highest risk",
        "Only 14 of 26 cities match the population lookup; population is context, not exposure.",
        "Bubble area encodes reported AQI days; x population, y rate (advanced multivariate chart).",
        bubble,
    )

    def tree(ax):
        # Slice-and-dice treemap: parent width = state Poor+ count; child height = city share of state count.
        counts = c[c.PoorPlus.eq(1)].groupby(["State", "City"]).size()
        total = counts.sum()
        left = 0
        for j, (st, a) in enumerate(counts.groupby(level=0, sort=False)):
            w = a.sum() / total
            bottom = 0
            for (_, city), v in a.items():
                h = v / a.sum()
                ax.add_patch(
                    Rectangle(
                        (left, bottom),
                        w,
                        h,
                        facecolor=[
                            "#006e69",
                            "#27546c",
                            "#a54216",
                            "#d7a875",
                            "#425f66",
                        ][j % 5],
                        edgecolor="white",
                        linewidth=1.2,
                    )
                )
                if w > 0.075 and h > 0.14:
                    ax.text(
                        left + w / 2,
                        bottom + h / 2,
                        f"{city}\n{v:,}",
                        ha="center",
                        va="center",
                        color="white" if j % 5 != 3 else INK,
                        fontsize=8,
                        fontweight="bold",
                    )
                bottom += h
            left += w
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.axis("off")

    plot(
        "08_treemap",
        "Poor+ observations are concentrated in a handful of cities",
        "6,456 Poor+ observations in total; counts reflect monitoring duration as well as risk.",
        "Hierarchical slice-and-dice treemap: state parent width and city child area encode count.",
        tree,
        (11, 5.7),
    )

    def geo(ax):
        for poly in json.loads((RAW / "india_outline.json").read_text()):
            x, y = np.array(poly).T
            ax.fill(x, y, color="#e3ecea", edgecolor="#9eb4b1", lw=0.6)
        g = rank.reset_index().merge(m, on="City")
        sc = ax.scatter(
            g.Longitude,
            g.Latitude,
            c=g["mean"] * 100,
            s=g["count"] * 0.07,
            cmap="GnBu",
            vmin=0,
            vmax=100,
            edgecolor=INK,
            linewidth=0.5,
        )
        plt.colorbar(sc, ax=ax, label="Poor+ share (%)")
        for _, x in g.iterrows():
            if x.City in [
                "Ahmedabad",
                "Delhi",
                "Patna",
                "Lucknow",
                "Mumbai",
                "Chennai",
                "Guwahati",
                "Kolkata",
            ]:
                ax.annotate(
                    x.City,
                    (x.Longitude, x.Latitude),
                    xytext=(4, 4),
                    textcoords="offset points",
                    fontsize=8,
                )
        ax.set(
            xlim=(66, 99), ylim=(7, 37), xlabel="Longitude (°E)", ylabel="Latitude (°N)"
        )
        ax.set_aspect("equal")

    plot(
        "09_map",
        "High reported risk clusters in several northern cities",
        "Point map locates observed cities, not continuous national pollution; city centres are approximate.",
        "Position encodes geographic location; marker area shows observed AQI count, hue shows risk.",
        geo,
        (9, 7.5),
    )

    def seasonheat(ax):
        h = (
            c.pivot_table(
                index="City", columns="Season", values="PM2.5_Breach"
            ).reindex(columns=SEASONS)
            * 100
        )
        h = h.loc[r.index]
        sns.heatmap(
            h,
            vmin=0,
            vmax=100,
            cmap="crest",
            ax=ax,
            cbar_kws={"label": "Breach rate (%)"},
            mask=h.isna(),
        )
        ax.set(xlabel="", ylabel="")
        ax.tick_params(axis="y", labelsize=8)

    plot(
        "10_season_heatmap",
        "PM2.5 exceedances vary by city and season",
        "Pooled PM2.5 breach rate is 65.5% in winter and 13.5% in monsoon.",
        "Fixed sequential palette on a city × season grid; blank means missing evidence.",
        seasonheat,
        (9.7, 8.2),
    )

    def breach(ax):
        overall = br.values
        poor = c[c.PoorPlus.eq(1)][[x + "_Breach" for x in p]].mean().values * 100
        x = np.arange(len(p))
        ax.bar(x - 0.19, overall, 0.38, label="All measured days", color=TEAL)
        ax.bar(x + 0.19, poor, 0.38, label="Poor+ measured days", color=ORANGE)
        ax.set(xticks=x, xticklabels=p, ylim=(0, 100), ylabel="Breach rate (%)")
        ax.legend(frameon=False)
        ax.grid(axis="y", alpha=0.2)

    plot(
        "11_pollutants",
        "PM10 and PM2.5 dominate measured exceedances",
        "PM10: 47.2% overall / 96.2% on Poor+ days; PM2.5: 39.0% / 89.3%. Separate observed denominators.",
        "Grouped bars compare like-for-like rate definitions across pollutants; no causal attribution.",
        breach,
    )

    def quality(ax):
        a = c[POLLUTANTS + ["AQI"]].isna().mean().sort_values() * 100
        ax.barh(a.index, a, color=[ORANGE if x >= 30 else TEAL for x in a])
        ax.bar_label(ax.containers[0], fmt="%.1f%%", padding=3, fontsize=9)
        ax.set(xlim=(0, 100), xlabel="Missing share of supplied city-day rows (%)")

    plot(
        "12_missingness",
        "Missing readings are uneven across pollutants",
        "AQI is missing on 15.9% of rows; Xylene on 61.3%; PM10 on 37.7%.",
        "Sorted bar length supports data quality comparison; missing is not zero.",
        quality,
        (9.5, 6),
    )

    def anomaly(ax):
        f = c[c.ReviewFlag]
        a = f[f.AQI_Over500]
        b = f[~f.AQI_Over500]
        ax.scatter(a.Date, a.AQI, s=9, alpha=0.6, color=ORANGE, label="Above 500")
        ax.scatter(b.Date, b.AQI, s=18, color=TEAL, label="Robust high anomaly")
        ax.axhline(500, color=GRAY, ls="--")
        ax.set(xlabel="Date", ylabel="Reported AQI")
        ax.legend(frameon=False)
        ax.grid(axis="y", alpha=0.2)

    plot(
        "13_anomalies",
        "Extreme AQI values warrant source verification",
        "583 city-days flagged; 543 outside the official range and 40 robust high anomalies within range.",
        "Time and value retain the extreme observations; separate colors identify the review rule.",
        anomaly,
    )

    def station(ax):
        a = s[s.City.eq("Delhi")].groupby("StationId").PoorPlus.agg(["mean", "count"])
        a = a[a["count"] >= 30].sort_values("mean").tail(10)
        ax.barh(a.index, a["mean"] * 100, color=TEAL)
        ax.bar_label(ax.containers[0], fmt="%.1f%%", padding=3, fontsize=9)
        ax.set(xlim=(0, 100), xlabel="Poor+ share (%)")

    plot(
        "14_station",
        "Delhi station-level data reveal local variation",
        "DL028 has 79.1% Poor+ across 1,472 AQI observations; DL002 has 76.2% across 1,583.",
        "Horizontal bars compare station-day rates, a distinct grain from city-day rates.",
        station,
    )

    def quality_audit(ax):
        data = pd.read_csv(CLEAN / "sensitivity.csv")
        colors = [ORANGE, TEAL, INK, "#597286"]
        labels = ["All reports", "In range", "Other cities", "Both checks"]
        for i, (key, g) in enumerate(data.groupby("Scenario", sort=False)):
            z = g.set_index("Season").loc[["Winter", "Monsoon"]].PoorShare * 100
            ax.plot(z.values, [3 - i, 3 - i], color="#9ab8b8", lw=3)
            for j, (k, v) in enumerate(z.items()):
                ax.scatter(
                    v,
                    3 - i,
                    marker=["o", "s"][j],
                    s=125,
                    color=[ORANGE, TEAL][j],
                    label=k if i == 0 else None,
                    zorder=4,
                )
                ax.text(
                    v + (1.8 if j == 0 else -1.2),
                    3 - i,
                    f"{v:.1f}%",
                    va="center",
                    ha="left" if j == 0 else "right",
                    color=INK,
                    fontsize=11,
                )
        ax.set(
            yticks=range(4),
            yticklabels=labels[::-1],
            xlim=(0, 100),
            ylim=(-0.6, 3.6),
            xlabel="Poor+ share of reported city-days (%)",
        )
        ax.legend(loc="upper right", frameon=False)
        ax.grid(axis="x", alpha=0.18)

    plot(
        "15_sensitivity",
        "The winter gap survives both data checks",
        "With Ahmedabad and AQI above 500 excluded, 40.2% of winter reports versus 6.0% of monsoon reports were Poor+.",
        "Paired markers show seasonal gaps on a common percentage scale. Other cities excludes Ahmedabad. Both checks also removes readings above 500.",
        quality_audit,
        (10.5, 4.55),
    )

    def matched(ax):
        q = c[c.PoorPlus.eq(1)].dropna(subset=["PM2.5", "PM10"])
        v = (2 * q["PM2.5_Breach"] + q.PM10_Breach).value_counts().reindex([0, 2, 1, 3])
        ax.barh(
            ["Neither", "PM2.5 only", "PM10 only", "Both"],
            v / len(q) * 100,
            color=["#667881", TEAL, TEAL, ORANGE],
            height=0.58,
        )
        for i, n in enumerate(v):
            x = 100 * n / len(q)
            ax.text(
                x - 2 if x > 80 else x + 1.2,
                i,
                f"{int(n):,} ({n/len(q):.1%})",
                ha="right" if x > 80 else "left",
                va="center",
                color="white" if x > 80 else INK,
                fontweight="bold",
            )
        ax.set(xlim=(0, 100), xlabel="Share of 3,266 paired Poor+ days (%)")
        ax.grid(axis="x", alpha=0.15)

    plot(
        "16_paired_particles",
        "Both particle limits were exceeded on nine in ten paired days",
        "Of 6,456 Poor+ days, only 3,266 had both readings. The two limits were crossed together on 2,947.",
        "Mutually exclusive categories use the same denominator. Direct count labels make the small single-pollutant groups visible.",
        matched,
        (11.6, 4.5),
    )
    (FIG / "chart_catalog.json").write_text(
        json.dumps(facts, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    r.to_csv(CLEAN / "city_risk_summary.csv")
    c.groupby("Season").PoorPlus.agg(["mean", "count"]).reindex(SEASONS).to_csv(
        CLEAN / "season_risk_summary.csv"
    )
    pd.DataFrame(
        {
            "Pollutant": p,
            "DailyLimit_ug_m3": list(LIMITS.values()),
            "Observed": [c[x].count() for x in p],
            "Breaches": [int(c[x + "_Breach"].sum()) for x in p],
            "BreachRate": [c[x + "_Breach"].mean() for x in p],
            "PoorPlusObserved": [c[c.PoorPlus.eq(1)][x].count() for x in p],
            "PoorPlusBreachRate": [
                c[c.PoorPlus.eq(1)][x + "_Breach"].mean() for x in p
            ],
        }
    ).to_csv(CLEAN / "pollutant_breach_summary.csv", index=False)
    print(f"{len(facts)} figures rendered.")
    return facts


if __name__ == "__main__":
    explore()
