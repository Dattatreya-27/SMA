from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from src.data.ingestion import ensure_symbol_suffix, fetch_dividends

RISK_FREE = float(os.getenv("RISK_FREE_RATE_INR", 0.07))
EQUITY_RISK_PREMIUM = float(os.getenv("EQUITY_RISK_PREMIUM", 0.05))
DEFAULT_DIV_GROWTH = float(os.getenv("DEFAULT_DIV_GROWTH", 0.04))


@dataclass
class ValuationResult:
    intrinsic_value: Optional[float]
    method: str
    details: dict


def estimate_ke(beta: Optional[float] = None) -> float:
    beta_eff = beta if beta and beta > 0 else 1.0
    return RISK_FREE + beta_eff * EQUITY_RISK_PREMIUM


def ddm_gordon(last_dividend: Optional[float], growth: float, ke: float) -> ValuationResult:
    if last_dividend is None or last_dividend <= 0 or ke <= growth:
        return ValuationResult(intrinsic_value=None, method="DDM", details={"reason": "invalid inputs"})
    iv = (last_dividend * (1 + growth)) / (ke - growth)
    return ValuationResult(intrinsic_value=float(iv), method="DDM", details={"last_div": last_dividend, "g": growth, "ke": ke})


def infer_div_growth(symbol: str) -> float:
    div = fetch_dividends(symbol)
    if div is None or len(div) < 4:
        return DEFAULT_DIV_GROWTH
    # Use 3-year CAGR on annualized sums
    df = div.to_frame("div").copy()
    df["year"] = df.index.year
    annual = df.groupby("year")["div"].sum()
    if len(annual) < 3:
        return DEFAULT_DIV_GROWTH
    start, end = annual.iloc[0], annual.iloc[-1]
    years = len(annual) - 1
    if start <= 0 or end <= 0 or years <= 0:
        return DEFAULT_DIV_GROWTH
    try:
        cagr = (end / start) ** (1 / years) - 1
        if np.isfinite(cagr) and -0.2 <= cagr <= 0.3:
            return float(cagr)
    except Exception:
        pass
    return DEFAULT_DIV_GROWTH


def fair_pe_from_growth(ke: float, g: float) -> float:
    # Simple heuristic bounded fair P/E
    if ke <= g:
        return 25.0
    pe = (1 + g) / (ke - g)
    return float(max(5.0, min(25.0, pe)))


def intrinsic_via_pe(eps_ttm: Optional[float], ke: float, g: float) -> ValuationResult:
    if eps_ttm is None or eps_ttm <= 0:
        return ValuationResult(None, "FAIR_PE", {"reason": "no eps"})
    fair_pe = fair_pe_from_growth(ke, g)
    iv = eps_ttm * fair_pe
    return ValuationResult(float(iv), "FAIR_PE", {"eps_ttm": eps_ttm, "fair_pe": fair_pe, "ke": ke, "g": g})


def intrinsic_value(symbol: str, price: Optional[float], eps_ttm: Optional[float], beta: Optional[float], last_dividend: Optional[float]) -> ValuationResult:
    ke = estimate_ke(beta)
    g = infer_div_growth(symbol)

    ddm_res = ddm_gordon(last_dividend, g, ke)
    pe_res = intrinsic_via_pe(eps_ttm, ke, g)

    # Ensemble: prefer DDM if valid and dividend payer, else PE method
    if ddm_res.intrinsic_value is not None and last_dividend and last_dividend > 0:
        iv = ddm_res.intrinsic_value
        method = ddm_res.method
        details = ddm_res.details
    else:
        iv = pe_res.intrinsic_value
        method = pe_res.method
        details = pe_res.details

    return ValuationResult(iv, method, {**details, "price": price, "ke": ke, "g": g})
