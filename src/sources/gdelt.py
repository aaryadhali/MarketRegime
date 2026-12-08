from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from io import BytesIO
from zipfile import ZipFile
import pandas as pd
import requests

COLUMNS = ["date", "series", "value", "source"]
GDELT_DAILY_URL = "http://data.gdeltproject.org/events/{ymd}.export.CSV.zip"

BUCKET_MAP = {
    "01": "COOP", "02": "COOP", "03": "COOP", "04": "COOP", "05": "COOP",
    "06": "ECON", "07": "ECON", "08": "ECON",
    "10": "TENSION", "11": "TENSION", "12": "TENSION", "13": "TENSION",
    "14": "CONFLICT", "15": "CONFLICT", "17": "CONFLICT",
    "18": "CONFLICT", "19": "CONFLICT", "20": "CONFLICT",
}

def _fetch_one_day(day: date, session: requests.Session) -> pd.DataFrame:
    ymd = day.strftime("%Y%m%d")
    r = session.get(GDELT_DAILY_URL.format(ymd=ymd), timeout=30)
    if r.status_code == 404:
        return pd.DataFrame(columns=COLUMNS)
    r.raise_for_status()

    with ZipFile(BytesIO(r.content)) as zf:
        name = zf.namelist()[0]
        # Col 7: Actor1CountryCode, Col 28: EventRootCode, Col 34: AvgTone
        df = pd.read_csv(
            zf.open(name),
            sep="\t",
            header=None,
            usecols=[7, 28, 34],
            names=["country", "root_code", "tone"],
            dtype={"country": str, "root_code": str, "tone": float},
            encoding="latin-1",
            on_bad_lines="skip",
        )

    df = df[df["country"] == "USA"].copy()
    df["bucket"] = df["root_code"].map(BUCKET_MAP)
    df = df.dropna(subset=["bucket", "tone"])
    if df.empty:
        return pd.DataFrame(columns=COLUMNS)

    grouped = df.groupby("bucket")["tone"].agg(avg_tone="mean", article_vol="count").reset_index()

    tone_rows = pd.DataFrame({
        "date": day,
        "series": "GDELT_TONE_" + grouped["bucket"],
        "value": grouped["avg_tone"].astype(float),
        "source": "GDELT",
    })
    vol_rows = pd.DataFrame({
        "date": day,
        "series": "GDELT_VOL_" + grouped["bucket"],
        "value": grouped["article_vol"].astype(float),
        "source": "GDELT",
    })
    return pd.concat([tone_rows, vol_rows], ignore_index=True)

def fetch_gdelt(start: str, end: str | None = None, max_workers: int = 10) -> pd.DataFrame:
    cur = pd.to_datetime(start).date()
    stop = pd.to_datetime(end).date() if end else date.today() - timedelta(days=1)

    days = []
    while cur <= stop:
        days.append(cur)
        cur += timedelta(days=1)

    if not days:
        return pd.DataFrame(columns=COLUMNS)

    frames = []
    with requests.Session() as session:
        adapter = requests.adapters.HTTPAdapter(pool_connections=max_workers, pool_maxsize=max_workers)
        session.mount("http://", adapter)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_day = {executor.submit(_fetch_one_day, d, session): d for d in days}
            for future in as_completed(future_to_day):
                d = future_to_day[future]
                try:
                    day_df = future.result()
                    if not day_df.empty:
                        frames.append(day_df)
                except Exception as e:
                    print(f"GDELT {d}: {e}")

    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(frames, ignore_index=True).sort_values(["date", "series"])[COLUMNS]


if __name__ == "__main__":
    sample = fetch_gdelt("2024-01-01", "2024-01-05")
    print(sample.head(10))