START_DATE = "2005-01-01"

TICKERS = [
    "SPY", "QQQ", "IWM",
    "XLK", "XLF", "XLE", "XLY", "XLP", "XLU", "TLT", "GLD",
    "^VIX", "^VIX3M", "CL=F", "DX-Y.NYB",
    "^N225"
]

FRED_SERIES = [
    "T10Y2Y", #10 year minus 2 year treasury yield
    "T10Y3M",
    "DGS10", #10 year treasury yield
    "BAA10Y", #High yield credit spread BAMLH0A0HYM2
    "USEPUINDXD", #economic policy uncertainty index (daily)
    "SAHMREALTIME",
]

GPR_URL= "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls"
GPR_SERIES = [
    "GPRD",
    "GPRD_ACT",
    "GPRD_THREAT"
]

