"""
Cash Flow Analysis Module
Comprehensive analysis of company cash flow patterns and insights
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime


@dataclass
class CashFlowMetrics:
    """Cash flow metrics and ratios"""
    operating_cash_flow: Optional[float]
    free_cash_flow: Optional[float]
    free_cash_flow_yield: Optional[float]
    cash_conversion_cycle: Optional[float]
    operating_cash_flow_margin: Optional[float]
    capex_intensity: Optional[float]
    cash_flow_growth_rate: Optional[float]
    cash_flow_volatility: Optional[float]


@dataclass
class CashFlowInsights:
    """Cash flow analysis insights"""
    cash_flow_quality: str  # "Excellent", "Good", "Fair", "Poor"
    cash_generation_strength: str
    cash_flow_stability: str
    investment_efficiency: str
    working_capital_management: str
    insights: List[str]
    warnings: List[str]
    recommendations: List[str]


def calculate_cash_flow_metrics(company_info: Dict[str, Any], market_cap: Optional[float] = None) -> CashFlowMetrics:
    """
    Calculate comprehensive cash flow metrics
    
    Args:
        company_info: Company financial data
        market_cap: Market capitalization for yield calculations
    
    Returns:
        CashFlowMetrics object with calculated metrics
    """
    # Extract cash flow data
    operating_cash_flow = company_info.get('operatingCashflow')
    free_cash_flow = company_info.get('freeCashflow')
    capital_expenditure = company_info.get('capitalExpenditures')
    revenue = company_info.get('totalRevenue')
    
    # Calculate derived metrics
    free_cash_flow_yield = None
    if free_cash_flow and market_cap and market_cap > 0:
        free_cash_flow_yield = free_cash_flow / market_cap
    
    operating_cash_flow_margin = None
    if operating_cash_flow and revenue and revenue > 0:
        operating_cash_flow_margin = operating_cash_flow / revenue
    
    capex_intensity = None
    if capital_expenditure and revenue and revenue > 0:
        capex_intensity = abs(capital_expenditure) / revenue
    
    # Cash conversion cycle (simplified calculation)
    # This would ideally use receivables, inventory, and payables data
    cash_conversion_cycle = None
    if operating_cash_flow and revenue and revenue > 0:
        # Simplified: assume 30-60 days based on operating cash flow margin
        if operating_cash_flow_margin and operating_cash_flow_margin > 0.15:
            cash_conversion_cycle = 30  # Good cash conversion
        elif operating_cash_flow_margin and operating_cash_flow_margin > 0.05:
            cash_conversion_cycle = 45  # Moderate cash conversion
        else:
            cash_conversion_cycle = 60  # Poor cash conversion
    
    # Growth rate and volatility (would need historical data)
    cash_flow_growth_rate = None
    cash_flow_volatility = None
    
    return CashFlowMetrics(
        operating_cash_flow=operating_cash_flow,
        free_cash_flow=free_cash_flow,
        free_cash_flow_yield=free_cash_flow_yield,
        cash_conversion_cycle=cash_conversion_cycle,
        operating_cash_flow_margin=operating_cash_flow_margin,
        capex_intensity=capex_intensity,
        cash_flow_growth_rate=cash_flow_growth_rate,
        cash_flow_volatility=cash_flow_volatility
    )


def analyze_cash_flow_patterns(metrics: CashFlowMetrics, company_info: Dict[str, Any]) -> CashFlowInsights:
    """
    Analyze cash flow patterns and generate insights
    
    Args:
        metrics: CashFlowMetrics object
        company_info: Company financial data
    
    Returns:
        CashFlowInsights with analysis and recommendations
    """
    insights = []
    warnings = []
    recommendations = []
    
    # Cash Flow Quality Assessment
    cash_flow_quality = "Fair"
    if metrics.free_cash_flow and metrics.free_cash_flow > 0:
        if metrics.free_cash_flow_yield and metrics.free_cash_flow_yield > 0.05:  # >5% yield
            cash_flow_quality = "Excellent"
            insights.append("Strong free cash flow generation with high yield")
        elif metrics.free_cash_flow_yield and metrics.free_cash_flow_yield > 0.03:  # >3% yield
            cash_flow_quality = "Good"
            insights.append("Good free cash flow generation")
        else:
            cash_flow_quality = "Fair"
            insights.append("Moderate free cash flow generation")
    else:
        cash_flow_quality = "Poor"
        warnings.append("Negative or zero free cash flow - cash generation concerns")
        recommendations.append("Focus on improving cash generation and working capital management")
    
    # Cash Generation Strength
    cash_generation_strength = "Moderate"
    if metrics.operating_cash_flow_margin:
        if metrics.operating_cash_flow_margin > 0.15:  # >15% margin
            cash_generation_strength = "Strong"
            insights.append("Excellent operating cash flow margin (>15%)")
        elif metrics.operating_cash_flow_margin > 0.10:  # >10% margin
            cash_generation_strength = "Good"
            insights.append("Good operating cash flow margin (>10%)")
        elif metrics.operating_cash_flow_margin > 0.05:  # >5% margin
            cash_generation_strength = "Moderate"
            insights.append("Moderate operating cash flow margin")
        else:
            cash_generation_strength = "Weak"
            warnings.append("Low operating cash flow margin - operational efficiency concerns")
            recommendations.append("Improve operational efficiency and cost management")
    
    # Investment Efficiency
    investment_efficiency = "Moderate"
    if metrics.capex_intensity:
        if metrics.capex_intensity < 0.05:  # <5% of revenue
            investment_efficiency = "Efficient"
            insights.append("Low capital expenditure intensity - efficient operations")
        elif metrics.capex_intensity < 0.15:  # <15% of revenue
            investment_efficiency = "Moderate"
            insights.append("Moderate capital expenditure intensity")
        else:
            investment_efficiency = "High"
            warnings.append("High capital expenditure intensity - monitor ROI")
            recommendations.append("Ensure capital investments generate adequate returns")
    
    # Working Capital Management
    working_capital_management = "Moderate"
    if metrics.cash_conversion_cycle:
        if metrics.cash_conversion_cycle < 30:
            working_capital_management = "Excellent"
            insights.append("Excellent working capital management (<30 days)")
        elif metrics.cash_conversion_cycle < 45:
            working_capital_management = "Good"
            insights.append("Good working capital management")
        else:
            working_capital_management = "Poor"
            warnings.append("Poor working capital management (>45 days)")
            recommendations.append("Improve receivables collection and inventory management")
    
    # Cash Flow Stability (simplified assessment)
    cash_flow_stability = "Moderate"
    if metrics.operating_cash_flow and metrics.free_cash_flow:
        if metrics.free_cash_flow > metrics.operating_cash_flow * 0.5:
            cash_flow_stability = "Stable"
            insights.append("Stable cash flow generation")
        else:
            cash_flow_stability = "Volatile"
            warnings.append("Cash flow volatility concerns")
            recommendations.append("Focus on stabilizing cash generation")
    
    # Additional insights based on company characteristics
    sector = company_info.get('sector', '').lower()
    if 'technology' in sector or 'software' in sector:
        if metrics.capex_intensity and metrics.capex_intensity < 0.10:
            insights.append("Low capex intensity typical for technology companies")
        else:
            warnings.append("High capex intensity unusual for technology sector")
    
    if 'manufacturing' in sector or 'industrial' in sector:
        if metrics.capex_intensity and metrics.capex_intensity > 0.10:
            insights.append("Higher capex intensity expected for manufacturing sector")
        else:
            warnings.append("Low capex intensity may indicate underinvestment")
    
    # Generate plain language explanations
    if cash_flow_quality == "Excellent":
        insights.append("The company generates strong cash flows, indicating healthy operations and good financial management.")
    elif cash_flow_quality == "Good":
        insights.append("The company has solid cash generation capabilities with room for improvement.")
    elif cash_flow_quality == "Fair":
        insights.append("The company's cash generation is adequate but could be improved.")
    else:
        insights.append("The company faces challenges in generating sufficient cash flows.")
    
    return CashFlowInsights(
        cash_flow_quality=cash_flow_quality,
        cash_generation_strength=cash_generation_strength,
        cash_flow_stability=cash_flow_stability,
        investment_efficiency=investment_efficiency,
        working_capital_management=working_capital_management,
        insights=insights,
        warnings=warnings,
        recommendations=recommendations
    )


def generate_cash_flow_summary(metrics: CashFlowMetrics, insights: CashFlowInsights) -> Dict[str, Any]:
    """
    Generate a comprehensive cash flow summary
    
    Args:
        metrics: CashFlowMetrics object
        insights: CashFlowInsights object
    
    Returns:
        Dictionary with summary information
    """
    return {
        "metrics": {
            "operating_cash_flow": metrics.operating_cash_flow,
            "free_cash_flow": metrics.free_cash_flow,
            "free_cash_flow_yield": metrics.free_cash_flow_yield,
            "operating_cash_flow_margin": metrics.operating_cash_flow_margin,
            "capex_intensity": metrics.capex_intensity,
            "cash_conversion_cycle": metrics.cash_conversion_cycle
        },
        "quality_assessment": {
            "overall_quality": insights.cash_flow_quality,
            "generation_strength": insights.cash_generation_strength,
            "stability": insights.cash_flow_stability,
            "investment_efficiency": insights.investment_efficiency,
            "working_capital_management": insights.working_capital_management
        },
        "insights": insights.insights,
        "warnings": insights.warnings,
        "recommendations": insights.recommendations,
        "analysis_date": datetime.now().isoformat()
    }
