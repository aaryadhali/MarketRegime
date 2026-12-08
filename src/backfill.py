from datetime import date, timedelta
import time
import pandas as pd
from src.config import START_DATE, TICKERS, FRED_SERIES
from src.db import get_connection, insert_prices, insert_indicators, insert_gpr, insert_gdelt, get_last_gdelt_date
from src.sources.yahoo import fetch_prices
from src.sources.fred import fetch_fred, get_fred_client
from src.sources.gpr import download_gpr, fetch_gpr
from src.sources.gdelt import fetch_gdelt

GDELT_MIN_DATE = date(2013, 4, 1)

def load_ticker(con, ticker:str) -> int:
    df = fetch_prices(ticker, START_DATE)
    added = insert_prices(con, df)
    #print(ticker, len(df), df['ticker'].unique() if not df.empty else "EMPTY")
    print(f"{ticker}: downloaded {len(df)}, added {added}")
    #return insert_prices(con, df)
    return added

def load_fred_series(con, series: str, fred) -> int:
    df = fetch_fred(series, START_DATE, fred)
    added = insert_indicators(con, df)
    print(f"{series}: downloaded {len(df)}, added {added}")
    return added

def load_gpr(con) -> int:
    df = fetch_gpr(START_DATE, download=True)
    added = insert_gpr(con, df)
    print(f"GPR: downloaded {len(df)}, added {added}")
    return added

def load_gdelt(con) -> int:
    last_date = get_last_gdelt_date(con)
    raw_start = (last_date + timedelta(days=1)) if last_date else pd.to_datetime(START_DATE).date()
    cur_start = max(raw_start, GDELT_MIN_DATE)
    yesterday = date.today() - timedelta(days=1)

    if cur_start > yesterday:
        print("GDELT: already up to date")
        return 0

    total_added = 0
    while cur_start <= yesterday:
        chunk_end = min(cur_start + timedelta(days=89), yesterday)
        df = fetch_gdelt(str(cur_start), str(chunk_end))
        added = insert_gdelt(con, df)
        total_added += added
        print(f"GDELT ({cur_start} to {chunk_end}): downloaded {len(df)}, added {added}")
        cur_start = chunk_end + timedelta(days=1)

    return total_added

def print_market_summary(con) -> None:
    summary = con.execute("""
        SELECT ticker,
            COUNT(*) AS rows,
            MIN(date) AS first_date,
            MAX(date) AS last_date
        FROM market_data
        GROUP BY ticker
        ORDER BY ticker
    """).df()
    print("\n=====Market Data Table Summary=====")
    print(summary.to_string(index=False))

def print_indicator_summary(con) -> None:
    indicator_summary = con.execute("""
        SELECT series,
            COUNT(*) AS rows,
            MIN(date) AS first_date,
            MAX(date) AS last_date
        FROM fred_indicators
        GROUP BY series
        ORDER BY series
    """).df()
    print("\n=====Fred Indicators Table Summary=====")
    print(indicator_summary.to_string(index=False))

def print_gpr_summary(con) -> None:
    gpr_summary = con.execute("""
        SELECT series,
            COUNT(*) AS rows,
            MIN(date) AS first_date,
            MAX(date) AS last_date
        FROM gpr_indicators
        GROUP BY series
        ORDER BY series
    """).df()
    print("\n=====GPR Indicators Table Summary=====")
    print(gpr_summary.to_string(index=False))

def print_gdelt_summary(con) -> None:
    gdelt_summary = con.execute("""
        SELECT series,
            COUNT(*) AS rows,
            MIN(date) AS first_date,
            MAX(date) AS last_date
        FROM gdelt_indicators
        GROUP BY series
        ORDER BY series
    """).df()
    print("\n=====GDELT Indicators Table Summary=====")
    print(gdelt_summary.to_string(index=False))

def main():
    con = get_connection()
    failed = []
    try:
        for ticker in TICKERS:
            try:
                load_ticker(con, ticker)
                #print(f"{ticker}: {n} rows")
            except Exception as e:
                print(f"{ticker}: {e}")
                failed.append(ticker)
            time.sleep(1)

        fred = get_fred_client()
        for series in FRED_SERIES:
            try:
                load_fred_series(con, series, fred)
            except Exception as e:
                print(f"{series}: {e}")
                failed.append(series)
            time.sleep(0.5)

        try:
            load_gpr(con)
        except Exception as e:
            print(f"GPR: {e}")
            failed.append("GPR")
        try:
            load_gdelt(con)
        except Exception as e:
            print(f"GDELT: {e}")
            failed.append("GDELT")

        if failed:
            print("Failed", failed)
        print_market_summary(con)
        print_indicator_summary(con)
        print_gpr_summary(con)
        print_gdelt_summary(con)
    finally:
        con.close()

if __name__ == "__main__":
    main()
    