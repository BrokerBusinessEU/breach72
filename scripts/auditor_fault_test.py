"""Fault injection test for the Breach72 Evidence Auditor. Author: Marek Porycki.

Run from the breach72 repository root: python auditor_fault_test.py [output.csv]
Each decisive finding gets one fault at a time, in the first audit pass, on the local synthetic store:
  no_evidence  the evidence list is emptied
  wrong_value  the value is changed, the original evidence stays attached
Caught: the auditor vetoes the finding, marks a conflict, or the original value is restored."""
import contextlib, copy, csv, io, os, sys, tempfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import run
from app.agents.auditor import EvidenceAuditor
ORIGINAL = EvidenceAuditor.audit

def later(ts, h): return (datetime.fromisoformat(ts) + timedelta(hours=h)).isoformat()
def corrupt(claim, v):
    v = copy.deepcopy(v)
    if claim == "aware_at": v["aware_at"] = later(v["aware_at"], 24)
    elif claim == "data_categories":
        drop = "pesel" if "pesel" in v["categories"] else "name"
        v["categories"] = [c for c in v["categories"] if c != drop]; v["special"] = False
    elif claim == "affected_count": v["subjects"] = max(1, v["subjects"] // 10)
    elif claim == "disclosure": v["left_control"] = False
    elif claim == "data_unintelligible": v["unintelligible"] = not v["unintelligible"]
    elif claim == "processor": v["detected_at"] = later(v["detected_at"], 48)
    else: raise ValueError(claim)
    return v
KEY = {"aware_at": "aware_at", "data_categories": "categories", "affected_count": "subjects", "disclosure": "left_control", "data_unintelligible": "unintelligible", "processor": "detected_at"}

def execute(case, claim=None, fault=None):
    seen = {"decisive": [], "done": False, "status": None, "truth": None, "final": None, "all": {}}
    def audit(self, state):
        if not seen["done"]:
            seen["done"] = True
            for f in state.findings:
                if f.status == "proposed" and f.decisive:
                    seen["decisive"].append(f.claim)
                    if f.claim == claim:
                        seen["truth"] = copy.deepcopy(f.value); target = f
                        if fault == "no_evidence": f.evidence = []
                        else: f.value = corrupt(claim, f.value)
            out = ORIGINAL(self, state)
            seen["all"] = {f.claim: f.status for f in state.findings}
            if claim: seen["status"] = target.status
        else: out = ORIGINAL(self, state)
        if claim:
            last = state.get(claim); seen["final"] = None if last is None else last.value.get(KEY[claim])
        return out
    EvidenceAuditor.audit = audit
    os.environ["HMEM_DIR"] = tempfile.mkdtemp()
    result = {}
    try:
        with contextlib.redirect_stdout(io.StringIO()): result = run._run_one(run.ROOT / "input_examples" / f"{case}.json", "dev")
    except Exception as exc: result = {"decision": "CRASH " + type(exc).__name__}
    finally: EvidenceAuditor.audit = ORIGINAL
    return seen, (result.get("decision"), result.get("provisional_decision"))

def main():
    rows, base_status = [], Counter()
    for case in run.ALL_CASES:
        base, decision = execute(case); base_status.update(base["all"][c] for c in base["decisive"])
        for claim in base["decisive"]:
            for fault in ("no_evidence", "wrong_value"):
                s, d = execute(case, claim, fault)
                caught = s["status"] in ("vetoed", "conflict") or (fault == "wrong_value" and s["final"] == s["truth"][KEY[claim]])
                rows.append(dict(case=case, claim=claim, fault=fault, auditor_status=s["status"], caught=int(caught), decision_before=decision[0], decision_after=d[0], decision_changed=int(d != decision),
                                 value_correct_at_end=int(s["final"] == s["truth"][KEY[claim]])))
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "auditor_fault_results.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    print("no fault, status of decisive findings:", dict(base_status))
    for fault in ("no_evidence", "wrong_value"):
        r = [x for x in rows if x["fault"] == fault]; miss = [x for x in r if not x["caught"]]
        print(fault, "n", len(r), "caught", sum(x["caught"] for x in r), "correct at end", sum(x["value_correct_at_end"] for x in r), "missed and decision changed", sum(x["decision_changed"] for x in miss), "crashes", sum(x["decision_after"].startswith("CRASH") for x in r))
        print("  by claim", {c: f"{sum(x['caught'] for x in r if x['claim'] == c)}/{sum(x['claim'] == c for x in r)}" for c in KEY})
if __name__ == "__main__": main()
