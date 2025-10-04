from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Optional, Dict, Any

import numpy as np
import pandas as pd

from src.data.ingestion import ensure_symbol_suffix, fetch_dividends

RISK_FREE = float(os.getenv("RISK_FREE_RATE_INR", 0.07))
EQUITY_RISK_PREMIUM = float(os.getenv("EQUITY_RISK_PREMIUM", 0.05))
DEFAULT_DIV_GROWTH = float(os.getenv("DEFAULT_DIV_GROWTH", 0.04))
DEFAULT_TERMINAL_GROWTH = float(os.getenv("DEFAULT_TERMINAL_GROWTH", 0.03))
DEFAULT_TAX_RATE = float(os.getenv("DEFAULT_TAX_RATE", 0.25))


@dataclass
class ValuationResult:
    intrinsic_value: Optional[float]
    method: str
    details: dict


def estimate_ke(beta: Optional[float] = None) -> float:
    """Estimate cost of equity using CAPM model"""
    beta_eff = beta if beta and beta > 0 else 1.0
    return RISK_FREE + beta_eff * EQUITY_RISK_PREMIUM


def estimate_wacc(
    beta: Optional[float] = None,
    debt_to_equity: Optional[float] = None,
    tax_rate: float = DEFAULT_TAX_RATE
) -> float:
    """
    Estimate Weighted Average Cost of Capital (WACC)
    
    Args:
        beta: Stock beta for cost of equity calculation
        debt_to_equity: Debt-to-equity ratio for capital structure
        tax_rate: Corporate tax rate
    
    Returns:
        WACC as decimal (e.g., 0.12 for 12%)
    """
    # Cost of equity using CAPM
    ke = estimate_ke(beta)
    
    # Cost of debt (simplified - using risk-free rate + spread)
    kd = RISK_FREE + 0.02  # 2% spread over risk-free rate
    
    # Capital structure weights
    if debt_to_equity is not None and debt_to_equity >= 0:
        # debt_to_equity = D/E, so D/(D+E) = (D/E) / (1 + D/E)
        debt_weight = debt_to_equity / (1 + debt_to_equity)
        equity_weight = 1 - debt_weight
    else:
        # Assume 100% equity if no debt info
        debt_weight = 0.0
        equity_weight = 1.0
    
    # WACC = (E/V * Ke) + (D/V * Kd * (1-T))
    wacc = (equity_weight * ke) + (debt_weight * kd * (1 - tax_rate))
    
    return wacc


def calculate_free_cash_flow(company_info: Dict[str, Any]) -> Optional[float]:
    """
    Calculate free cash flow per share from available financial data
    
    Args:
        company_info: Company financial data dictionary
    
    Returns:
        Estimated free cash flow per share or None if insufficient data
    """
    # Method 1: Direct free cash flow (if available)
    if 'freeCashflow' in company_info and company_info['freeCashflow']:
        return float(company_info['freeCashflow'])
    
    # Get shares outstanding for per-share calculation
    shares_outstanding = company_info.get('sharesOutstanding')
    if not shares_outstanding or shares_outstanding <= 0:
        # Fallback: estimate from market cap and price
        market_cap = company_info.get('marketCap')
        current_price = company_info.get('currentPrice')
        if market_cap and current_price and current_price > 0:
            shares_outstanding = market_cap / current_price
        else:
            return None
    
    # Method 2: Calculate from EBITDA and estimates
    ebitda = company_info.get('ebitda')
    net_income = company_info.get('netIncomeToCommon')
    total_revenue = company_info.get('totalRevenue')
    
    if ebitda and ebitda > 0:
        # Estimate free cash flow as EBITDA * 0.6 (rough approximation)
        # This accounts for taxes, working capital changes, and capex
        estimated_fcf_total = ebitda * 0.6
        estimated_fcf_per_share = estimated_fcf_total / shares_outstanding
        return float(estimated_fcf_per_share)
    
    # Method 3: Calculate from net income and revenue
    if net_income and total_revenue and net_income > 0 and total_revenue > 0:
        # Estimate free cash flow as net income * 1.2 (rough approximation)
        # This accounts for depreciation and working capital changes
        estimated_fcf_total = net_income * 1.2
        estimated_fcf_per_share = estimated_fcf_total / shares_outstanding
        return float(estimated_fcf_per_share)
    
    # Method 4: Use operating cash flow if available
    operating_cash_flow = company_info.get('operatingCashflow')
    if operating_cash_flow and operating_cash_flow > 0:
        # Estimate capex as 10% of revenue (rough approximation)
        revenue = company_info.get('totalRevenue', 0)
        estimated_capex = revenue * 0.1 if revenue > 0 else operating_cash_flow * 0.2
        estimated_fcf_total = operating_cash_flow - estimated_capex
        estimated_fcf_per_share = estimated_fcf_total / shares_outstanding
        return float(estimated_fcf_per_share) if estimated_fcf_per_share > 0 else None
    
    return None


def estimate_growth_rate(company_info: Dict[str, Any]) -> float:
    """
    Estimate sustainable growth rate from company fundamentals
    
    Args:
        company_info: Dictionary containing company financial data
    
    Returns:
        Estimated growth rate as decimal
    """
    # Try multiple approaches to estimate growth
    
    # 1. ROE-based growth (if available)
    roe = company_info.get('returnOnEquity')
    if roe and roe > 0:
        # Sustainable growth = ROE * retention ratio
        # Assume 60% retention ratio for conservative estimate
        roe_growth = roe * 0.6
        if 0.01 <= roe_growth <= 0.25:  # Reasonable range
            return float(roe_growth)
    
    # 2. Operating margin trend (simplified)
    op_margin = company_info.get('operatingMargins')
    if op_margin and op_margin > 0.1:  # >10% operating margin
        # Higher margins suggest better growth potential
        margin_growth = min(0.15, op_margin * 0.8)  # Cap at 15%
        return float(margin_growth)
    
    # 3. Dividend growth (if available)
    symbol = company_info.get('symbol', '')
    if symbol:
        div_growth = infer_div_growth(symbol)
        if div_growth > 0:
            return div_growth
    
    # 4. Default growth rate
    return DEFAULT_DIV_GROWTH


