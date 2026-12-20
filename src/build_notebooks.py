from pathlib import Path
import nbformat as n
from nbclient import NotebookClient
import os

from prepare import ROOT

N = ROOT / "notebooks"
N.mkdir(exist_ok=True)
md = n.v4.new_markdown_cell
code = n.v4.new_code_cell
setup = """from pathlib import Path
import sys, json
import pandas as pd, numpy as np
from IPython.display import display, Image, Markdown
ROOT = Path.cwd() if (Path.cwd()/'src').exists() else Path.cwd().parent
assert (ROOT/'src').exists(), 'Open the notebook from the project root or notebooks folder.'
sys.path.insert(0, str(ROOT/'src'))
from prepare import ROOT, RAW, CLEAN, POLLUTANTS, LIMITS, SEASONS
pd.set_option('display.max_columns', 40)
"""


def run_local(nb):
    """Execute the same notebook cells via in-process IPython without sockets."""
    import sys, io
    from contextlib import redirect_stdout, redirect_stderr
    from IPython.core.interactiveshell import InteractiveShell

    shell = InteractiveShell.instance()
    shell.reset(new_session=True)
    for i, cell in enumerate((c for c in nb.cells if c.cell_type == "code"), 1):
        stream = io.StringIO()

        def flush():
            text = stream.getvalue()
            if text:
                cell.outputs.append(n.v4.new_output("stream", name="stdout", text=text))
                stream.seek(0)
                stream.truncate()

        def publish(data, metadata=None, **kwargs):
            flush()
            cell.outputs.append(
                n.v4.new_output("display_data", data=data, metadata=metadata or {})
            )

        original = shell.display_pub.publish
        try:
            shell.display_pub.publish = publish
            with redirect_stdout(stream):
                result = shell.run_cell(cell.source, store_history=False)
            result.raise_error()
            flush()
            cell.execution_count = i
        finally:
            shell.display_pub.publish = original
    n.validate(nb)


def make(name, cells):
    nb = n.v4.new_notebook(
        cells=cells,
        metadata={
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python"},
        },
    )
    path = N / (name + ".ipynb")
    n.write(nb, path)
    client = NotebookClient(
        nb,
        timeout=180,
        kernel_name="python3",
        resources={"metadata": {"path": str(ROOT)}},
    )
    if os.getenv("ATLAS_INPROCESS") == "1":
        old = Path.cwd()
        try:
            os.chdir(ROOT)
            run_local(nb)
        finally:
            os.chdir(old)
    else:
        client.execute()
    n.write(nb, path)
    print("Executed", name, flush=True)


