from pathlib import Path

import pandas as pd
import requests

from src.config import GPR_URL, GPR_SERIES

COLUMNS = ["date", "series", "value", "source"]
GPR_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "data_gpr_daily_recent.xls"

def download_gpr(path: Path = GPR_FILE) -> Path:
    """download gpr and save it"""
    path.parent.mkdir(parents=True, exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    r = requests.get(GPR_URL, timeout=60, headers=headers)
    r.raise_for_status()
    path.write_bytes(r.content)
    return path

def fetch_gpr(start:str, download:bool=True) -> pd.DataFrame:
    if download:
        download_gpr()
    raw = pd.read_excel(GPR_FILE)

    raw['date_clean'] = pd.to_datetime(raw['date'])

    df = raw.melt(
        id_vars = "date_clean",
        value_vars=GPR_SERIES,
        var_name="series",
        value_name="value",
    )
    df = df.rename(columns={"date_clean":"date"})

    df = df.dropna()
    df["source"] = "GPR"
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["value"] = df["value"].astype(float)

    return df[COLUMNS]

if __name__ == "__main__":
    test = fetch_gpr("2024-01-01")
    print(test.head())
    print(test.tail())
    print(test["series"].value_counts())