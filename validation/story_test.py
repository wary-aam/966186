from browser_test import ROOT, launch, sync_playwright
from urllib.parse import urlsplit, unquote
from pathlib import Path

with sync_playwright() as p:
    b = launch(p)
    pg = b.new_page(viewport={"width": 1320, "height": 850})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    for filename in [
        "START_HERE.html",
        "story.html",
        "dashboard/Air_Quality_Atlas.html",
    ]:
        pg.goto((ROOT / filename).as_uri())
        for href in pg.locator("[href],[src]").evaluate_all(
            "els=>els.map(e=>e.getAttribute('href')||e.getAttribute('src'))"
        ):
            if href and not href.startswith(("#", "data:", "http")):
                assert (
                    (ROOT / filename)
                    .parent.joinpath(unquote(urlsplit(href).path))
                    .is_file()
                ), href
        print("PASS local links", filename)
    pg.goto((ROOT / "story.html").as_uri())
    assert pg.locator("main article").count() == 7
    assert pg.evaluate(
        "Array.from(document.images).every(x=>x.naturalWidth>0&&x.alt.length>0)"
    )
    pg.click("#controls button")
    assert "117 fewer" in pg.inner_text("#change")
    pg.click("#part7 a")
    pg.wait_for_selector("#modelmatrix table")
    print(
        "PASS seven chapters, alternative text, interactive threshold and evidence link"
    )
    for filename in ["story.html", "START_HERE.html"]:
        pg.goto((ROOT / filename).as_uri())
        for width in [1360, 390]:
            pg.set_viewport_size({"width": width, "height": 844})
            assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            if width == 1360:
                pg.screenshot(
                    path=str(ROOT / "validation" / (filename.split(".")[0] + ".png"))
                )
    assert not errors, errors
    print("PASS desktop and phone widths, no JavaScript errors")
    b.close()