make(
    "01_Data_Preparation",
    [
        md(
            "# Air Quality Atlas | 01 · Data preparation\n**Waryaam Tahir (SP24-BDS-052) · Sherehyar Khan (SP24-BDS-034)**\n\nDSC327 · Group 02\n\n**Question:** Can city and station observations be transformed without inventing missing data?\n\nGrain: one city-date or station-date. Preserve supplied rows, audit errors, join geography/population only after unique-key checks."
        ),
        code(setup),
        md("## 1. Load and profile the three supplied tables"),
        code(
            """raw_city=pd.read_csv(RAW/'city_day.csv.zip')
raw_station=pd.read_csv(RAW/'station_day.csv.zip')
meta=pd.read_csv(RAW/'stations.csv')
for name, df, key in [('City-day',raw_city,['City','Date']),('Station-day',raw_station,['StationId','Date']),('Stations',meta,['StationId'])]:
    print(name, df.shape, 'duplicate keys:',df.duplicated(key).sum())
    display(pd.DataFrame({'dtype':df.dtypes.astype(str),'missing':df.isna().sum(),'missing_pct':(df.isna().mean()*100).round(1)}))
display(raw_city.head(3)); display(raw_city.select_dtypes('number').describe().round(2))"""
        ),
        md(
            "## 2. Cleaning rules and implementation\nNo blanket imputation: a missing pollutant cannot be inferred to be safe. Negative measurements would be marked missing, not zero. Daily thresholds only for pollutants with a matching 24-hour CPCB standard. Retain AQI above 500, flag it, and exclude it from valid-range median and correlation. Poor+ uses all reported nonnegative AQI.\n\nThe complete pipeline is in `src/prepare.py`. The cell below displays and executes its function so the cleaning is inspectable and reproducible."
        ),
        code("""from prepare import prepare
import inspect
print(inspect.getsource(prepare))"""),
        code("""city, station = prepare()
print('Cleaned:', city.shape, station.shape)
display(city.head(3)); display(station.head(3))"""),
        md(
            "## 3. Quality audit and relational integrity\nPopulation is 2011 municipal context only (14 matched cities); do not impute remaining cities. Coordinates are approximate city centres, not monitoring sites. Station reporting counts reflect available records, not station uptime."
        ),
        code(
            """audit=json.loads((CLEAN/'quality_audit.json').read_text())
display(pd.DataFrame([{k:v for k,v in x.items() if k not in ['missing','negative_to_missing']} for x in audit]))
display(pd.DataFrame({x['table']:x['missing'] for x in audit}))
assert not city.duplicated(['City','Date']).any()
assert not station.duplicated(['StationId','Date']).any()
assert city.State.notna().all() and station.State.notna().all()
assert city.Latitude.notna().all()
assert city.PoorPlus.isna().equals(city.AQI.isna())
assert city.AQI_Valid.dropna().between(0,500).all()
assert city[city.Population2011.notna()].City.nunique()==14
print('PASS: unique grains, metadata joins, valid-range AQI, missing denominator and population subset')
display(city.groupby('City').agg(rows=('AQI','size'),reported=('AQI','count'),flagged=('ReviewFlag','sum')).assign(completeness=lambda x:x.reported/x.rows).sort_values('completeness'))"""
        ),
        md(
            "## Output files\n`data/clean/city_daily.csv`, `station_daily.csv`, `city_lookup.csv`, `station_lookup.csv`, `quality_audit.json`. These retain raw values and derived fields. The report data dictionary defines their units, null conventions and keys. No personal data are included."
        ),
    ],
)
import json

cat = json.loads((ROOT / "figures/chart_catalog.json").read_text(encoding="utf-8"))
cells = [
    md(
        "# Air Quality Atlas | 02 · Exploratory visualization\n**Waryaam Tahir (SP24-BDS-052) · Sherehyar Khan (SP24-BDS-034)**\n\n**Purpose:** answer where, when and which pollutants warrant attention. Full dataset; no blanket imputation. Each figure includes its interpretation and encoding justification."
    ),
    code(setup),
    code(
        """from evidence import evidence
from contextlib import redirect_stdout
from io import StringIO
with redirect_stdout(StringIO()):
    summary=evidence()
from explore import explore
catalog = explore()
c = pd.read_csv(CLEAN/'city_daily.csv', parse_dates=['Date'])
print('City-days:', len(c), '| reported AQI:', c.AQI.count(), '| cities:', c.City.nunique())"""
    ),
]
for i, x in enumerate(cat, 1):
    cells.extend(
        [
            md(
                f"## {i:02d} · {x['title']}\n**Insight:** {x['insight']}\n\n**Chart choice:** {x['encoding']}"
            ),
            code(f"display(Image(filename=str(ROOT/'figures'/{x['file']!r})))"),
        ]
    )
