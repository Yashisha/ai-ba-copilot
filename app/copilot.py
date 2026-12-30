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
    s = re.sub(r"^(the system|users?|the team|we|staff|clients?|admins?|managers?|customers?|stakeholders?)\s+(needs?|wants?|must|should|require[sd]?)\s+(to\s+)?", "", s, flags=re.I)
    s = s.strip(" .")
    return (s[:70] + "…") if len(s) > 70 else s.capitalize()

def actor_of(s):
    m=re.search(r"\b(admin|manager|staff|client|customer|stakeholder|team member|user)s?\b",s,re.I)
    return m.group(1).lower() if m else "user"

def analyse_offline(notes: str):
    reqs = []; seen=set()
    sentences=[]
    for x in split_sentences(notes):
        key=re.sub(r"\W+"," ",x.lower()).strip()
        if is_requirement(x) and key not in seen:
            seen.add(key); sentences.append(x)
    for i, s in enumerate(sentences, 1):
        title = title_of(s)
        reqs.append(Requirement(
            id=f"REQ-{i:03d}", title=title,
            user_story=f"As {'an' if actor_of(s)[0] in 'aeiou' else 'a'} {actor_of(s)}, I want {title[0].lower()+title[1:]}, so that the business outcome is achieved efficiently.",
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

# --- v2 unique differentiators (not generic AI chat) ---
AMBIGUOUS = ["soon","fast","easy","user-friendly","etc","some","many","appropriate","as needed","quickly","simple","better","improve"]
CONFLICT_PAIRS = [("online only","phone"),("automatic","manual approval"),("real-time","daily batch"),("all users","admin only"),("no login","secure login")]
GAP_RADAR = {
 "Privacy & consent": r"privacy|consent|personal data",
 "Access & roles": r"access|permission|role|admin",
 "Data migration": r"migrat|legacy|existing records|historical",
 "Reporting & success measures": r"report|dashboard|kpi|success|measure",
 "Training & adoption": r"train|handover|adoption|support",
 "Accessibility": r"accessib|wcag|screen reader|disability",
 "Audit & compliance": r"audit|compliance|retention|evidence",
 "Integration": r"integrat|api|sync|import|export",
}
def ambiguity_scan(notes):
    return [{"term":w,"question":f"What does '{w}' mean measurably? Ask stakeholders to define it with a number or example."}
            for w in AMBIGUOUS if re.search(rf"\b{re.escape(w)}\b", notes, re.I)]
def conflict_scan(notes):
    low=notes.lower(); out=[]
    for a,b in CONFLICT_PAIRS:
        if a in low and b in low:
            out.append({"conflict":f"'{a}' vs '{b}'","question":"Stakeholders may be asking for opposite behaviours — confirm which rule wins and when."})
    return out
def gap_radar(notes):
    return {k: ("Covered" if re.search(p,notes,re.I) else "Missing — ask stakeholders") for k,p in GAP_RADAR.items()}
def readiness_score(notes, result):
    radar=gap_radar(notes); covered=sum(1 for v in radar.values() if v=="Covered")
    score=int(covered/len(radar)*60 + min(len(result["requirements"]),10)/10*25 + (15 if not ambiguity_scan(notes) else 5))
    return {"score":min(score,100),"verdict":"Ready for estimation" if score>=75 else "Needs stakeholder clarification" if score>=45 else "Not ready — high rework risk"}
def jira_csv(result):
    lines=["Summary,Issue Type,Priority,Description,Acceptance Criteria"]
    for r in result["requirements"]:
        desc=r["user_story"].replace('"','""'); ac=" | ".join(r["acceptance_criteria"]).replace('"','""')
        lines.append(f'"{r["id"]}: {r["title"]}","Story","{r["priority"]}","{desc}","{ac}"')
    return "\n".join(lines)
# Day 4: meaning-based local RAG. TF-IDF cosine over stemmed terms plus a
# BA synonym map, so "booking" also finds "appointment" and "client" finds
# "customer" — still offline, free and with no API key.
import math
from collections import Counter
STOPWORDS=set("the a an and or to of for in on with is are be will should must can users user system team that this from as at by it their they we our".split())
SYNONYMS=[{"booking","appointment","reservation","schedule","scheduling"},
 {"client","customer","participant","member"},
 {"staff","employee","worker","officer"},
 {"approval","approve","authorise","authorize","signoff"},
 {"privacy","consent","confidential","personal"},
 {"dashboard","report","reporting","kpi","metrics"},
 {"access","permission","login","role","authorisation"},
 {"payment","invoice","billing","fee"},
 {"training","onboarding","handover","adoption"},
 {"migration","legacy","import","transfer"},
 {"notification","alert","reminder","email","sms"},
 {"document","file","upload","attachment"}]
def _stem(w):
    for suf in ("ing","edly","edly","ed","es","s"):
        if len(w)>4 and w.endswith(suf): return w[:-len(suf)]
    return w
def _terms(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+",text.lower()) if w not in STOPWORDS and len(w)>2]
def _expand(terms):
    out=Counter(terms)
    termset=set(terms)
    for group in SYNONYMS:
        stems={_stem(g) for g in group}
        if termset & stems:
            for s in stems-termset: out[s]+=0.6
    return out
def local_rag_search(query, documents):
    """Rank past-document chunks by meaning (TF-IDF + synonyms), with source."""
    chunks=[(name,chunk) for name,text in documents.items() for chunk in split_sentences(text)]
    if not chunks: return []
    chunk_terms=[_terms(c) for _,c in chunks]
    df=Counter()
    for terms in chunk_terms: df.update(set(terms))
    n=len(chunks)
    def vector(counter):
        return {t:(1+math.log(c))*math.log(1+n/(1+df.get(t,0))) for t,c in counter.items()}
    qv=vector(_expand(_terms(query)))
    qnorm=math.sqrt(sum(v*v for v in qv.values())) or 1
    scored=[]
    for (name,chunk),terms in zip(chunks,chunk_terms):
        cv=vector(Counter(terms)); cnorm=math.sqrt(sum(v*v for v in cv.values())) or 1
        score=sum(qv[t]*cv.get(t,0) for t in qv)/(qnorm*cnorm)
        if score>0.05:
            matched=sorted(set(qv) & set(cv))
            scored.append({"source":name,"evidence":chunk,"score":round(score,3),"matched_terms":matched})
    return sorted(scored,key=lambda x:-x["score"])[:5]
def analyse_v2(notes, documents=None):
    result=analyse_offline(notes)
    result["ambiguity_scan"]=ambiguity_scan(notes)
    result["conflict_scan"]=conflict_scan(notes)
    result["gap_radar"]=gap_radar(notes)
    result["readiness"]=readiness_score(notes,result)
    result["jira_csv"]=jira_csv(result)
    if documents: result["rag_evidence"]=local_rag_search(notes,documents)
    return result
