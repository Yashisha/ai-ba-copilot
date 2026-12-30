"""Word and PDF report exports for AI BA Copilot (Day 4).

Free tools only: python-docx (already a dependency) for Word, and a small
built-in PDF writer so no extra package or paid service is needed.
"""
import io, textwrap


def report_lines(result):
    lines = ["AI Business Analyst Copilot — BA Artefacts Report", ""]
    readiness = result.get("readiness") or {}
    if readiness:
        lines += [f"Requirements readiness: {readiness.get('score')}/100 — {readiness.get('verdict')}", ""]
    lines.append(f"Requirements ({len(result.get('requirements', []))})")
    for r in result.get("requirements", []):
        lines += ["", f"{r['id']} · {r['title']} · {r['priority']}",
                  f"User story: {r['user_story']}", "Acceptance criteria:"]
        lines += [f"  - {ac}" for ac in r.get("acceptance_criteria", [])]
        if r.get("risks"):
            lines.append("Risks: " + "; ".join(r["risks"]))
        if r.get("source_quote"):
            lines.append(f"Source: {r['source_quote']}")
    lines += ["", "Requirements Traceability Matrix (RTM)"]
    for row in result.get("rtm", []):
        lines.append(f"{row['requirement_id']} · {row['title']} · {row['priority']} · {row['test_case']} · {row['status']}")
    if result.get("gap_radar"):
        lines += ["", "Gap Radar"]
        lines += [f"{area}: {status}" for area, status in result["gap_radar"].items()]
    if result.get("gaps_and_questions"):
        lines += ["", "Gaps and stakeholder questions"]
        lines += [f"- {g}" for g in result["gaps_and_questions"]]
    if result.get("ambiguity_scan"):
        lines += ["", "Ambiguity scan"]
        lines += [f"- '{a['term']}': {a['question']}" for a in result["ambiguity_scan"]]
    if result.get("conflict_scan"):
        lines += ["", "Conflict scan"]
        lines += [f"- {c['conflict']}: {c['question']}" for c in result["conflict_scan"]]
    if result.get("rag_evidence"):
        lines += ["", "Evidence from past project documents"]
        lines += [f"- [{e['source']}] {e['evidence']}" for e in result["rag_evidence"]]
    return lines


def word_report_bytes(result):
    from docx import Document
    doc = Document()
    lines = report_lines(result)
    doc.add_heading(lines[0], level=0)
    for line in lines[1:]:
        if line and not line.startswith((" ", "-")) and line in (
                "Requirements Traceability Matrix (RTM)", "Gap Radar",
                "Gaps and stakeholder questions", "Ambiguity scan",
                "Conflict scan", "Evidence from past project documents") or line.startswith("Requirements ("):
            doc.add_heading(line, level=1)
        elif " · " in line and line.startswith("REQ-"):
            doc.add_heading(line, level=2)
        else:
            doc.add_paragraph(line)
    buf = io.BytesIO(); doc.save(buf)
    return buf.getvalue()


def _pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pdf_report_bytes(result):
    """Minimal valid multi-page PDF (Helvetica), no extra dependency."""
    wrapped = []
    for line in report_lines(result):
        wrapped += textwrap.wrap(line, width=95) or [""]
    pages = [wrapped[i:i + 46] for i in range(0, len(wrapped), 46)] or [[""]]
    objects = []
    def add(body): objects.append(body); return len(objects)
    font_id = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_ids = []
    content_ids = []
    for page in pages:
        stream = ["BT /F1 10 Tf 48 792 Td 14 TL"]
        for line in page:
            safe = _pdf_escape(line.encode("latin-1", "replace").decode("latin-1"))
            stream.append(f"({safe}) Tj T*")
        stream.append("ET")
        data = "\n".join(stream).encode("latin-1")
        content_ids.append(add(f"<< /Length {len(data)} >>\nstream\n".encode() + data + b"\nendstream"))
    pages_id_placeholder = len(objects) + len(pages) + 1
    for cid in content_ids:
        page_ids.append(add(f"<< /Type /Page /Parent {pages_id_placeholder} 0 R /MediaBox [0 0 595 842] "
                            f"/Contents {cid} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>"))
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    pages_id = add(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>")
    assert pages_id == pages_id_placeholder
    catalog_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    out = bytearray(b"%PDF-1.4\n"); offsets = []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode()
        out += body if isinstance(body, bytes) else body.encode("latin-1")
        out += b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)
