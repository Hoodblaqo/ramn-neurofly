# RAMN NEUROFLY

A mobile-first AI video-learning studio with a controllable project workspace.

## Current MVP
- Responsive Neurofly control room UI
- Workspace file create/read/update/delete API
- Restricted terminal commands (`pwd`, `ls`, `cat`, `mkdir`, `touch`, `echo`, `python --version`)
- Video upload inbox and metadata-based learning notes
- Local browser memory for saved style observations

## Run locally

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`.

## Deploy
Use Render as a Python web service with build command `pip install -r requirements.txt` and start command `uvicorn app:app --host 0.0.0.0 --port $PORT`. The free service filesystem is ephemeral; use a persistent disk or external storage before relying on long-term server-side files. This MVP does not pretend to retrain a foundation model: it stores reusable observations. Video URL ingestion depends on each platform's access rules; direct uploads are the reliable path.

## Safety
The terminal is intentionally restricted to a small command allowlist and runs inside a per-session workspace. Do not expose this service publicly with sensitive data until proper authentication, per-user isolation, quotas, and stronger sandboxing are added.