def dcf_valuation(
    free_cash_flow: Optional[float],
    company_info: Dict[str, Any],
    projection_years: int = 10,
    terminal_growth: Optional[float] = None
) -> ValuationResult:
    """
    Discounted Cash Flow (DCF) valuation method
    
    Args:
        free_cash_flow: Current free cash flow (if available)
        company_info: Company financial data dictionary
        projection_years: Number of years to project cash flows
        terminal_growth: Terminal growth rate (default: 3%)
    
    Returns:
        ValuationResult with DCF intrinsic value
    """
    # Calculate free cash flow from available data if not provided
    if free_cash_flow is None or free_cash_flow <= 0:
        free_cash_flow = calculate_free_cash_flow(company_info)
    
    if free_cash_flow is None or free_cash_flow <= 0:
        return ValuationResult(
            intrinsic_value=None,
            method="DCF",
            details={"reason": "no_free_cash_flow", "attempted_calculation": True}
        )
    
    # Get required parameters
    beta = company_info.get('beta')
    debt_to_equity = company_info.get('debtToEquity')
    growth_rate = estimate_growth_rate(company_info)
    terminal_growth_rate = terminal_growth or DEFAULT_TERMINAL_GROWTH
    wacc = estimate_wacc(beta, debt_to_equity)
    
    # Validate inputs
    if wacc <= terminal_growth_rate:
        return ValuationResult(
            intrinsic_value=None,
            method="DCF",
            details={"reason": "wacc_too_low", "wacc": wacc, "terminal_growth": terminal_growth_rate}
        )
    
    # Project free cash flows
    projected_fcf = []
    for year in range(1, projection_years + 1):
        fcf_year = free_cash_flow * ((1 + growth_rate) ** year)
        pv_fcf = fcf_year / ((1 + wacc) ** year)
        projected_fcf.append(pv_fcf)
    
    # Terminal value calculation
    terminal_fcf = free_cash_flow * ((1 + growth_rate) ** projection_years) * (1 + terminal_growth_rate)
    terminal_value = terminal_fcf / (wacc - terminal_growth_rate)
    pv_terminal = terminal_value / ((1 + wacc) ** projection_years)
    
    # Total intrinsic value
    intrinsic_value = sum(projected_fcf) + pv_terminal
    
    # Prepare detailed breakdown
    details = {
        "free_cash_flow": free_cash_flow,
        "growth_rate": growth_rate,
        "terminal_growth": terminal_growth_rate,
        "wacc": wacc,
        "projection_years": projection_years,
        "terminal_value": pv_terminal,
        "projected_fcf_pv": sum(projected_fcf),
        "beta": beta,
        "debt_to_equity": debt_to_equity
    }
    
    return ValuationResult(
        intrinsic_value=float(intrinsic_value),
        method="DCF",
        details=details
    )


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


def intrinsic_value(
    symbol: str, 
    price: Optional[float], 
    eps_ttm: Optional[float], 
    beta: Optional[float], 
    last_dividend: Optional[float],
    company_info: Optional[Dict[str, Any]] = None
) -> ValuationResult:
    """
    Calculate intrinsic value using ensemble approach with DCF as primary method
    
    Args:
        symbol: Stock symbol
        price: Current stock price
        eps_ttm: Trailing twelve months EPS
        beta: Stock beta
        last_dividend: Last dividend paid
        company_info: Additional company information for DCF
    
    Returns:
        ValuationResult with intrinsic value and method used
    """
    # Prepare company info for DCF
    if company_info is None:
        company_info = {}
    
    # Add symbol to company info for growth estimation
    company_info['symbol'] = symbol
    
    # Calculate required return
    ke = estimate_ke(beta)
    g = infer_div_growth(symbol)
    
    # Try DCF first (most comprehensive method)
    free_cash_flow = calculate_free_cash_flow(company_info)
    dcf_res = dcf_valuation(free_cash_flow, company_info)
    
    # Fallback methods
    ddm_res = ddm_gordon(last_dividend, g, ke)
    pe_res = intrinsic_via_pe(eps_ttm, ke, g)
    
    # Ensemble selection: DCF > DDM > P/E
    if dcf_res.intrinsic_value is not None and free_cash_flow and free_cash_flow > 0:
        # DCF is available and valid
        iv = dcf_res.intrinsic_value
        method = dcf_res.method
        details = dcf_res.details
    elif ddm_res.intrinsic_value is not None and last_dividend and last_dividend > 0:
        # DDM fallback for dividend payers
        iv = ddm_res.intrinsic_value
        method = ddm_res.method
        details = ddm_res.details
    else:
        # P/E fallback
        iv = pe_res.intrinsic_value
        method = pe_res.method
        details = pe_res.details
    
    # Add common details
    details.update({
        "price": price,
        "ke": ke,
        "g": g,
        "method_priority": "DCF > DDM > P/E",
        "dcf_available": dcf_res.intrinsic_value is not None,
        "ddm_available": ddm_res.intrinsic_value is not None,
        "pe_available": pe_res.intrinsic_value is not None
    })
    
    return ValuationResult(iv, method, details)
