# Air Quality Atlas | Group 02

COMSATS University Islamabad · BDS-6 · DSC327 Data Visualization Techniques · Fall 2026

**Extract the entire ZIP and open START_HERE.html.** Chrome and Edge can run the main dashboard without a server, account, internet connection or API key. Keep the folders together for links to the story, guide and reports.

| Team member | Registration |
|---|---|
| Waryaam Tahir | SP24-BDS-052 |
| Sherehyar Khan | SP24-BDS-034 |

The team contribution statement is on page 15 of the final report. Group 02 is credited jointly for the submitted analysis and software. Tools and AI assistance are listed in SOURCE_NOTES.md.

## A 90-second walkthrough

1. Open **Overview**. Ahmedabad leads at 81.9%, with AQI on 66.4% of its supplied rows. Check **≥90% complete**. Delhi now leads. Only the ranking uses that optional rule.
2. Select **Delhi**, then **Winter**. The Poor+ share is 94.3% of 511 reports. Use **Reset all** before comparing cities again.
3. Open **Pollutants**. The paired comparison shows both particle limits exceeded together on 2,947 of 3,266 measured Poor+ city-days. A heatmap cell applies city and season together. City CSV retains the filter scope and five pollutant columns. Review CSV saves just the flagged rows shown for the selected date.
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
python validation/role_walkthroughs.py
python src/build_reports.py
python validation/story_test.py
python validation/recorder_test.py
python validation/data_tests.py
python validation/verify_project.py
```

The PDF builder preserves collected peer-test responses. If the two reports contain conflicting records, it stops before rebuilding. The story template is in src/story_template.html. Normal notebook generation uses nbclient. Set `ATLAS_INPROCESS=1` for an in-process IPython run. For an installed Chromium executable, set `CHROMIUM_PATH` to the executable file. To recreate the synthetic narration on Linux also install FFmpeg with libx264, run `python -m pip install espeakng-loader==0.2.4`, then run `python src/build_demo.py`. The ready-to-play video requires no Python packages.

## Evaluation

Page 14 of the final report and page 2 of Evaluation_and_Ethics.pdf distinguish automated scenarios from human observations. The three role labels are task descriptions. Human evidence is a separate requirement. The offline recorder updates both documents together.

1. Open **Peer_Test.html** in Chrome or Edge. Ask three consenting users to try the four tasks separately. Each may have any role. The answer key is for the observer only.
2. Record the actual outcomes, times, feedback, relevant changes and retest status. Keep the tab open until saved. No information is sent online.
3. Choose **Save both PDFs**, select this project's **reports** folder, allow access and confirm the update. If the browser does not support folder access, use the two-file download option in the recorder. Review the saved result before sharing it.
4. The source comparison can be repeated with `python validation/role_walkthroughs.py --compare` from the Git checkout. It compares the existing technical revision to the previous build. The test uses temporary files only.

## GitHub submission

The extracted project is a Git checkout on branch main, with its existing history and no configured remote. Extract the entire ZIP including the hidden .git directory. Open Command Prompt in the project folder and check `git status`. After collecting genuine peer results, add the two changed reports and any actual interface revisions. Use the team's own Git identity.

```bat
git add reports
git commit -m "Record peer testing and observed changes"
git remote add origin https://github.com/ACCOUNT/REPOSITORY.git
git push -u origin main
```

Use the URL of your own empty repository in the remote command. If the reports have already been committed, skip the first two commands. Verify that the instructor can access the shared link. A shared private repository limits exposure of the included names and registration numbers. Earlier build commits identify the software that prepared the files. They do not measure the work done by each student.
