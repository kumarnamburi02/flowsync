from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

import gemini
import firestore
app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class StandupIn(BaseModel):
    text: str
    person: str = "Team Member"

@app.post("/api/standup")
async def post_standup(payload: StandupIn):
    logger.info(f"Received standup from {payload.person}")
    extracted = gemini.extract_standup(payload.text, payload.person)
    logger.info("Successfully extracted standup data using Gemini")
    standup_id = firestore.save_standup(extracted)
    task_ids = firestore.save_tasks(extracted['tasks'], extracted['blocker_suggestions'])
    logger.info(f"Saved standup ID: {standup_id}, tasks: {task_ids}")
    return {**extracted, "id": standup_id, "task_ids": task_ids}

@app.get("/api/tasks")
async def get_tasks():
    tasks = firestore.get_all_tasks()
    now = datetime.now()
    for t in tasks:
        # Check if the task is blocked and has a timestamp
        if t.get("status") == "blocked" and t.get("blockedAt"):
            try:
                # 1. Convert Google Timestamp to Python datetime
                # 2. Strip timezone (replace) to make it 'naive' for subtraction
                blocked_dt = t["blockedAt"].to_datetime().replace(tzinfo=None)
                
                delta = now - blocked_dt
                t["blocked_hours"] = round(delta.total_seconds() / 3600, 1)
            except Exception:
                t["blocked_hours"] = 0
    return tasks

@app.patch("/api/tasks/{task_id}")
async def patch_task(task_id: str, payload: dict):
    firestore.update_task_status(task_id, payload["status"])
    return {"success": True}

@app.post("/api/mood")
async def post_mood(payload: dict):
    firestore.save_mood(payload["person"], payload["emoji"])
    return {"success": True}

@app.get("/api/digest")
async def get_digest():
    logger.info("Generating team digest...")
    standups = firestore.get_todays_standups()
    digest = gemini.generate_digest(standups)
    logger.info("Digest generated successfully")
    tasks = firestore.get_all_tasks()
    counts = {}
    for t in tasks:
        counts[t['owner']] = counts.get(t['owner'], 0) + 1
    alerts = gemini.check_workload(counts)
    return {"digest": digest, "workload_alerts": alerts}

@app.get("/api/health")
def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}