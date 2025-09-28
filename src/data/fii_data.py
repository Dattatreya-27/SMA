from __future__ import annotations

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.dialects.sqlite import insert as sqlite_upsert

from src.db import FIIData, SessionLocal, init_db


def generate_mock_fii_data(symbol: str, quarters: int = 8) -> pd.DataFrame:
    """
    Generate mock FII data for demonstration purposes.
    In a real implementation, this would fetch data from actual FII data sources.
    """
    # Generate quarterly dates - ensure we get exactly the requested number of quarters
    end_date = datetime.now()
    start_date = end_date - timedelta(days=quarters * 90)
    
    # Generate exactly the requested number of quarterly dates
    dates = pd.date_range(start=start_date, periods=quarters, freq='QE')
    
    # Generate realistic FII percentage data with some trend
    np.random.seed(hash(symbol) % 2**32)  # Consistent seed per symbol
    
    # Base FII percentage (varies by symbol)
    base_fii = np.random.uniform(5, 15)
    
    # Add trend (increasing or decreasing)
    trend = np.random.choice([-0.5, 0, 0.5])  # -0.5% to +0.5% per quarter
    
    fii_percentages = []
    for i in range(quarters):
        # Add trend and some noise
        fii_pct = base_fii + (trend * i) + np.random.normal(0, 1)
        fii_pct = max(0, min(25, fii_pct))  # Clamp between 0% and 25%
        fii_percentages.append(fii_pct)
    
    # Generate related data
    total_shares = np.random.uniform(1000000, 10000000)  # 1M to 10M shares
    fii_shares = [total_shares * pct / 100 for pct in fii_percentages]
    fii_values = [shares * np.random.uniform(100, 2000) for shares in fii_shares]  # Mock share prices
    
    # Ensure all arrays have the same length
    df = pd.DataFrame({
        'date': dates,
        'fii_percentage': fii_percentages,
        'fii_value': fii_values,
        'total_shares': [total_shares] * len(dates),
        'fii_shares': fii_shares
    })
    
    return df


def fetch_fii_data(symbol: str, quarters: int = 8) -> pd.DataFrame:
    """
    Fetch FII data for a symbol.
    Currently returns mock data, but can be extended to fetch real data.
    """
    # In a real implementation, you would:
    # 1. Check if data exists in database
    # 2. If not, fetch from external API (e.g., BSE/NSE APIs)
    # 3. Store in database
    # 4. Return the data
    
    # For now, return mock data
    return generate_mock_fii_data(symbol, quarters)


def upsert_fii_data(symbol: str, df: pd.DataFrame) -> int:
    """
    Store FII data in the database.
    """
    if df is None or df.empty:
        return 0
    
    init_db()
    sym = symbol.upper()
    rows = 0
    
    with SessionLocal() as session:
        for _, row in df.iterrows():
            stmt = sqlite_upsert(FIIData).values(
                symbol=sym,
                date=pd.to_datetime(row["date"]).date(),
                fii_percentage=float(row["fii_percentage"]),
                fii_value=float(row.get("fii_value", 0)),
                total_shares=float(row.get("total_shares", 0)),
                fii_shares=float(row.get("fii_shares", 0))
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=['symbol', 'date'],
                set_=dict(
                    fii_percentage=stmt.excluded.fii_percentage,
                    fii_value=stmt.excluded.fii_value,
                    total_shares=stmt.excluded.total_shares,
                    fii_shares=stmt.excluded.fii_shares
                )
            )
            session.execute(stmt)
            rows += 1
        session.commit()
    
    return rows


def get_latest_fii_data(symbol: str) -> Optional[pd.DataFrame]:
    """
    Get the latest FII data for a symbol from the database.
    """
    init_db()
    sym = symbol.upper()
    
    with SessionLocal() as session:
        result = session.query(FIIData).filter(
            FIIData.symbol == sym
        ).order_by(FIIData.date.desc()).all()
        
        if not result:
            return None
        
        data = []
        for row in result:
            data.append({
                'date': row.date,
                'fii_percentage': row.fii_percentage,
                'fii_value': row.fii_value,
                'total_shares': row.total_shares,
                'fii_shares': row.fii_shares
            })
        
        return pd.DataFrame(data)


def get_fii_trend_data(symbol: str, quarters: int = 4) -> pd.DataFrame:
    """
    Get FII trend data for analysis.
    """
    # First try to get from database
    df = get_latest_fii_data(symbol)
    
    if df is None or len(df) < quarters:
        # If not enough data, generate mock data
        df = generate_mock_fii_data(symbol, quarters)
        # Store it for future use
        upsert_fii_data(symbol, df)
    
    # Return only the requested number of quarters
    return df.tail(quarters).reset_index(drop=True)