cells.extend(
    [
        md(
            "## Analytical question answers\nRates must use observed denominators. The following tables underpin the executive decisions."
        ),
        code("""display(pd.read_csv(CLEAN/'city_risk_summary.csv').head(10))
display(pd.read_csv(CLEAN/'season_risk_summary.csv'))
display(pd.read_csv(CLEAN/'pollutant_breach_summary.csv'))"""),
        md(
            "## Limits\nAQI depends on pollutant concentrations, so correlation is expected and is not causal. The city network changes over time. 2020 ends 1 July. Aggregate city observations cannot establish exposure or legal station compliance. The map is schematic; administrative boundaries are not used for calculations."
        ),
    ]
)
make("02_Exploratory_Visualization", cells)
make(
    "03_Visual_Analytics_and_Decisions",
    [
        md(
            "# Air Quality Atlas | 03 · Visual analytics and decision support\n**Waryaam Tahir (SP24-BDS-052) · Sherehyar Khan (SP24-BDS-034)**\n\nThe visual analytics extension is transparent historical outlier screening, with drill-through to the exact city/date or station. This is not real-time monitoring or prediction."
        ),
        code(setup),
        code(
            """c=pd.read_csv(CLEAN/'city_daily.csv',parse_dates=['Date']); s=pd.read_csv(CLEAN/'station_daily.csv',parse_dates=['Date'])
# Recompute the robust log-AQI baseline independently.
x=np.log1p(c.AQI_Valid)
med=x.groupby(c.City).transform('median');mad=(x-med).abs().groupby(c.City).transform('median')
z=((x-med)/(1.4826*mad.replace(0,np.nan))).where(x.groupby(c.City).transform('count')>=30)
assert np.allclose(z,c.RobustZ,equal_nan=True)
flag=z.gt(3.5)|c.AQI_Over500
assert flag.equals(c.ReviewFlag)
print('High robust anomalies:',z.gt(3.5).sum(),'| Out-of-range:',c.AQI_Over500.sum(),'| Total flags:',flag.sum())
display(c.loc[flag,['City','Date','AQI','RobustZ','AQI_Over500']].sort_values('AQI',ascending=False).head(12))
display(Image(filename=str(ROOT/'figures/13_anomalies.png')))"""
        ),
        md(
            "## Sensitivity: do out-of-range values change the rankings?\nMain rate includes all reported values, while strict-range rate removes values above 500 from both numerator and denominator. This checks whether a city priority is dependent on potential data artifacts."
        ),
        code(
            """allrate=c.groupby('City').PoorPlus.agg(['mean','count']).rename(columns={'mean':'All_reported_rate','count':'All_n'})
strict=c[c.AQI_Valid.notna()].groupby('City').PoorPlus.agg(['mean','count']).rename(columns={'mean':'Strict_range_rate','count':'Strict_n'})
compare=allrate.join(strict).sort_values('All_reported_rate',ascending=False)
compare['Difference_pp']=100*(compare.All_reported_rate-compare.Strict_range_rate)
display(compare.head(10).round(3))
# Comparable panel: cities with at least 270 reported dates in each full year.
a=c[c.Year.isin([2018,2019])].groupby(['City','Year']).PoorPlus.count().unstack(fill_value=0)
common=a[(a[2018]>=270)&(a[2019]>=270)].index
q=c[c.City.isin(common)&c.Year.isin([2018,2019])]
print('Comparable panel cities:',list(common));display(q.groupby('Year').PoorPlus.agg(['mean','count']))"""
        ),
        md(
            "## Evidence for pollutant prioritization\nUse exceedance among poor days as an association screen, not source apportionment. Compare completeness and the paired sample sizes."
        ),
        code("""poor=c[c.PoorPlus.eq(1)]
t=pd.DataFrame([{'Pollutant':p,'Limit':v,'All measured':c[p].count(),'All breach rate':c[p+'_Breach'].mean(),'Poor+ measured':poor[p].count(),'Poor+ breach rate':poor[p+'_Breach'].mean(),'Paired valid-range AQI n':c[[p,'AQI_Valid']].dropna().shape[0],'Pearson r':c[[p,'AQI_Valid']].corr().iloc[0,1]} for p,v in LIMITS.items()]);display(t.round(3))
display(Image(filename=str(ROOT/'figures/11_pollutants.png')))"""),
        md(
            "## Source integrity and matched days\nTest exact numeric equality only where both CO and NO exist. Different pollutants can coincide by chance. Persistent equality warrants checking the original instrument export. It does not prove why AQI is high."
        ),
        code("""from evidence import evidence
from contextlib import redirect_stdout
from io import StringIO
with redirect_stdout(StringIO()):
    summary=evidence()
pairs=c.dropna(subset=['CO','NO']).copy()
pairs['Equal']=pairs.CO.eq(pairs.NO)
display(pairs.groupby(pairs.City.eq('Ahmedabad')).Equal.agg(['count','sum','mean']))
ah=pairs[pairs.City.eq('Ahmedabad')]
display(ah.groupby('Year').Equal.agg(['count','sum','mean']))
assert ah[ah.AQI_Over500].Equal.sum()==412
station=s[s.City.eq('Ahmedabad')].dropna(subset=['CO','NO'])
display(station.groupby('StationId').size())
assert station.CO.eq(station.NO).sum()==1317
display(pd.read_csv(CLEAN/'sensitivity.csv'))
paired=poor.dropna(subset=['PM2.5','PM10'])
display(pd.crosstab(paired['PM2.5_Breach'],paired.PM10_Breach,margins=True))
print('Matched share of Poor+ days:',round(len(paired)/len(poor),4))
display(Image(filename=str(ROOT/'figures/15_sensitivity.png')))"""),
        md(
            "## Can a tree beat repeating yesterday?\nUse the prior three consecutive calendar days to predict the target day. Train through 2018 and test on eligible 2019 days only. Omit Ahmedabad throughout as a sensitivity scenario. Features are the prior AQI, trailing mean, previous change and the October–February indicator. The score is a training-leaf frequency. Examine thresholds without refitting."
        ),
        code(
            """import inspect, evidence as ev
print(inspect.getsource(ev.evidence))
test=pd.read_csv(CLEAN/'holdout_2019.csv')
assert test.Date.str.startswith('2019').all() and 'Ahmedabad' not in set(test.City)
print('Training and test rows:',summary['train'],summary['test'])
display(pd.DataFrame({'repeat':summary['baseline'],**summary['thresholds']}).T.round(4))
display(pd.Series(summary['importance']).rename('Impurity importance'))
print(summary['rules'])
assert ev.counts(test.ActualPoor,test.TreeScore.ge(.5))==summary['thresholds']['50']"""
        ),
        md(
            "Default tree F1 is 0.796 versus 0.797 for persistence. The 20% cut-off misses fewer days but gives 450 false flags. Use this as a staffing trade-off only. The 2019 sample is selective, adjacent dates are dependent, and the threshold would need fresh validation. Impurity importance is descriptive."
        ),
        md("## Station drill-through for Delhi"),
        code(
            """st=s[s.City.eq('Delhi')].groupby(['StationId','StationName']).PoorPlus.agg(['mean','count']).reset_index();display(st[st['count']>=30].sort_values('mean',ascending=False).head(10))
display(Image(filename=str(ROOT/'figures/14_station.png')))"""
        ),
        md(
            "## Automated insights (Lab 15-inspired extension)\nThe dashboard creates deterministic, filter-aware text from computed values rather than relying on an external LLM. This prevents invented figures and works offline. It cannot infer emissions sources or policy effects. An AI assistant helped generate code and draft text; all conclusions require student review and human validation."
        ),
        code("""def insight(d):
    if d.empty:return 'No matching observations.'
    r=d.groupby('City').PoorPlus.agg(['mean','count']);r=r[r['count']>=30].sort_values('mean',ascending=False)
    risk=f'{r.index[0]}: {r.iloc[0]["mean"]:.1%} Poor+ (n={r.iloc[0]["count"]:,.0f})' if len(r) else 'No city meets the sample threshold'
    return f'{len(d):,} supplied rows; {d.AQI.notna().mean():.1%} AQI completeness; {risk}; {d.ReviewFlag.sum():,} review flags.'
print(insight(c));print(insight(c[(c.City=='Delhi')&(c.Season=='Winter')]))
print(insight(c.iloc[:0]))"""),
        md(
            "## Action\nEnvironment officer: prioritize seasonal preparedness in high-burden cities, then inspect raw station records and verify flagged AQI before escalation. Public-health researcher: use coverage-aware comparisons, obtain population and exposure data with compatible boundaries, and test meteorological and emissions explanations separately."
        ),
    ],
)
