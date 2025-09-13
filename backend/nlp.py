"""
A more featureful but still simple parser to detect intents for the hackathon usecases.
"""
import re
from datetime import datetime

def parse_query(q: str):
    q = q or ""
    qlow = q.lower()
    out = {}
    # detect PR like "PR #123" or "PR 123"
    m = re.search(r"pr\s*(?:#\s*)?(\d+)", q, re.IGNORECASE)
    if m:
        out["type"] = "pr"
        out["pr_number"] = int(m.group(1))
        out["source"] = "github"
        return out
    # intents
    if "merged without approval" in qlow or "merged without review" in qlow:
        out["intent"] = "merged_without_approval"
        out["source"] = "github"
        return out
    if "reviewed by" in qlow or "reviewed by keerthana-d" in qlow:
        # extract reviewer
        r = re.search(r"reviewed by\s+([a-zA-Z0-9_\-]+)", q, re.IGNORECASE)
        if r:
            out["intent"] = "reviewed_by_user"
            out["reviewer"] = r.group(1)
            out["source"] = "github"
            return out
    if "waiting for review" in qlow or "waiting for review for more than" in qlow or "waiting for review for" in qlow:
        out["intent"] = "waiting_for_review"
        # extract hours
        r = re.search(r"waiting for review for\s*(\d+)\s*hours?", q, re.IGNORECASE)
        if r:
            out["hours"] = int(r.group(1))
        else:
            out["hours"] = 24
        out["source"] = "github"
        return out
    if "merged in the last" in qlow or "merged in last" in qlow:
        r = re.search(r"merged in (?:the )?last\s*(\d+)\s*days?", q, re.IGNORECASE)
        days = int(r.group(1)) if r else 7
        out["intent"] = "merged_in_last_days"
        out["days"] = days
        out["source"] = "github"
        return out
    # assets
    if "laptop" in qlow or "asset" in qlow or "serialno" in qlow:
        out["type"] = "assets"
        out["item"] = "laptop" if "laptop" in qlow else "asset"
        out["source"] = "assets"
        return out
    # fallback
    return out
