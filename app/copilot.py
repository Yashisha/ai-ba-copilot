"""AI BA Copilot core logic.
Works offline with rule-based extraction, and upgrades to an LLM when
GROQ_API_KEY is set (free tier). No paid tools required.
"""
import os, re, json
from dataclasses import dataclass, asdict

@dataclass
class Requirement:
    id: str; title: str; user_story: str; acceptance_criteria: list
    priority: str; source_quote: str; risks: list

PRIORITY_WORDS = {"must": "Must have", "critical": "Must have", "essential": "Must have",
                  "should": "Should have", "ideally": "Could have", "nice": "Could have"}
RISK_PATTERNS = [(r"\b(privacy|personal data|consent)\b", "Privacy/consent review needed"),
                 (r"\b(payment|invoice|billing)\b", "Finance process and reconciliation impact"),
                 (r"\b(access|permission|role)\b", "Access control / permission design needed"),
                 (r"\b(migrat\w+|legacy|existing records)\b", "Data migration and validation risk"),
                 (r"\b(report|dashboard|kpi)\b", "Reporting definitions must be agreed with stakeholders")]

def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 25]

def is_requirement(s):
    return bool(re.search(r"\b(need|needs|must|should|want|require|able to|so that|users? can|system should|team needs)\b", s, re.I))

def priority_of(s):
    low = s.lower()
    for word, label in PRIORITY_WORDS.items():
        if word in low: return label
    return "Should have"

def risks_of(s):
    return [label for pat, label in RISK_PATTERNS if re.search(pat, s, re.I)]

def title_of(s):
    s = re.sub(r"^(the system|users?|the team|we|staff|clients?)\s+(needs?|wants?|must|should|require[sd]?)\s+(to\s+)?", "", s, flags=re.I)
    s = s.strip(" .")
    return (s[:70] + "…") if len(s) > 70 else s.capitalize()

def analyse_offline(notes: str):
    reqs = []
    for i, s in enumerate([x for x in split_sentences(notes) if is_requirement(x)], 1):
        title = title_of(s)
        reqs.append(Requirement(
            id=f"REQ-{i:03d}", title=title,
            user_story=f"As a user, I want {title[0].lower()+title[1:]}, so that the business outcome is achieved efficiently.",
            acceptance_criteria=[
                f"Given the feature is available, when the user completes the task, then the outcome is recorded correctly.",
                "Given invalid or incomplete information, when the user submits, then a clear validation message is shown.",
                "Given the task is completed, when stakeholders review reporting, then the record is visible and traceable."],
            priority=priority_of(s), source_quote=s, risks=risks_of(s)))
    gaps = []
    if not re.search(r"\b(report|dashboard|measure|kpi|success)\b", notes, re.I):
        gaps.append("Success measures / reporting requirements not mentioned — ask stakeholders how success will be measured.")
    if not re.search(r"\b(access|permission|role|admin)\b", notes, re.I):
        gaps.append("User roles and access permissions not defined.")
    if not re.search(r"\b(migrat|existing|legacy|historical)\b", notes, re.I):
        gaps.append("Existing data / migration needs not discussed.")
    if not re.search(r"\b(train|handover|support|adoption)\b", notes, re.I):
        gaps.append("Training, handover and adoption support not mentioned.")
    return {"requirements": [asdict(r) for r in reqs], "gaps_and_questions": gaps,
            "rtm": [{"requirement_id": r.id, "title": r.title, "priority": r.priority,
                     "test_case": f"TC-{r.id[-3:]}: Verify {r.title.lower()}",
                     "status": "Not tested"} for r in reqs]}

def analyse(notes: str):
    """Use Groq free-tier LLM if a key is available; otherwise offline engine."""
    if os.getenv("GROQ_API_KEY"):
        try:
            from groq import Groq
            client = Groq()
            prompt = ("You are a senior Business Analyst. From these stakeholder notes, return JSON only with keys "
                      "requirements (id,title,user_story,acceptance_criteria,priority,source_quote,risks), "
                      "gaps_and_questions, rtm (requirement_id,title,priority,test_case,status).\n\n" + notes)
            resp = client.chat.completions.create(model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}], temperature=0.2)
            return json.loads(resp.choices[0].message.content)
        except Exception:
            pass
    return analyse_offline(notes)

if __name__ == "__main__":
    import sys
    print(json.dumps(analyse(open(sys.argv[1]).read()), indent=2))
