import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from copilot import analyse_offline
def test_extracts_requirements_and_rtm():
    r = analyse_offline(open(os.path.join(os.path.dirname(__file__), "..", "examples", "sample_notes.txt")).read())
    assert len(r["requirements"]) >= 4
    assert len(r["rtm"]) == len(r["requirements"])
    assert any(req["priority"] == "Must have" for req in r["requirements"])
