# Five-minute demo / viva walkthrough

Use the included captioned video as a rehearsal aid. For your final presentation, run the live application and explain the actual interactions in your own words. The following is a suggested timeline. Do not present the historical data as current or claim participant tests have happened until you perform them.

| Time | Action | What to explain |
|---|---|---|
| 00:00–00:30 | Open project and identify Group 02 | The two stakeholders, the decision problem and the historical scope. |
| 00:30–01:00 | Show Notebook 01 and raw/clean data | 29,531 city-days, 108,035 station-days, unique grains, state joins, no zero-filling. |
| 01:00–01:30 | Open executive dashboard | Five KPIs; reported denominators and directional targets. |
| 01:30–02:00 | Click a city rank; select Winter | 81.9% Ahmedabad, 65.1% Delhi; check sample size and coverage. Winter 43% vs monsoon 10.6%. |
| 02:00–02:30 | Reset and open analytical view; change pollutant | CPCB-compatible daily limits; PM10 and PM2.5 exceedance prevalence. |
| 02:30–03:00 | Show seasonal heatmap and scatter | City-season patterns and correlation, not causal attribution. |
| 03:00–03:30 | Click an anomaly date | Above-500 flag versus robust MAD-based outlier; inspect records. |
| 03:30–04:00 | Open geographic view, choose Delhi | City point map, station drill-through, separate grain, population context. |
| 04:00–04:30 | Open Notebook 03 and compare sensitivity | Same five leading cities in strict-range analysis; 13-city panel. |
| 04:30–05:00 | Conclude and reset | Actions by stakeholder, limitations, AI disclosure and pending user testing. |

## Likely viva questions
**Why not fill missing AQI with average?** It would manufacture observations and distort threshold rates. We use observed denominators and report completeness separately.

**Why AQI greater than 200?** CPCB categorizes values above 200 as Poor or worse. This is distinct from pollutant concentration limits.

**Why use 24-hour standards for five pollutants only?** The input grain is daily, so shorter averaging windows for CO/O3 are not directly comparable.

**What does the map show?** Approximate city positions, point color for observed risk, marker area for reported observations; no continuous exposure surface.

**What is the advanced analytics method?** City-specific median and MAD of log-transformed valid-range AQI, robust z > 3.5. Above-500 observations are a separate data-quality flag.

**Why two dashboards?** Native Dash supports Python callbacks and local deployment; self-contained HTML uses the same cleaned evidence and runs without Python or internet.

**Why do you not claim a causal pollutant source?** AQI depends partly on pollutant concentrations, and observational correlations cannot establish source causality.
