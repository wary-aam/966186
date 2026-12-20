"""Use a temporary local server to exercise the native Python callbacks."""

from browser_test import ROOT, launch, mark, sync_playwright
import sys, threading, logging
from werkzeug.serving import make_server

sys.path.insert(0, str(ROOT / "dashboard"))
from app import server

logging.getLogger("werkzeug").setLevel(logging.ERROR)
httpd = make_server("127.0.0.1", 0, server, threaded=True)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
try:
    with sync_playwright() as p:
        b = launch(p)
        pg = b.new_page(viewport={"width": 1420, "height": 1000})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        pg.goto("http://127.0.0.1:" + str(httpd.server_port))
        pg.wait_for_selector("#rank .barlayer path")
        assert "24,850" in pg.locator("#cards").inner_text()
        assert pg.locator("#rank .main-svg").first.bounding_box()["height"] > 250
        print("PASS native Dash layout, callbacks and baseline metrics")
        mark(pg, "#rank .barlayer path", 14)
        pg.wait_for_function(
            "document.querySelector('#cards').innerText.includes('1,334')"
        )
        print("PASS native rank click filters Ahmedabad")
        pg.click("#reset")
        pg.wait_for_function(
            "document.querySelector('#cards').innerText.includes('24,850')"
        )
        pg.get_by_text("02 Analytical exploration", exact=True).click()
        pg.wait_for_selector("#breach .barlayer path")
        pg.wait_for_timeout(550)
        mark(pg, "#breach .barlayer path", 1)
        pg.wait_for_function(
            "document.querySelector('#cards').innerText.includes('47.2%')"
        )
        print("PASS native reset, analytical view, PM10 cross-filter")
        pg.get_by_text("03 Geographic & station detail", exact=True).click()
        pg.wait_for_selector("#map .scatterlayer .point")
        pg.wait_for_timeout(550)
        assert "DL028" in pg.locator("#stationtable").inner_text()
        with pg.expect_download() as dl:
            pg.click("#export")
        assert dl.value.suggested_filename.endswith(".csv")
        assert not errors, errors
        print("PASS native map, station table and export with no HTTP or JS errors")
        b.close()
finally:
    httpd.shutdown()
