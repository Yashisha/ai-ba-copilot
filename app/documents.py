"""Extract text from stakeholder documents using free libraries only."""
import io, re

def _clean(text):
    return re.sub(r"\n{3,}", "\n\n", text.replace("\x00", "")).strip()

def extract_text(filename, data: bytes) -> str:
    name = filename.lower()
    if name.endswith((".txt", ".md")):
        return _clean(data.decode("utf-8", errors="ignore"))
    if name.endswith(".docx"):
        from docx import Document
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells: parts.append(" | ".join(cells))
        return _clean("\n".join(parts))
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return _clean("\n".join((p.extract_text() or "") for p in reader.pages))
    raise ValueError("Please upload a PDF, Word (.docx), text or Markdown file.")
