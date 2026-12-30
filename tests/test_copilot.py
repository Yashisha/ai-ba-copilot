import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from copilot import analyse_offline
def test_extracts_requirements_and_rtm():
    r = analyse_offline(open(os.path.join(os.path.dirname(__file__), "..", "examples", "sample_notes.txt")).read())
    assert len(r["requirements"]) >= 4
    assert len(r["rtm"]) == len(r["requirements"])
    assert any(req["priority"] == "Must have" for req in r["requirements"])
from copilot import analyse_v2, local_rag_search
def test_v2_unique_features():
    r=analyse_v2("Users need a fast and easy portal soon. It must be online only but staff want phone booking. Admin access and privacy consent are critical.")
    assert r["ambiguity_scan"] and r["conflict_scan"]
    assert "Accessibility" in r["gap_radar"] and 0 <= r["readiness"]["score"] <= 100
    assert "Summary,Issue Type" in r["jira_csv"]
    assert local_rag_search("user access decision", {"past.txt":"The team decided user access requires admin approval for all staff accounts."})

def test_extracts_word_and_text_documents():
    import io
    from docx import Document
    from documents import extract_text
    buf = io.BytesIO(); doc = Document()
    doc.add_paragraph("Users must be able to book a service online.")
    doc.save(buf)
    assert "book a service" in extract_text("notes.docx", buf.getvalue())
    assert extract_text("notes.txt", b"Staff need a dashboard.") == "Staff need a dashboard."

def test_day4_meaning_rag_and_exports():
    # "booking" should find "appointment" even with no shared keyword
    hits = local_rag_search("clients need online booking with a reminder",
        {"past.txt": "Customers receive an SMS alert before every appointment at the clinic. "
                     "The finance team reconciles invoices at month end for billing."})
    assert hits and "appointment" in hits[0]["evidence"]
    from exports import word_report_bytes, pdf_report_bytes
    r = analyse_v2("Admin must approve client access and privacy consent before migration.")
    assert word_report_bytes(r)[:2] == b"PK"  # .docx is a zip
    pdf = pdf_report_bytes(r)
    assert pdf.startswith(b"%PDF") and b"REQ-001" in pdf
