import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db
from .evaluate import DATA, run_eval
from .triage import triage_ticket

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"
MAX_BATCH = 100
MAX_CSV_BYTES = 1_000_000

db.init()
app = FastAPI(title="Ticket Triage Assistant")
if STATIC.exists():
    app.mount("/static", StaticFiles(directory=STATIC), name="static")


class TicketIn(BaseModel):
    text: str


def run_batch(rows):
    """rows = [(ref, text)]. Triage 4 at a time, then save in the main thread."""
    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(lambda r: triage_ticket(r[1]), rows))
    for (ref, _), res in zip(rows, results):
        res["ref"] = ref
        res["id"] = db.save(res, ref)
    return results


def parse_csv(content):
    reader = csv.DictReader(io.StringIO(content))
    cols = {(c or "").strip().lower(): c for c in (reader.fieldnames or [])}
    if "body" not in cols and "text" not in cols:
        raise HTTPException(400, "CSV needs a 'body' (or 'text') column. Optional columns: id, subject.")
    body_col = cols.get("body") or cols["text"]
    rows, seen, empty, dupes, over = [], set(), 0, 0, 0
    for i, row in enumerate(reader, start=1):
        subject = (row.get(cols["subject"]) or "") if "subject" in cols else ""
        body = row.get(body_col) or ""
        text = f"{str(subject).strip()}\n{str(body).strip()}".strip()
        if not text:
            empty += 1
            continue
        key = " ".join(text.lower().split())
        if key in seen:
            dupes += 1
            continue
        seen.add(key)
        if len(rows) >= MAX_BATCH:
            over += 1
            continue
        ref = (str(row.get(cols["id"]) or "").strip() if "id" in cols else "") or str(i)
        rows.append((ref, text))
    if not rows:
        raise HTTPException(400, "No usable tickets found in the CSV.")
    return rows, {"skipped_empty": empty, "skipped_duplicates": dupes, "skipped_over_limit": over}


@app.get("/")
def home():
    index = STATIC / "index.html"
    return FileResponse(index) if index.exists() else {"status": "API running, frontend not added yet"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/triage")
def triage_one(body: TicketIn):
    if not body.text.strip():
        raise HTTPException(400, "Ticket text is empty.")
    res = triage_ticket(body.text)
    res["id"] = db.save(res)
    return res


@app.post("/api/triage/csv")
async def triage_csv(file: UploadFile = File(...)):
    raw = await file.read()
    if len(raw) > MAX_CSV_BYTES:
        raise HTTPException(413, "CSV is too large (max 1 MB).")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(400, "CSV must be UTF-8 text.")
    rows, info = parse_csv(content)
    return {"processed": len(rows), **info, "results": run_batch(rows)}


@app.post("/api/samples")
def load_samples():
    path = DATA / "sample_tickets.csv"
    if not path.exists():
        raise HTTPException(404, "data/sample_tickets.csv not found. Run scripts/generate_samples.py")
    rows, info = parse_csv(path.read_text(encoding="utf-8-sig"))
    return {"processed": len(rows), **info, "results": run_batch(rows)}


@app.get("/api/tickets")
def tickets(category: str = None, priority: str = None, team: str = None):
    return db.list_tickets(category, priority, team)


@app.get("/api/stats")
def stats():
    return db.stats()


@app.post("/api/reset")
def reset():
    db.clear()
    return {"status": "cleared"}


def _safe(v):
    """Stop spreadsheet formula injection when the CSV is opened in Excel."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s


@app.get("/api/export")
def export():
    cols = ["id", "ref", "category", "priority", "sentiment", "team", "confidence", "needs_review", "due_at", "text", "reply"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for r in db.list_tickets(limit=100000):
        w.writerow([_safe(r[c]) for c in cols])
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=triaged_tickets.csv"})


@app.post("/api/eval")
def eval_run():
    return run_eval()


@app.get("/api/eval")
def eval_last():
    path = DATA / "eval_results.json"
    return json.loads(path.read_text()) if path.exists() else {}
