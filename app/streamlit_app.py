import streamlit as st, pandas as pd
from copilot import analyse
st.set_page_config(page_title="AI BA Copilot", layout="wide")
st.title("🤖 AI Business Analyst Copilot")
st.caption("Stakeholder notes → requirements, user stories, acceptance criteria, RTM, UAT cases and gap analysis.")
notes = st.text_area("Paste stakeholder meeting notes", height=220,
    placeholder="e.g. The team needs a client portal so clients can book services online...")
if st.button("Generate BA artefacts", type="primary") and notes.strip():
    result = analyse(notes)
    st.subheader(f"Requirements ({len(result['requirements'])})")
    for r in result["requirements"]:
        with st.expander(f"{r['id']} · {r['title']} · {r['priority']}"):
            st.write("**User story:**", r["user_story"])
            st.write("**Acceptance criteria:**")
            for ac in r["acceptance_criteria"]: st.write("-", ac)
            if r["risks"]: st.warning("Risks: " + "; ".join(r["risks"]))
            st.caption("Source: " + r["source_quote"])
    st.subheader("Requirements Traceability Matrix")
    st.dataframe(pd.DataFrame(result["rtm"]), use_container_width=True)
    st.subheader("Gaps & questions for stakeholders")
    for g in result["gaps_and_questions"]: st.write("❓", g)
