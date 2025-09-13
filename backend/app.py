from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta

from .github_api import (
    get_pr_evidence,
    list_prs,
    prs_merged_without_approval,
    prs_reviewed_by_user,
    prs_waiting_for_review,
    prs_merged_in_last_days,
)
from .doc_parser import query_assets
from .nlp import parse_query

app = FastAPI(title="Evidence-on-Demand Bot - Backend (Full)")

class QueryRequest(BaseModel):
    query: str
    source: Optional[str] = None  

@app.post("/api/query")
async def handle_query(req: QueryRequest):
    parsed = parse_query(req.query)
    source_hint = (req.source or parsed.get("source"))
    # GitHub PR-specific
    if source_hint == "github" or parsed.get("type") == "pr":
        # handle single PR
        pr_number = parsed.get("pr_number")
        if pr_number:
            result = get_pr_evidence(pr_number)
            return {"source":"github", "result": result}
    
        # handle list queries via keywords
        if parsed.get("intent") == "merged_without_approval":
            return {"source":"github", "result": prs_merged_without_approval()}
        if parsed.get("intent") == "reviewed_by_user":
            user = parsed.get("reviewer") or parsed.get("user")
            if not user:
                raise HTTPException(status_code=400, detail="Reviewer not found in query.")
            return {"source":"github", "result": prs_reviewed_by_user(user)}
        if parsed.get("intent") == "waiting_for_review":
            hours = parsed.get("hours") or 24
            return {"source":"github", "result": prs_waiting_for_review(hours)}
        if parsed.get("intent") == "merged_in_last_days":
            days = parsed.get("days") or 7
            return {"source":"github", "result": prs_merged_in_last_days(days)}
    # assets
    if source_hint == "assets" or parsed.get("type") == "assets":
        item = parsed.get("item") or "laptop"
        df = query_assets(item)
        return {"source":"assets", "result": df.to_dict(orient="records"), "count": len(df)}
        
    # fallback: try assets
    item = parsed.get("item") or "laptop"
    df = query_assets(item)
    return {"source":"assets", "result": df.to_dict(orient="records"), "count": len(df)}

@app.get("/api/health")
async def health():
    return {"status":"ok", "time": datetime.utcnow().isoformat()}
