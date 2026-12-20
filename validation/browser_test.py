"""End-to-end tests against the extracted offline page. Any failed check stops the run."""

import os, time, csv
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "validation"


def launch(p):
    return p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), headless=True)


def mark(pg, selector, index=0):
    el = pg.locator(selector).nth(index)
    el.scroll_into_view_if_needed()
    box = el.bounding_box()
    assert box
    pg.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)


def run(p):
    b = launch(p)
    pg = b.new_page(viewport={"width": 1370, "height": 880}, accept_downloads=True)
    pg.set_default_timeout(12000)
    errors = []
    requests = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("request", lambda r: requests.append(r.url))
    t = time.monotonic()
    pg.goto((ROOT / "dashboard/Air_Quality_Atlas.html").as_uri())
    pg.wait_for_selector("#trend .main-svg")
    print("Load to trend SVG, seconds", round(time.monotonic() - t, 2))

    def check(name, x):
        assert x, name
        print("PASS", name, flush=True)

    def snap(name):
        pg.evaluate("window.scrollTo(0,0)")
        pg.mouse.move(5, 5)
        pg.wait_for_timeout(240)
        pg.screenshot(path=str(V / (name + ".png")))

    def text(s):
        return pg.locator(s).inner_text()

    def val(s):
        return pg.locator(s).input_value()

    check(
        "overview KPIs",
        all(x in text("#cards") for x in ["24,850", "26.0%", "116", "39.0%", "84.1%"]),
    )
    snap("overview")
    pg.check("#coverage")
    check(
        "completeness changes leader without discarding card rows",
        text("#rank .rbar:first-of-type").startswith("Delhi")
        and "24,850" in text("#cards"),
    )
    pg.locator("#rank button").first.click()
    check(
        "rank selection links city and trend",
        val("#city") == "Delhi" and "1,999" in text("#cards"),
    )
    pg.click("#reset")
    pg.select_option("#state", "Kerala")
    check("state constrains city list", pg.locator("#city option").count() == 4)
    pg.click("#reset")
    pg.fill("#start", "2019-01-01")
    pg.fill("#end", "2019-12-31")
    check("year range", "7,071" in text("#cards"))
    pg.fill("#end", "2017-01-01")
    check(
        "reversed dates handled",
        "after end" in text("#summary") and pg.locator("#export").is_disabled(),
    )
    pg.click("#reset")
    pg.locator("#seasonchart button").first.click()
    check(
        "winter links all cards",
        val("#season") == "Winter"
        and "6,243" in text("#cards")
        and "65.5%" in text("#cards"),
    )
    pg.click("#reset")
    pg.click("#tab1")
    snap("analysis")
    check(
        "all flagged rows and paired PM data",
        pg.locator("#review tbody tr").count() == 583 and "2,947" in text("#pairs"),
    )
    mark(pg, "#breach .barlayer path", 1)
    check(
        "pollutant bar updates KPI and distribution",
        val("#poll") == "PM10"
        and "47.2%" in text("#cards")
        and "100 µg/m³" in text("#distnote"),
    )
    pg.locator('#heat button[aria-label^="Delhi · Winter"]').click()
    check(
        "heatmap cell cross-filters both dimensions",
        val("#city") == "Delhi"
        and val("#season") == "Winter"
        and "94.3%" in text("#cards"),
    )
    with pg.expect_download() as download:
        pg.click("#export")
    with open(download.value.path(), encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    check(
        "CSV export contains only 511 Delhi winter rows",
        len(rows) == 511
        and all(x["Season"] == "Winter" and x["City"] == "Delhi" for x in rows),
    )
    pg.click("#reset")
    mark(pg, "#anomaly .scatterlayer .point")
    check(
        "anomaly point filters the table",
        val("#flagdate") != "All"
        and val("#flagdate") in text("#review")
        and pg.locator("#review tbody tr").count() < 26,
    )
    pg.click("#tab2")
    snap("geographic")
    mark(pg, "#map .scatterlayer .point", 0)
    check(
        "map marker to stations",
        val("#city") != "All" and val("#city") in text("#stationtable"),
    )
    pg.select_option("#city", "Delhi")
    pg.locator("#stationtable button").first.click()
    check(
        "station to monthly record",
        "DL028" in text("#localtitle") and pg.locator("#local .main-svg").count() > 0,
    )
    pg.click("#tab3")
    snap("evidence")
    pg.select_option("#scenario", index=3)
    check(
        "strict sample",
        "40.2%" in text("#compare")
        and "6.0%" in text("#compare")
        and "23,385" in text("#verdict"),
    )
    pg.select_option("#cutoff", "20")
    check(
        "model threshold",
        "450" in text("#modelmatrix") and "122" in text("#modelmatrix"),
    )
    pg.click("#trace")
    check(
        "investigation link", val("#city") == "Ahmedabad" and "2049" in text("#review")
    )
    pg.click("#reset")
    pg.select_option("#city", "Aizawl")
    pg.fill("#end", "2016-02-01")
    check("empty selection", "No city-days" in text("#summary"))
    pg.click("#reset")
    for width in [390, 768, 1150]:
        pg.set_viewport_size({"width": width, "height": 844})
        for i in range(4):
            pg.click("#tab" + str(i))
            pg.wait_for_timeout(260)
            check(
                "no horizontal page overflow, width "
                + str(width)
                + " tab "
                + str(i + 1),
                pg.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),
            )
    check("no JS exceptions " + str(errors), not errors)
    check(
        "offline open without external requests",
        not [r for r in requests if r.startswith("http")],
    )
    b.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        run(p)
