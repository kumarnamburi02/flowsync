# FlowSync ⚡
**AI Team Command Center**

Kill meeting overload. FlowSync uses Gemini 1.5 Flash to parse natural language standups into structured Kanban tasks and health metrics.

### Google Stack
- **Gemini**: Extraction & Digest generation.
- **Firestore**: Real-time state management.
- **Cloud Run**: Backend hosting.
- **Firebase Hosting**: Frontend delivery.

### Setup
1. `cd backend`
2. `pip install -r requirements.txt`
3. Create `.env` with `GEMINI_API_KEY`
4. `uvicorn main:app --port 8080`

### Deploy
```bash
gcloud run deploy flowsync-api --source . --env-vars-file .env