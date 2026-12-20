# Air Quality Atlas | Group 02

COMSATS University Islamabad · BDS-6 · DSC327 Data Visualization Techniques · Fall 2026

**Extract the entire ZIP and open START_HERE.html.** Chrome and Edge can run the main dashboard without a server, account, internet connection or API key. Keep the folders together for links to the story, guide and reports.

## A 90-second walkthrough

1. Open **Overview**. Ahmedabad leads at 81.9%, with AQI on 66.4% of its supplied rows. Check **≥90% complete**. Delhi now leads. Only the ranking uses that optional rule.
2. Select **Delhi**, then **Winter**. The Poor+ share is 94.3% of 511 reports. Use **Reset all** before comparing cities again.
3. Open **Pollutants**. The paired comparison shows both particle limits exceeded together on 2,947 of 3,266 measured Poor+ city-days. A heatmap cell applies city and season together. Export CSV retains the filter scope and five pollutant columns.
4. In **Map & stations**, choose Delhi and select **DL028** to inspect its monthly history.
5. **Evidence lab** uses separate fixed samples. Exclude Ahmedabad and AQI above 500. Winter still leads monsoon, 40.2% to 6.0%. Try 20% on the model control. Review demand increases and missed days decrease.

## Deliverables

| Location | Evidence |
|---|---|
| reports/Project_Proposal.pdf | Two pages, 190-word problem, two personas, five questions and five KPIs |
| data/raw, data/clean, reports/Data_Dictionary.pdf | Original records, cleaned tables, audit, joins, model outputs and definitions |
| notebooks/01, 02 and 03 | Executed preparation, exploration and decision analysis |
| figures/ | 16 exploratory figures and a caption and encoding catalogue |
| dashboard/Air_Quality_Atlas.html | Primary four-view offline dashboard |
| dashboard/app.py | Additional native Python Dash implementation of the three core views |
| reports/User_Guide.pdf | One-page guide |
| story.html and reports/Data_Story_Report.pdf | Interactive web story and seven-page narrative |
| reports/Final_Project_Report.pdf | 15 pages, including evaluation on pp. 13–14 and contributions on p. 15 |
| reports/Evaluation_and_Ethics.pdf | Same two-page evaluation section in standalone form |
| demo/ | Five-minute MP4, timed captions, script and scene text |
| validation/ | Repeatable tests, test output and screenshots |
| SOURCE_NOTES.md | Datasets, methods, tools and AI disclosure |

## Reproduction

The Python stack was exercised on Python 3.12. In Windows Command Prompt, from the extracted project folder, run the following if you want to use the code. The offline dashboard needs none of these installations.

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python dashboard/app.py
```

Open http://127.0.0.1:8050 for the additional Dash version. Stop it using Ctrl+C. On macOS or Linux use `python3 -m venv .venv` and `source .venv/bin/activate`. The Python version exports all clean columns. Use the offline dashboard for the matched-pair panel, evidence lab, ranking completeness switch and station histories.

For interactive work, start `python -m notebook` in the project root and run the notebooks in numerical order. Each notebook displays its calculations, questions and interpretation. The preparation script and notebooks preserve observations and use separate source grains. The exported notebook outputs were run with in-process IPython. For a scripted rebuild, use the following order.

```bat
python src/prepare.py
python src/evidence.py
python src/explore.py
python src/build_notebooks.py
python src/build_offline.py
python -m playwright install chromium
python validation/browser_test.py
python validation/dash_test.py
python src/build_reports.py
python validation/story_test.py
python validation/data_tests.py
python validation/verify_project.py
```

The PDF builder recreates blank editable forms. Save completed reports separately before rebuilding. The story template is in src/story_template.html. Normal notebook generation uses nbclient. Set `ATLAS_INPROCESS=1` for an in-process IPython run. For an installed Chromium executable, set `CHROMIUM_PATH` to the executable file. To recreate the synthetic narration on Linux also install FFmpeg with libx264, run `python -m pip install espeakng-loader==0.2.4`, then run `python src/build_demo.py`. The ready-to-play video requires no Python packages.

## Submission records

Use the fillable fields on pages 14 and 15 of the final report. Record actual findings from three consenting users and the changes made, each member’s identity and contribution, and the shared GitHub link. Blank fields mean evidence has not been supplied. Save using a PDF form reader without flattening. After completing page 14, `python src/sync_evaluation.py` copies the six evaluation fields into the standalone report, or fill the standalone copy directly. The script checks for conflicting entries. Automated tests provide separate technical evidence.

## Git history

The ZIP includes a local `project_history.bundle`. It contains the supplied build history plus technical revisions. The build identities do not establish individual student authorship. A bundle is a portable Git archive. A shared GitHub URL is a separate course requirement.

From the **parent** of the extracted AirQuality_Atlas folder, restore the repository before making final changes.

```bat
git clone AirQuality_Atlas\project_history.bundle AirQuality_Atlas_repo
cd AirQuality_Atlas_repo
git log --oneline
```

Work in the restored folder. Set the origin to the team's own empty GitHub repository using `git remote set-url origin YOUR_GITHUB_REPOSITORY_URL`. Enter that URL in the final report. Save the filled forms in this repository, review the changes with `git status`, then make a genuine commit and push.

```bat
git add reports
git commit -m "Record team contributions and observed usability findings"
git push -u origin main
```

Commit any actual dashboard and test changes with their files as well. Share access with the instructor and verify the URL. If you edited the extracted folder first, copy those updated files into the restored folder before committing. The Git bundle itself is excluded from the repository to avoid storing the history recursively.
