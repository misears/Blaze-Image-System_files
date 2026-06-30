import json
import os
from datetime import datetime
from pathlib import Path

BLAZE_ROOT = Path(os.environ["APPDATA"]) / "BlazeImageSystem"
JOBS_DIR = BLAZE_ROOT / "jobs"
LOGS_DIR = BLAZE_ROOT / "logs"


def create_job(prompt: str, negative: str):
    job_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    job_file = JOBS_DIR / f"job_{job_id}.json"
    data = {
        "id": job_id,
        "prompt": prompt,
        "negative": negative,
        "status": "queued",
        "created_at": datetime.now().isoformat(),
    }
    job_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def load_jobs():
    jobs = []
    for f in sorted(JOBS_DIR.glob("job_*.json")):
        try:
            jobs.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception:
            continue
    return jobs


def update_job_status(job_id: str, status: str):
    job_file = JOBS_DIR / f"job_{job_id}.json"
    if not job_file.exists():
        return
    data = json.loads(job_file.read_text(encoding="utf-8"))
    data["status"] = status
    job_file.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_job(job_id: str):
    job_file = JOBS_DIR / f"job_{job_id}.json"
    if not job_file.exists():
        return None
    return json.loads(job_file.read_text(encoding="utf-8"))


def update_job_fields(job_id: str, updates: dict):
    job_file = JOBS_DIR / f"job_{job_id}.json"
    if not job_file.exists():
        return
    data = json.loads(job_file.read_text(encoding="utf-8"))
    data.update(updates)
    job_file.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_submitted_jobs():
    jobs = load_jobs()
    return [j for j in jobs if j.get("status") == "submitted" and j.get("comfy_prompt_id")]
