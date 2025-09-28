from __future__ import annotations

from sqlalchemy import Column, Date, Float, Integer, MetaData, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///sma.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

metadata = MetaData()
Base = declarative_base(metadata=metadata)


class PriceDaily(Base):
    __tablename__ = "prices_daily"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, index=True, nullable=False)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    adj_close = Column(Float)
    volume = Column(Float)


class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, index=True, nullable=False)
    intrinsic_value = Column(Float)
    price = Column(Float)
    mispricing_pct = Column(Float)
    label = Column(String)  # BUY / HOLD / SELL


class FIIData(Base):
    __tablename__ = "fii_data"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, index=True, nullable=False)
    fii_percentage = Column(Float)
    fii_value = Column(Float)
    total_shares = Column(Float)
    fii_shares = Column(Float)


class BusinessAnalysis(Base):
    __tablename__ = "business_analysis"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, index=True, nullable=False)
    financial_score = Column(Float)
    debt_to_equity = Column(Float)
    current_ratio = Column(Float)
    roe = Column(Float)
    operating_margin = Column(Float)
    free_cash_flow = Column(Float)
    analysis_data = Column(String)  # JSON string for complex data


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
