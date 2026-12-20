"""Copy the six user-study fields from the saved final report to its standalone companion."""

from pathlib import Path
from pypdf import PdfReader, PdfWriter
from io import BytesIO
import sys


def sync(folder):
    target = folder / "Evaluation_and_Ethics.pdf"
    source = PdfReader(BytesIO((folder / "Final_Project_Report.pdf").read_bytes()))
    companion = PdfReader(BytesIO(target.read_bytes()))
    original = companion.get_form_text_fields() or {}
    fields = source.get_form_text_fields() or {}
    keys = [
        "participant_1",
        "participant_2",
        "participant_3",
        "findings",
        "change",
        "retest",
    ]
    if not all(k in original and fields.get(k, "").strip() for k in keys):
        raise SystemExit(
            "Complete and save the six fields on page 14 first. Keep the PDF editable."
        )
    if any(original[k] and original[k] != fields[k] for k in keys):
        raise SystemExit(
            "The standalone evaluation contains different responses. Compare the PDFs before replacing anything."
        )
    out = PdfWriter(clone_from=companion)
    out.update_page_form_field_values(
        out.pages[1], {k: fields[k] for k in keys}, auto_regenerate=False
    )
    stream = BytesIO()
    out.write(stream)
    check = PdfReader(BytesIO(stream.getvalue())).get_form_text_fields()
    assert all(check[k] == fields[k] for k in keys)
    target.write_bytes(stream.getvalue())
    print("Copied and verified all six evaluation entries.")


if __name__ == "__main__":
    sync(Path(__file__).resolve().parents[1] / "reports")
