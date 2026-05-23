# EngageIQ Decision Hub

Standalone prototype for an enterprise AI-driven client engagement and decision intelligence platform.

## What is included

- Customer analytics signal map
- Predictive-model KPI layer
- Next best action recommendation queue
- Banker conversation workspace
- Experimentation framework
- Responsible AI governance controls

## Run

Install the backend requirements once:

`python -m pip install -r requirements.txt`

From this folder, run:

`py app.py`

If your Windows Python launcher is unavailable, run:

`python app.py`

Then open:

`http://localhost:8000`

The FastAPI backend serves the frontend and exposes the project data through API endpoints.

Useful endpoints:

- `http://localhost:8000/api/health`
- `http://localhost:8000/api/customers`
- `http://localhost:8000/api/recommendations`
- `http://localhost:8000/api/experiments`
- `http://localhost:8000/api/governance-checks`
- `http://localhost:8000/api/scoring/model-scores`
- `http://localhost:8000/api/scoring/recommendations`
- `http://localhost:8000/api/scoring/portfolio`
- `http://localhost:8000/api/validation/report`
- `http://localhost:8000/docs`

The backend currently reads its customers, bankers, models, recommendations, experiments, interactions, governance checks, and audit events from the JSON files in `data/`.

It also calculates rule-based scores for churn, propensity, financial health, suitability, and recommendation confidence.

It also validates the data model through `/api/validation/report`.

Opening `index.html` directly will not load API data because the frontend now expects the FastAPI backend to be running.

You can also run `start_app.bat` if you prefer double-clicking a launcher.
