![AI BA Copilot icon](icon.png)

# AI Business Analyst Copilot

**Stakeholder notes in. BA artefacts out.**

A Business Analyst / Data Analyst portfolio project by **Yashasvi Sharma** (Perth, WA) that turns raw stakeholder meeting notes into structured delivery artefacts:

- Requirements with priorities (MoSCoW-style)
- User stories and acceptance criteria (Given/When/Then)
- Requirements Traceability Matrix (RTM) with linked UAT test cases
- Risk flags (privacy, access control, migration, finance, reporting definitions)
- Gap analysis — the questions a senior BA would ask next

## Why I built this
In my BA work across disability services, mining and education, the slowest part is rarely the analysis — it is turning messy stakeholder conversations into traceable requirements, acceptance criteria and test evidence. This copilot drafts that first version in minutes, with a human BA reviewing every output. AI speeds up drafting; judgement, stakeholder trust and traceability stay human.

## Tech stack (100% free tools)
- Python + Streamlit (app)
- Groq free-tier LLM (`llama-3.3-70b-versatile`) when `GROQ_API_KEY` is set
- Built-in offline rule-based engine as fallback — runs with no API key and no cost
- pandas for the RTM view; pytest for tests

## Run it
```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
# optional AI mode:
export GROQ_API_KEY=your_free_key
```
CLI demo: `python3 app/copilot.py examples/sample_notes.txt`

## Roadmap
- [ ] RAG over past project documents (requirements reuse)
- [ ] Jira export (CSV/API) for stories and test cases
- [ ] Process-map generation from requirements
- [ ] Accuracy evaluation against human-written requirements
- [ ] Supabase storage for projects and version history

## Skills demonstrated
Business analysis · requirements elicitation · user stories · acceptance criteria · RTM · UAT · gap/risk analysis · Python · LLM integration · prompt engineering · Streamlit deployment

## v2 differentiators
Unlike generic AI chat, AI BA Copilot adds BA-specific quality checks:
- **Readiness score** — is this ready for estimation, or high rework risk?
- **Gap Radar** — privacy, access, migration, reporting, training, accessibility, audit, integration
- **Ambiguity scan** — flags vague words like "fast", "easy", "soon" and turns them into stakeholder questions
- **Conflict scan** — detects opposite requirements (e.g. online only vs phone booking)
- **Local RAG evidence** — retrieves relevant past project decisions with source, offline and free
- **Jira CSV export** — import-ready stories with acceptance criteria

## Day 4
- **Meaning-based RAG** — past-document search now matches meaning, not just exact words ("booking" finds "appointment", "client" finds "customer"), still offline and free
- **Word + PDF export** — download the full BA artefacts report (requirements, RTM, Gap Radar, scans, evidence) as .docx or .pdf, alongside the Jira CSV
