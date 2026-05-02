import os
import json
import google.generativeai as genai
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash')

def extract_standup(text, person_name):
    content = text[:1000]
    prompt = f"""
    Extract standup data for {person_name} from this text: "{content}"
    Return ONLY valid JSON with this structure:
    {{
      "person": "{person_name}",
      "done": ["list of completed items"],
      "doing": ["current tasks"],
      "blockers": ["blocker descriptions"],
      "tasks": [{{ "title": "str", "description": "one sentence detail of what was done or needed", "status": "todo|in-progress|blocked", "priority": "high|medium|low", "owner": "{person_name}" }}],
      "blocker_suggestions": [{{ "blocker": "str", "suggestion": "str" }}],
      "health_score": 1-10
    }}
    Return ONLY valid JSON, no markdown.
    """
    logger.info(f"Calling Gemini API to extract standup for {person_name}")
    response = model.generate_content(prompt)
    logger.info("Received response from Gemini API")
    clean_json = response.text.replace("```json", "").replace("```", "").strip()
    return json.loads(clean_json)

def generate_digest(standups_list):
    prompt = f"Summarize these team standups into a digest: {json.dumps(standups_list)}. Return JSON: {{'wins': 'str', 'risks': 'str', 'priorities': 'str', 'generated_at': 'ISO timestamp'}}"
    logger.info("Calling Gemini API to generate team digest")
    response = model.generate_content(prompt)
    logger.info("Received response from Gemini API")
    clean_json = response.text.replace("```json", "").replace("```", "").strip()
    return json.loads(clean_json)

def check_workload(tasks_by_person):
    alerts = []
    for person, count in tasks_by_person.items():
        if count >= 5:
            alerts.append({
                "person": person,
                "task_count": count,
                "alert": f"Redistribute tasks from {person}; currently handling {count} items."
            })
    return alerts