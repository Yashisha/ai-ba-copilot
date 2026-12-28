import streamlit as st, pandas as pd
from copilot import analyse_v2
st.set_page_config(page_title="AI BA Copilot", page_icon="💬", layout="wide")
st.title("🤖 AI Business Analyst Copilot")
st.caption("Stakeholder notes → requirements, RTM, UAT, ambiguity/conflict scan, gap radar, readiness score and Jira export.")
notes = st.text_area("Paste stakeholder meeting notes", height=220)
past = st.text_area("Optional: paste past project document text for RAG evidence", height=120)
if st.button("Generate BA artefacts", type="primary") and notes.strip():
    result = analyse_v2(notes, {"past_project.txt": past} if past.strip() else None)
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
        for e in result["rag_evidence"]: st.write(f"**{e['source']}**: {e['evidence']}")
    st.download_button("Download Jira CSV", result["jira_csv"], "jira_import.csv", "text/csv")
