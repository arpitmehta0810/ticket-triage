import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .triage import triage_ticket

DATA = Path(__file__).resolve().parent.parent / "data"


def run_eval():
    labeled = json.loads((DATA / "labeled_tickets.json").read_text())
    with ThreadPoolExecutor(max_workers=4) as ex:
        preds = list(ex.map(lambda t: triage_ticket(t["text"]), labeled))
    n = len(labeled)
    cat_ok = sum(p["category"] == t["category"] for p, t in zip(preds, labeled))
    pri_ok = sum(p["priority"] == t["priority"] for p, t in zip(preds, labeled))
    near = sum(abs(int(p["priority"][1]) - int(t["priority"][1])) <= 1 for p, t in zip(preds, labeled))
    both = sum(p["category"] == t["category"] and p["priority"] == t["priority"] for p, t in zip(preds, labeled))
    by_cat = {}
    for p, t in zip(preds, labeled):
        d = by_cat.setdefault(t["category"], {"n": 0, "correct": 0})
        d["n"] += 1
        d["correct"] += p["category"] == t["category"]
    mistakes = [
        {"id": t["id"], "text": t["text"][:90], "expected": f'{t["category"]}/{t["priority"]}',
         "got": f'{p["category"]}/{p["priority"]}'}
        for p, t in zip(preds, labeled) if p["category"] != t["category"] or p["priority"] != t["priority"]
    ]
    out = {
        "n": n, "category_accuracy": round(100 * cat_ok / n, 1), "priority_accuracy": round(100 * pri_ok / n, 1),
        "priority_within_one": round(100 * near / n, 1), "both_correct": round(100 * both / n, 1),
        "fallback_used": sum(p["source"] == "fallback" for p in preds), "by_category": by_cat, "mistakes": mistakes,
    }
    (DATA / "eval_results.json").write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    r = run_eval()
    print(json.dumps({k: v for k, v in r.items() if k != "mistakes"}, indent=2))
    print("Mistakes:")
    for m in r["mistakes"]:
        print(" ", m)
