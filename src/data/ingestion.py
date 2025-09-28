from __future__ import annotations

from datetime import datetime
from typing import Optional

import pandas as pd
import yfinance as yf
from sqlalchemy.dialects.sqlite import insert as sqlite_upsert

from src.db import PriceDaily, SessionLocal, init_db


def ensure_symbol_suffix(symbol: str) -> str:
    if not symbol.upper().endswith(".NS") and not symbol.upper().endswith(".BSE"):
        return f"{symbol}.NS"
    return symbol


def fetch_daily_history(symbol: str, period: str = "5y") -> pd.DataFrame:
    sym = ensure_symbol_suffix(symbol)
    tkr = yf.Ticker(sym)
    hist = tkr.history(period=period, auto_adjust=False)
    if hist.empty:
        return hist
    hist = hist.rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Adj Close": "adj_close",
            "Volume": "volume",
        }
    )
    hist.index = pd.to_datetime(hist.index).tz_localize(None)
    hist.reset_index(inplace=True)
    hist.rename(columns={"Date": "date"}, inplace=True)
    return hist[["date", "open", "high", "low", "close", "adj_close", "volume"]]


def upsert_prices(symbol: str, df: pd.DataFrame) -> int:
    if df is None or df.empty:
        return 0
    init_db()
    sym = ensure_symbol_suffix(symbol).upper()
    rows = 0
    with SessionLocal() as session:
        for _, row in df.iterrows():
            stmt = sqlite_upsert(PriceDaily).values(
                symbol=sym,
                date=pd.to_datetime(row["date"]).date(),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                adj_close=float(row.get("adj_close", row["close"])),
                volume=float(row["volume"] or 0.0),
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=[PriceDaily.symbol, PriceDaily.date],
                set_=dict(
                    open=stmt.excluded.open,
                    high=stmt.excluded.high,
                    low=stmt.excluded.low,
                    close=stmt.excluded.close,
                    adj_close=stmt.excluded.adj_close,
                    volume=stmt.excluded.volume,
                ),
            )
            session.execute(stmt)
            rows += 1
        session.commit()
    return rows


def get_last_close(symbol: str) -> Optional[float]:
    df = fetch_daily_history(symbol, period="1y")
    if df.empty:
        return None
    return float(df.iloc[-1]["close"])  # last available close


def fetch_dividends(symbol: str) -> pd.Series:
    sym = ensure_symbol_suffix(symbol)
    tkr = yf.Ticker(sym)
    div = tkr.dividends
    if div is None:
        return pd.Series(dtype=float)
    div.index = pd.to_datetime(div.index).tz_localize(None)
    return div
