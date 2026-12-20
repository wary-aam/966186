"""Repeatable automated tasks. These are software checks, never participant observations."""

from browser_test import ROOT, launch, sync_playwright
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, csv, sys


def check(pg, path, baseline=False):
    pg.goto(path.as_uri())
    pg.wait_for_selector("#rank button")
    print("Prior build" if baseline else "Team edition")
    rank = pg.locator("#rank button").first.inner_text()
    assert "Ahmedabad" in rank and "1,334" in rank
    print(
        "Student path | top city and denominator verified. Plain-language Poor+ definition on card:",
        "Poor or worse" in pg.inner_text("#cards"),
    )
    pg.select_option("#season", "Winter")
    assert "65.5%" in pg.inner_text("#cards") and "6,273" in pg.inner_text("#cards")
    print(
        "Teacher path | winter PM2.5 rate and denominator verified. Exceedance numerator on card:",
        "4,111" in pg.inner_text("#cards"),
    )
    if not baseline:
        assert "Poor or worse" in pg.inner_text("#cards") and "4,111" in pg.inner_text(
            "#cards"
        )
    pg.click("#reset")
    pg.click("#tab2")
    pg.select_option("#city", "Delhi")
    assert "DL028" in pg.locator("#stationtable tbody tr").first.inner_text()
    assert "1,472" in pg.locator("#stationtable tbody tr").first.inner_text()
    print("Station path | Delhi to DL028 with 1,472 reported days verified.")
    pg.click("#reset")
    pg.click("#tab1")
    pg.select_option("#city", "Ahmedabad")
    pg.select_option("#flagdate", "2018-02-19")
    assert "2049" in pg.inner_text("#review")
    with pg.expect_download() as dl:
        pg.click("#export" if baseline else "#flagExport")
    with open(dl.value.path(), encoding="utf-8") as f:
        records = list(csv.DictReader(f))
    print(
        "Analyst path | review rows:",
        pg.locator("#review tbody tr").count(),
        "exported rows:",
        len(records),
    )
    if not baseline:
        assert (
            len(records) == 1
            and records[0]["Date"] == "2018-02-19"
            and records[0]["City"] == "Ahmedabad"
        )
        assert records[0]["NO"] == records[0]["CO"] == "132.47"
        pg.select_option("#flagdate", "All")
        assert "412" in pg.inner_text("#flagExport")
        pg.click("#reset")
        assert "583" in pg.inner_text("#flagExport")
        print(
            "Review CSV | exact row and date, city, NO and CO, city reset and full reset all verified."
        )
    else:
        assert len(records) == 2009


with sync_playwright() as p, TemporaryDirectory() as temp:
    b = launch(p)
    pg = b.new_page(accept_downloads=True)
    if "--compare" in sys.argv:
        old = Path(temp) / "prior.html"
        old.write_bytes(
            subprocess.check_output(
                ["git", "show", "a50c4f1:dashboard/Air_Quality_Atlas.html"], cwd=ROOT
            )
        )
        check(pg, old, True)
    check(pg, ROOT / "dashboard/Air_Quality_Atlas.html")
    b.close()
