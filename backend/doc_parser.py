"""
Document parsing helpers for non-API sources.
Provides CSV/XLS/PDF parsing using pandas and pdfplumber (PDF text extraction minimal).
"""
import pandas as pd
from pathlib import Path
import pdfplumber

DATA_DIR = Path(__file__).resolve().parents[0].parent / "data"
ASSETS_XLSX = DATA_DIR / "assets.xlsx"
ASSETS_CSV = DATA_DIR / "assets.csv"
ASSETS_PDF = DATA_DIR / "asset_register.pdf"

def query_assets(item_keyword: str):
    # try excel first
    if ASSETS_XLSX.exists():
        df = pd.read_excel(ASSETS_XLSX)
    elif ASSETS_CSV.exists():
        df = pd.read_csv(ASSETS_CSV)
    else:
        # try pdf fallback (very simple)
        if ASSETS_PDF.exists():
            texts = []
            with pdfplumber.open(ASSETS_PDF) as pdf:
                for p in pdf.pages:
                    texts.append(p.extract_text())
            txt = "\n".join(texts)
            # create a simple dataframe with whole text
            return pd.DataFrame([{"text": txt}])
        return pd.DataFrame(columns=["SerialNo","Model","Owner","Status","PurchaseDate"])
    # basic filter (case-insensitive contains on Model/Category)
    cols = [c for c in df.columns]
    mask = df.apply(lambda row: row.astype(str).str.contains(item_keyword, case=False, na=False).any(), axis=1)
    filtered = df[mask]
    return filtered.reset_index(drop=True)
