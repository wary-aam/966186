"""Use clearly marked temporary fixtures to check the recorder. Never modify project PDFs."""

from browser_test import ROOT, launch, sync_playwright
from pypdf import PdfReader
from tempfile import TemporaryDirectory
from pathlib import Path
import os

paths = [
    ROOT / "reports" / f
    for f in ["Final_Project_Report.pdf", "Evaluation_and_Ethics.pdf"]
]
original = [p.read_bytes() for p in paths]
with sync_playwright() as p, TemporaryDirectory() as folder:
    b = launch(p)
    pg = b.new_page(viewport={"width": 1360, "height": 870}, accept_downloads=True)
    pg.set_default_timeout(9000)
    errors = []
    requests = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("request", lambda r: requests.append(r.url))
    pg.goto((ROOT / "Peer_Test.html").as_uri())
    assert pg.evaluate("typeof PDFLib!=='undefined'")
    if os.environ.get("ATLAS_PREVIEW"):
        pg.screenshot(path=os.environ["ATLAS_PREVIEW"])
    for width in (390, 760, 1360):
        pg.set_viewport_size({"width": width, "height": 870})
        assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    print("PASS local assets and phone, tablet and desktop widths")
    pg.click("#save")
    assert "Complete all four" in pg.inner_text("#state")
    with pg.expect_popup() as event:
        pg.click("#run11")
    popup = event.value
    popup.wait_for_selector("#rank button")
    popup.close()
    pg.click("#run11")
    assert int(pg.input_value("#time11")) > 0
    print("PASS incomplete session guard, task timer and fresh dashboard launch")
    for i in [1, 2, 3]:
        pg.click("#tab" + str(i))
        pg.select_option("#role" + str(i), index=i)
        pg.fill("#obs" + str(i), "SOFTWARE FIXTURE ONLY. No human data. " + ("a " * 24))
        for j in [1, 2, 3, 4]:
            key = str(i) + str(j)
            pg.fill("#time" + key, "70" if j == 1 else "31")
            pg.select_option("#out" + key, "A" if j == 2 else "P")
    assert "6/12 unassisted passes, 3 assisted, 3 failed or late." in pg.inner_text(
        "#total"
    )
    for f in ["finding", "change", "retest"]:
        pg.fill("#" + f, "SOFTWARE FIXTURE ONLY. No human data.")
    pg.click("#save")
    assert "Confirm" in pg.inner_text("#state")
    print("PASS unassisted score, over-time classification and confirmation guard")
    # Exercise the serialization code with temporary test fixtures only. No consent
    # declaration is made and no user record is saved to project files.
    import base64

    outputs = []
    for i, source in enumerate(paths):
        output = pg.evaluate(
            """async ([text,n])=>{
      let bytes=Uint8Array.from(atob(text),c=>c.charCodeAt(0));
      const result=await fill(bytes,collect().data,n);
      let s='';for(let j=0;j<result.length;j+=8192)s+=String.fromCharCode(...result.slice(j,j+8192));return btoa(s);
    }""",
            [base64.b64encode(original[i]).decode(), [15, 2][i]],
        )
        dest = Path(folder) / source.name
        dest.write_bytes(base64.b64decode(output))
        report = PdfReader(dest)
        assert len(report.pages) == [15, 2][i]
        fields = report.get_form_text_fields()
        assert all("SOFTWARE FIXTURE ONLY" in value for value in fields.values())
        outputs.append(fields)
    assert outputs[0] == outputs[1]
    assert not errors, errors
    assert not any(r.startswith("http") for r in requests)
    assert [q.read_bytes() for q in paths] == original
    print(
        "PASS field values match across both temporary PDFs. Original reports unchanged. No external requests."
    )
    b.close()
