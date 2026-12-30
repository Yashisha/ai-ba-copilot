import streamlit as st, pandas as pd
from copilot import analyse_v2
from documents import extract_text
from exports import word_report_bytes, pdf_report_bytes
st.set_page_config(page_title="AI BA Copilot", page_icon="💬", layout="wide")
st.title("🤖 AI Business Analyst Copilot")
st.caption("Stakeholder notes → requirements, RTM, UAT, ambiguity/conflict scan, gap radar, readiness score and Jira export.")
uploaded = st.file_uploader("Upload stakeholder notes (PDF, Word, text)", type=["pdf","docx","txt","md"])
notes = st.text_area("…or paste stakeholder meeting notes", height=220)
if uploaded:
    try:
        notes = extract_text(uploaded.name, uploaded.getvalue())
        st.success(f"Read {len(notes.split())} words from {uploaded.name}")
        with st.expander("Preview extracted text"): st.write(notes[:4000])
    except Exception as e: st.error(str(e))
past_files = st.file_uploader("Optional: past project documents for RAG evidence", type=["pdf","docx","txt","md"], accept_multiple_files=True)
past = st.text_area("Optional: paste past project document text for RAG evidence", height=120)
past_docs = {"past_project.txt": past} if past.strip() else {}
for f in past_files or []:
    try: past_docs[f.name] = extract_text(f.name, f.getvalue())
    except Exception as e: st.warning(f"{f.name}: {e}")
if st.button("Generate BA artefacts", type="primary") and notes.strip():
    result = analyse_v2(notes, past_docs or None)
    st.metric("Requirements readiness", f"{result['readiness']['score']}/100", result['readiness']['verdict'])
    st.subheader(f"Requirements ({len(result['requirements'])})")
    for r in result["requirements"]:
        with st.expander(f"{r['id']} · {r['title']} · {r['priority']}"):
            st.write("**User story:**", r["user_story"])
            for ac in r["acceptance_criteria"]: st.write("-", ac)
            if r["risks"]: st.warning("Risks: " + "; ".join(r["risks"]))
    st.subheader("Requirements Traceability Matrix"); st.dataframe(pd.DataFrame(result["rtm"]), use_container_width=True)
    st.subheader("Gap Radar"); st.dataframe(pd.DataFrame(result["gap_radar"].items(), columns=["Area","Status"]), use_container_width=True)
    st.subheader("Ambiguity & Conflict Scan")
    for a in result["ambiguity_scan"]: st.write("⚠️", a["term"], "—", a["question"])
    for c in result["conflict_scan"]: st.write("🔀", c["conflict"], "—", c["question"])
    if result.get("rag_evidence"):
        st.subheader("RAG evidence from past documents")
        for e in result["rag_evidence"]:
            st.write(f"**{e['source']}**: {e['evidence']}")
    st.subheader("Export")
    col1, col2, col3 = st.columns(3)
    col1.download_button("Download Word report", word_report_bytes(result), "ba_artefacts_report.docx",
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    col2.download_button("Download PDF report", pdf_report_bytes(result), "ba_artefacts_report.pdf", "application/pdf")
    col3.download_button("Download Jira CSV", result["jira_csv"], "jira_import.csv", "text/csv")
