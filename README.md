# Air Quality Atlas — India (2015–2020)

**DSC327 Data Visualization Techniques · Group 02 · BDS-6**

Historical decision-support project for a city environment officer and public-health researcher. Covers the assigned 26-city air quality dataset, station evidence, five CPCB daily concentration standards, seasonal patterns, coverage and anomaly review.

## Start here
1. Extract the entire ZIP. Keep its directory structure intact.
2. **No installation / offline:** double-click `dashboard/Air_Quality_Atlas.html` (Chrome, Edge or Firefox). Plotly and all dashboard data are embedded. No server, network, API key or CDN required.
3. **Python Dash:** open Command Prompt in the extracted folder, then run:
   ```bat
   py -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   python dashboard/app.py
   ```
   Browse to http://127.0.0.1:8050. Keep the terminal open. If using an existing Python/Jupyter environment, install requirements in that environment instead. On macOS/Linux use `python3 -m venv .venv` and `source .venv/bin/activate`.
4. **Notebooks:** run `python -m notebook` and open `notebooks/01_Data_Preparation.ipynb`, `02_Exploratory_Visualization.ipynb`, `03_Visual_Analytics_and_Decisions.ipynb` in order. Outputs are already executed and saved. Run All to reproduce. The notebooks locate the project root from either the project or notebooks folder.

## Deliverable index
| Requirement | File / evidence |
|---|---|
| Two-page proposal | reports/Project_Proposal.pdf |
| Cleaned dataset and dictionary | data/clean/ and reports/Data_Dictionary.pdf |
| Reproducible preparation / EDA | notebooks/ and src/prepare.py, src/explore.py |
| 14 exploratory charts | figures/ and executed Notebook 02 |
| Three-view interactive dashboard | dashboard/Air_Quality_Atlas.html and dashboard/app.py |
| One-page dashboard guide | reports/User_Guide.pdf |
| Visual analytics | Notebook 03 and anomaly review view |
| Narrative | reports/Data_Story_Report.pdf (7 pages), story.html |
| Final report | reports/Final_Project_Report.pdf (13 pages) |
| Evaluation | reports/Evaluation_and_Ethics.pdf (2 pages) |
| Five-minute demo | demo/ (captioned walkthrough and presentation script) |
| Version control | local Git history bundle and instructions below |
| Verification | validation/ (browser results, notebooks execution, screenshots, data tests) |

## Dashboard demonstration
- Executive view: 5 KPIs, city priority rank, monthly trend, seasonal rates, AQI category counts.
- Analytical view: 5 compatible daily pollutant limits, seasonal matrix, histogram, association scatter, anomalous city-date review.
- Geographic view: offline point map, population context and station-level ranking/table. Click city ranking or heatmap/map marker to filter the selection. Use Reset all to return to the full dataset.
- Filters: State, City, date range, Season, Pollutant. Pollutant controls analytical panels; other filters affect the full dashboard. Export selected city-day observations. HTML export contains the dashboard's selected fields; Dash export contains the complete cleaned rows.

## Rebuild from source (optional)
```bat
python src/prepare.py
python src/explore.py
python src/build_offline.py
python src/build_notebooks.py
python src/build_reports.py
python validation/data_tests.py
```
Report generation requires DejaVu Sans fonts (system installation; not included). On Windows adjust the font directory in `src/build_reports.py` if regenerating PDFs. Existing PDFs need no dependencies. Browser validation uses Chromium + Playwright; set `CHROMIUM_PATH` if needed. Source files are documented for review; the offline HTML is generated from template, engine and CSS.

## Required actions before submission
- Review the code and results; fill actual names, IDs and contribution statement in `src/build_reports.py` and regenerate the report, or edit the cover/contribution using a PDF editor.
- Run the Dash application on your machine. Dash was not available in the build environment and installation was blocked; its Python source was syntax-checked, but no live Dash test is claimed.
- Conduct the three real-user usability tests in the evaluation report. Record honest task outcomes, issues, actual changes and retest evidence. The automated browser checks are **not** user testing.
- Push the local Git history to your own GitHub repository and add the shared link. Do not claim publication before pushing.
- Review/record the final five-minute demonstration in your own voice and explain the work during viva. The provided walkthrough is AI-generated from real project output.

## GitHub setup
A Git bundle preserves local project-build commits, not claims about team member work. After extracting, run the following **from the parent directory** (replace the remote URL with your own empty GitHub repository):
```bat
git clone AirQuality_Atlas\project_history.bundle AirQuality_Atlas_repo
cd AirQuality_Atlas_repo
git branch -M main
git remote set-url origin https://github.com/YOUR-ACCOUNT/YOUR-REPO.git
git push -u origin main
```
Copy demo assets or any final edits into that repo, commit your genuine changes and push. GitHub may reject files over 100 MB; no project file exceeds that limit. Include the AI disclosure and cite datasets/libraries. Source data is historical, not current air quality. See `SOURCE_NOTES.md` and the final report for references and limits.
