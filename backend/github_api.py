"""
Enhanced GitHub helpers for common audit queries.
Set env vars: GITHUB_OWNER, GITHUB_REPO, optionally GITHUB_TOKEN
If not configured, a sample local dataset will be used (data/sample_prs.json).
"""
import os, requests, json
from pathlib import Path
from datetime import datetime, timedelta

GITHUB_API = "https://api.github.com"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", None)
DEFAULT_OWNER = os.getenv("GITHUB_OWNER", "")
DEFAULT_REPO = os.getenv("GITHUB_REPO", "")

HEADERS = {"Accept":"application/vnd.github.v3+json"}
if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"token {GITHUB_TOKEN}"

DATA_DIR = Path(__file__).resolve().parents[0].parent / "data"
SAMPLE_PRS = DATA_DIR / "sample_prs.json"

def _use_sample_data():
    return (not DEFAULT_OWNER) or (not DEFAULT_REPO)

def _load_sample_prs():
    if SAMPLE_PRS.exists():
        with open(SAMPLE_PRS, "r") as f:
            return json.load(f)
    return []

def _fetch_pr(pr_number):
    if _use_sample_data():
        for p in _load_sample_prs():
            if int(p.get("number")) == int(pr_number):
                return p
        return None
    pr_url = f"{GITHUB_API}/repos/{DEFAULT_OWNER}/{DEFAULT_REPO}/pulls/{pr_number}"
    r = requests.get(pr_url, headers=HEADERS, timeout=15)
    if r.status_code != 200:
        return None
    return r.json()

def get_pr_evidence(pr_number):
    pr = _fetch_pr(pr_number)
    if not pr:
        return {"error":"PR not found or repo not configured."}
    # fetch reviews (sample data may include 'reviews' field)
    reviews = pr.get("reviews")
    if reviews is None:
        # attempt API call when using real repo
        if not _use_sample_data():
            rev_url = f"{GITHUB_API}/repos/{DEFAULT_OWNER}/{DEFAULT_REPO}/pulls/{pr_number}/reviews"
            rr = requests.get(rev_url, headers=HEADERS, timeout=15)
            reviews = rr.json() if rr.status_code == 200 else []
        else:
            reviews = []
    approvals = [r for r in reviews if r.get("state") == "APPROVED"]
    return {
        "pr_number": pr.get("number"),
        "title": pr.get("title"),
        "author": pr.get("user",{}).get("login"),
        "merged": pr.get("merged", False),
        "merged_at": pr.get("merged_at"),
        "merged_by": pr.get("merged_by",{}).get("login") if pr.get("merged_by") else None,
        "approval_count": len(approvals),
        "approvals": [{"user":a.get("user",{}).get("login"), "state": a.get("state"), "submitted_at": a.get("submitted_at")} for a in approvals],
        "raw_pr": pr
    }

def list_prs(state="all"):
    if _use_sample_data():
        return _load_sample_prs()
    url = f"{GITHUB_API}/repos/{DEFAULT_OWNER}/{DEFAULT_REPO}/pulls?state={state}&per_page=100"
    r = requests.get(url, headers=HEADERS, timeout=15)
    if r.status_code != 200:
        return []
    return r.json()

def prs_merged_without_approval():
    prs = list_prs(state="closed")
    out = []
    for p in prs:
        pr_num = p.get("number")
        # get reviews
        reviews = p.get("reviews") or []
        # when calling real API, reviews may not be included, attempt fetch
        if not reviews and not _use_sample_data():
            rev = requests.get(f"{GITHUB_API}/repos/{DEFAULT_OWNER}/{DEFAULT_REPO}/pulls/{pr_num}/reviews", headers=HEADERS)
            reviews = rev.json() if rev.status_code==200 else []
        approvals = [r for r in reviews if r.get("state") == "APPROVED"]
        if p.get("merged") and len(approvals)==0:
            out.append({
                "pr_number": pr_num,
                "title": p.get("title"),
                "merged_at": p.get("merged_at"),
                "merged_by": p.get("merged_by",{}).get("login") if p.get("merged_by") else None,
                "approvals": approvals
            })
    return out

def prs_reviewed_by_user(user):
    prs = list_prs(state="all")
    out = []
    for p in prs:
        pr_num = p.get("number")
        reviews = p.get("reviews") or []
        if not reviews and not _use_sample_data():
            rev = requests.get(f"{GITHUB_API}/repos/{DEFAULT_OWNER}/{DEFAULT_REPO}/pulls/{pr_num}/reviews", headers=HEADERS)
            reviews = rev.json() if rev.status_code==200 else []
        for r in reviews:
            login = r.get("user",{}).get("login")
            if login and login.lower() == user.lower():
                out.append({
                    "pr_number": pr_num,
                    "title": p.get("title"),
                    "reviewer": login,
                    "decision": r.get("state"),
                    "submitted_at": r.get("submitted_at")
                })
    return out

def prs_waiting_for_review(hours=24):
    prs = list_prs(state="open")
    out = []
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    for p in prs:
        created_at = p.get("created_at")
        created = datetime.fromisoformat(created_at.replace("Z","+00:00")) if created_at else None
        reviews = p.get("reviews") or []
        if not reviews and not _use_sample_data():
            # try to fetch requested reviewers or reviews
            pass
        # no reviews and older than cutoff
        if (not reviews or len(reviews)==0) and created and created < cutoff:
            out.append({
                "pr_number": p.get("number"),
                "title": p.get("title"),
                "created_at": p.get("created_at"),
                "waiting_hours": (datetime.utcnow() - created).total_seconds()/3600.0
            })
    return out

def prs_merged_in_last_days(days=7):
    prs = list_prs(state="closed")
    out = []
    cutoff = datetime.utcnow() - timedelta(days=days)
    for p in prs:
        merged_at = p.get("merged_at")
        if not merged_at:
            continue
        merged = datetime.fromisoformat(merged_at.replace("Z","+00:00"))
        if merged >= cutoff:
            # collect approvers
            pr_num = p.get("number")
            reviews = p.get("reviews") or []
            if not reviews and not _use_sample_data():
                rev = requests.get(f"{GITHUB_API}/repos/{DEFAULT_OWNER}/{DEFAULT_REPO}/pulls/{pr_num}/reviews", headers=HEADERS)
                reviews = rev.json() if rev.status_code==200 else []
            approvals = [r for r in reviews if r.get("state")=="APPROVED"]
            approvers = [a.get("user",{}).get("login") for a in approvals]
            out.append({
                "pr_number": pr_num,
                "title": p.get("title"),
                "merged_at": p.get("merged_at"),
                "approvers": approvers
            })
    return out
