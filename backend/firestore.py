from google.cloud import firestore
from datetime import datetime, timedelta

db = firestore.Client(project="standupai-b5324")


# -------------------------
# Helpers (IMPORTANT)
# -------------------------

def serialize_doc(doc):
    """
    Converts Firestore document into JSON-safe dict.
    Fixes Sentinel / SERVER_TIMESTAMP / non-serializable values.
    """
    data = doc.to_dict()
    data["id"] = doc.id

    # Convert Firestore special values safely
    for key, value in list(data.items()):
        # Firestore SERVER_TIMESTAMP becomes actual datetime AFTER write,
        # but sometimes intermediate reads may contain sentinel-like values
        if value is None:
            continue

        # Convert datetime to ISO string for JSON safety
        if isinstance(value, datetime):
            data[key] = value.isoformat()

        # Safety fallback (rare but prevents crashes)
        if str(value) == "SERVER_TIMESTAMP":
            data[key] = None

    return data


# -------------------------
# STANDUPS
# -------------------------

def save_standup(data):
    data = dict(data)  # avoid mutating caller input

    data["timestamp"] = firestore.SERVER_TIMESTAMP

    _, doc_ref = db.collection("standups").add(data)
    return doc_ref.id


def get_todays_standups():
    yesterday = datetime.now() - timedelta(hours=24)

    docs = (
        db.collection("standups")
        .where("timestamp", ">=", yesterday)
        .stream()
    )

    return [serialize_doc(d) for d in docs]


# -------------------------
# TASKS
# -------------------------

def save_tasks(tasks, blocker_suggestions=None):
    doc_ids = []

    for task in tasks:
        task = dict(task)

        task["createdAt"] = firestore.SERVER_TIMESTAMP
        task["resolved"] = False
        # The 'description' from Gemini will be included here automatically
        _, doc_ref = db.collection("tasks").add(task)

        if task.get("status") == "blocked":
            task["blockedAt"] = firestore.SERVER_TIMESTAMP
        else:
            task.pop("blockedAt", None)

        _, doc_ref = db.collection("tasks").add(task)
        doc_ids.append(doc_ref.id)

    return doc_ids


def get_all_tasks():
    docs = db.collection("tasks").stream()
    return [serialize_doc(d) for d in docs]


def update_task_status(task_id, new_status):
    ref = db.collection("tasks").document(task_id)
    old_task = ref.get().to_dict() or {}

    updates = {"status": new_status}

    if new_status == "blocked":
        updates["blockedAt"] = firestore.SERVER_TIMESTAMP

    if old_task.get("status") == "blocked" and new_status != "blocked":
        updates["resolved"] = True

    ref.update(updates)


# -------------------------
# MOODS
# -------------------------

def save_mood(person, emoji, note=""):
    _, doc_ref = db.collection("moods").add({
        "person": person,
        "emoji": emoji,
        "note": note,
        "timestamp": firestore.SERVER_TIMESTAMP
    })
    return doc_ref.id


def get_mood_trend():
    docs = (
        db.collection("moods")
        .order_by("timestamp", direction=firestore.Query.DESCENDING)
        .limit(20)
        .stream()
    )

    return [serialize_doc(d) for d in docs]