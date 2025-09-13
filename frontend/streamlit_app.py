"""
Streamlit UI for Evidence-on-Demand Bot (Full Prototype).
Run with: streamlit run frontend/streamlit_app.py
"""
import streamlit as st
import requests
import pandas as pd
from io import BytesIO

BACKEND_URL = "http://localhost:8000"

st.set_page_config(page_title="Evidence-on-Demand Bot", layout="centered")

st.title("AI-Powered Evidence-on-Demand Bot (Full Prototype)")
st.write("Enter an auditor query and get evidence from APIs or documents.")

with st.form("query_form"):
    q = st.text_input("Query (e.g., 'Why was PR #456 merged without approval?')", value="")
    source = st.selectbox("Source hint (optional)", ["auto", "github", "assets"])
    submitted = st.form_submit_button("Run Query")
if submitted:
    payload = {"query": q}
    if source != "auto":
        payload["source"] = source
    try:
        resp = requests.post(f"{BACKEND_URL}/api/query", json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        st.success(f"Results from: {data.get('source')}")
        result = data.get("result")
        if data.get("source") == "github":
            # If result is a dict for single PR
            if isinstance(result, dict) and result.get("pr_number") is not None:
                st.subheader(f"PR #{result.get('pr_number')}: {result.get('title')}")
                st.write(f"Author: {result.get('author')}")
                st.write(f"Merged: {result.get('merged')} at {result.get('merged_at')} by {result.get('merged_by')}")
                st.write(f"Approval count: {result.get('approval_count')}")
                st.write("Approvals:")
                st.table(result.get("approvals") or [])
                st.write("Raw PR object (truncated):")
                st.json(result.get("raw_pr"))
            else:
                # assume list of PRs
                df = pd.DataFrame([result])
                st.write(f"Total rows: {len(df)}")
                st.dataframe(df)
                to_csv = df.to_csv(index=False).encode("utf-8")
                st.download_button("Download CSV", data=to_csv, file_name="github_evidence.csv", mime="text/csv")
                buffer = BytesIO()
                with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
                    df.to_excel(writer, index=False, sheet_name="evidence")
                st.download_button("Download XLSX", data=buffer.getvalue(), file_name="github_evidence.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        else:
            # assume tabular
            df = pd.DataFrame(result)
            st.write(f"Total rows: {data.get('count')}")
            st.dataframe(df)
            # download buttons
            to_csv = df.to_csv(index=False).encode("utf-8")
            st.download_button("Download CSV", data=to_csv, file_name="evidence.csv", mime="text/csv")
            # excel
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
                df.to_excel(writer, index=False, sheet_name="evidence")
            st.download_button("Download XLSX", data=buffer.getvalue(), file_name="evidence.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as e:
        st.error(f"Failed to run query: {e}")
