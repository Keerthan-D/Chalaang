# Evidence-on-Demand Bot (Full Python Prototype)

## What this is
A working prototype (backend + frontend) for the "AI-Powered Evidence-on-Demand Bot" hackathon prompt.
- Backend: FastAPI (Python)
- Frontend: Streamlit (Python)
- Document parsing: pandas, pdfplumber
- GitHub integration: requests-based helper (supports sample seed data)

## Features included
- Single PR evidence retrieval (PR #...)
- Reports: PRs merged without approval, PRs reviewed by a user, PRs waiting > X hours, PRs merged in last N days
- Non-API data parsing: Asset register from CSV/XLSX/PDF
- Streamlit UI to run queries and download results as CSV/XLSX

## Run locally

1. Create a Python venv and install dependencies:
```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. (Optional) Configure environment variables (for real GitHub queries):
```bash
export GITHUB_OWNER=your-org-or-user
export GITHUB_REPO=your-repo
export GITHUB_TOKEN=ghp_...   # optional but recommended
```

3. Start backend (from repo root):
```bash
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

4. Start frontend:
```bash
streamlit run frontend/streamlit_app.py
```

## Sample data
- `data/sample_prs.json` contains seeded PR objects to test the GitHub usecases without real GitHub access.
- `data/assets.csv` and `data/assets.xlsx` contain sample asset register rows.

## Notes & Next steps
- Replace lightweight NLP with OpenAI/Hugging Face for better query understanding.
- Add Jira integration, Slack commands, authentication, logging, and security for production.
