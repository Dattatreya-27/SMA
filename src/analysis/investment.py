"""
Investment Pattern Analysis Module
Analyzes where the company is investing its money and capital allocation strategy
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime


@dataclass
class InvestmentMetrics:
    """Investment-related financial metrics"""
    capital_expenditure: Optional[float]
    research_development: Optional[float]
    acquisitions: Optional[float]
    dividends_paid: Optional[float]
    share_repurchases: Optional[float]
    capex_intensity: Optional[float]
    r_d_intensity: Optional[float]
    dividend_yield: Optional[float]
    payout_ratio: Optional[float]
    reinvestment_rate: Optional[float]


@dataclass
class InvestmentInsights:
    """Investment pattern analysis insights"""
    investment_strategy: str  # "Growth-focused", "Dividend-focused", "Balanced", "Conservative"
    capital_allocation_quality: str  # "Excellent", "Good", "Fair", "Poor"
    growth_investment_level: str  # "High", "Moderate", "Low", "Minimal"
    shareholder_return_focus: str  # "High", "Moderate", "Low", "Minimal"
    investment_efficiency: str  # "Efficient", "Moderate", "Inefficient", "Poor"
    insights: List[str]
    warnings: List[str]
    recommendations: List[str]


def calculate_investment_metrics(company_info: Dict[str, Any], market_cap: Optional[float] = None) -> InvestmentMetrics:
    """
    Calculate comprehensive investment metrics
    
    Args:
        company_info: Company financial data
        market_cap: Market capitalization for yield calculations
    
    Returns:
        InvestmentMetrics object with calculated metrics
    """
    # Extract investment-related data
    capital_expenditure = company_info.get('capitalExpenditures')
    research_development = company_info.get('researchAndDevelopment')
    revenue = company_info.get('totalRevenue')
    net_income = company_info.get('netIncomeToCommon')
    dividends_paid = company_info.get('dividendsPaid')
    share_repurchases = company_info.get('treasuryStock')
    
    # Calculate intensity ratios
    capex_intensity = None
    if capital_expenditure and revenue and revenue > 0:
        capex_intensity = abs(capital_expenditure) / revenue
    
    r_d_intensity = None
    if research_development and revenue and revenue > 0:
        r_d_intensity = research_development / revenue
    
    # Dividend metrics
    dividend_yield = None
    if dividends_paid and market_cap and market_cap > 0:
        dividend_yield = abs(dividends_paid) / market_cap
    
    payout_ratio = None
    if dividends_paid and net_income and net_income > 0:
        payout_ratio = abs(dividends_paid) / net_income
    
    # Reinvestment rate (simplified calculation)
    reinvestment_rate = None
    if capital_expenditure and research_development and net_income and net_income > 0:
        total_investment = abs(capital_expenditure) + research_development
        reinvestment_rate = total_investment / net_income
    
    return InvestmentMetrics(
        capital_expenditure=capital_expenditure,
        research_development=research_development,
        acquisitions=None,  # Would need additional data
        dividends_paid=dividends_paid,
        share_repurchases=share_repurchases,
        capex_intensity=capex_intensity,
        r_d_intensity=r_d_intensity,
        dividend_yield=dividend_yield,
        payout_ratio=payout_ratio,
        reinvestment_rate=reinvestment_rate
    )


def analyze_investment_patterns(metrics: InvestmentMetrics, company_info: Dict[str, Any]) -> InvestmentInsights:
    """
    Analyze investment patterns and generate insights
    
    Args:
        metrics: InvestmentMetrics object
        company_info: Company financial data
    
    Returns:
        InvestmentInsights with analysis and recommendations
    """
    insights = []
    warnings = []
    recommendations = []
    
    # Investment Strategy Assessment
    investment_strategy = "Balanced"
    growth_score = 0
    dividend_score = 0
    
    # Growth investment scoring
    if metrics.capex_intensity:
        if metrics.capex_intensity > 0.15:  # >15% of revenue
            growth_score += 3
        elif metrics.capex_intensity > 0.08:  # >8% of revenue
            growth_score += 2
        elif metrics.capex_intensity > 0.03:  # >3% of revenue
            growth_score += 1
    
    if metrics.r_d_intensity:
        if metrics.r_d_intensity > 0.10:  # >10% of revenue
            growth_score += 3
        elif metrics.r_d_intensity > 0.05:  # >5% of revenue
            growth_score += 2
        elif metrics.r_d_intensity > 0.02:  # >2% of revenue
            growth_score += 1
    
    if metrics.reinvestment_rate:
        if metrics.reinvestment_rate > 0.5:  # >50% of net income
            growth_score += 2
        elif metrics.reinvestment_rate > 0.3:  # >30% of net income
            growth_score += 1
    
    # Dividend investment scoring
    if metrics.dividend_yield:
        if metrics.dividend_yield > 0.05:  # >5% yield
            dividend_score += 3
        elif metrics.dividend_yield > 0.03:  # >3% yield
            dividend_score += 2
        elif metrics.dividend_yield > 0.01:  # >1% yield
            dividend_score += 1
    
    if metrics.payout_ratio:
        if metrics.payout_ratio > 0.6:  # >60% payout
            dividend_score += 2
        elif metrics.payout_ratio > 0.3:  # >30% payout
            dividend_score += 1
    
    # Determine strategy
    if growth_score >= 6 and dividend_score <= 2:
        investment_strategy = "Growth-focused"
        insights.append("Company prioritizes growth investments over shareholder returns")
    elif dividend_score >= 4 and growth_score <= 3:
        investment_strategy = "Dividend-focused"
        insights.append("Company prioritizes shareholder returns through dividends")
    elif growth_score >= 4 and dividend_score >= 3:
        investment_strategy = "Balanced"
        insights.append("Company maintains balanced approach to growth and shareholder returns")
    else:
        investment_strategy = "Conservative"
        insights.append("Company maintains conservative investment approach")
    
    # Capital Allocation Quality
    capital_allocation_quality = "Fair"
    quality_score = 0
    
    # Check for reasonable capex intensity
    if metrics.capex_intensity:
        if 0.03 <= metrics.capex_intensity <= 0.20:  # 3-20% range
            quality_score += 2
        elif 0.01 <= metrics.capex_intensity <= 0.30:  # 1-30% range
            quality_score += 1
    
    # Check for reasonable R&D intensity
    if metrics.r_d_intensity:
        if 0.02 <= metrics.r_d_intensity <= 0.15:  # 2-15% range
            quality_score += 2
        elif 0.01 <= metrics.r_d_intensity <= 0.25:  # 1-25% range
            quality_score += 1
    
    # Check payout ratio reasonableness
    if metrics.payout_ratio:
        if 0.2 <= metrics.payout_ratio <= 0.6:  # 20-60% range
            quality_score += 2
        elif 0.1 <= metrics.payout_ratio <= 0.8:  # 10-80% range
            quality_score += 1
    
    if quality_score >= 6:
        capital_allocation_quality = "Excellent"
        insights.append("Excellent capital allocation with balanced investment priorities")
    elif quality_score >= 4:
        capital_allocation_quality = "Good"
        insights.append("Good capital allocation strategy")
    elif quality_score >= 2:
        capital_allocation_quality = "Fair"
        insights.append("Fair capital allocation with room for improvement")
    else:
        capital_allocation_quality = "Poor"
        warnings.append("Poor capital allocation strategy")
        recommendations.append("Review and optimize capital allocation priorities")
    
    # Growth Investment Level
    growth_investment_level = "Moderate"
    if metrics.capex_intensity and metrics.r_d_intensity:
        total_growth_investment = metrics.capex_intensity + metrics.r_d_intensity
        if total_growth_investment > 0.20:  # >20% of revenue
            growth_investment_level = "High"
            insights.append("High growth investment levels indicate aggressive expansion strategy")
        elif total_growth_investment > 0.10:  # >10% of revenue
            growth_investment_level = "Moderate"
            insights.append("Moderate growth investment levels")
        elif total_growth_investment > 0.05:  # >5% of revenue
            growth_investment_level = "Low"
            insights.append("Low growth investment levels")
        else:
            growth_investment_level = "Minimal"
            warnings.append("Minimal growth investment may limit future growth potential")
            recommendations.append("Consider increasing growth investments for long-term competitiveness")
    
    # Shareholder Return Focus
    shareholder_return_focus = "Moderate"
    if metrics.dividend_yield and metrics.payout_ratio:
        if metrics.dividend_yield > 0.04 and metrics.payout_ratio > 0.4:
            shareholder_return_focus = "High"
            insights.append("High focus on shareholder returns through dividends")
        elif metrics.dividend_yield > 0.02 or metrics.payout_ratio > 0.2:
            shareholder_return_focus = "Moderate"
            insights.append("Moderate focus on shareholder returns")
        else:
            shareholder_return_focus = "Low"
            insights.append("Low focus on shareholder returns")
    elif metrics.dividend_yield and metrics.dividend_yield > 0.01:
        shareholder_return_focus = "Moderate"
    else:
        shareholder_return_focus = "Minimal"
        warnings.append("Minimal shareholder return focus")
        recommendations.append("Consider increasing shareholder returns to improve investor appeal")
    
    # Investment Efficiency
    investment_efficiency = "Moderate"
    if metrics.reinvestment_rate:
        if 0.3 <= metrics.reinvestment_rate <= 0.7:  # 30-70% range
            investment_efficiency = "Efficient"
            insights.append("Efficient reinvestment rate indicates good capital utilization")
        elif 0.2 <= metrics.reinvestment_rate <= 0.8:  # 20-80% range
            investment_efficiency = "Moderate"
            insights.append("Moderate investment efficiency")
        else:
            investment_efficiency = "Inefficient"
            warnings.append("Inefficient reinvestment rate")
            recommendations.append("Optimize reinvestment rate for better capital efficiency")
    
    # Sector-specific insights
    sector = company_info.get('sector', '').lower()
    if 'technology' in sector or 'software' in sector:
        if metrics.r_d_intensity and metrics.r_d_intensity > 0.05:
            insights.append("High R&D investment typical for technology sector")
        else:
            warnings.append("Low R&D investment unusual for technology sector")
            recommendations.append("Increase R&D investment to maintain technological competitiveness")
    
    if 'manufacturing' in sector or 'industrial' in sector:
        if metrics.capex_intensity and metrics.capex_intensity > 0.08:
            insights.append("High capex investment expected for manufacturing sector")
        else:
            warnings.append("Low capex investment may indicate underinvestment")
            recommendations.append("Consider increasing capital expenditure for manufacturing efficiency")
    
    if 'utilities' in sector or 'infrastructure' in sector:
        if metrics.capex_intensity and metrics.capex_intensity > 0.10:
            insights.append("High capex investment typical for infrastructure sector")
        else:
            warnings.append("Low capex investment unusual for infrastructure sector")
    
    # Generate plain language explanations
    if investment_strategy == "Growth-focused":
        insights.append("The company is investing heavily in growth opportunities, which may lead to higher future returns but lower current dividends.")
    elif investment_strategy == "Dividend-focused":
        insights.append("The company prioritizes returning cash to shareholders through dividends, providing steady income but potentially limiting growth.")
    elif investment_strategy == "Balanced":
        insights.append("The company maintains a balanced approach, investing in growth while also returning cash to shareholders.")
    else:
        insights.append("The company takes a conservative approach to investments, focusing on stability over aggressive growth.")
    
    return InvestmentInsights(
        investment_strategy=investment_strategy,
        capital_allocation_quality=capital_allocation_quality,
        growth_investment_level=growth_investment_level,
        shareholder_return_focus=shareholder_return_focus,
        investment_efficiency=investment_efficiency,
        insights=insights,
        warnings=warnings,
        recommendations=recommendations
    )


def generate_investment_summary(metrics: InvestmentMetrics, insights: InvestmentInsights) -> Dict[str, Any]:
    """
    Generate a comprehensive investment summary
    
    Args:
        metrics: InvestmentMetrics object
        insights: InvestmentInsights object
    
    Returns:
        Dictionary with summary information
    """
    return {
        "metrics": {
            "capital_expenditure": metrics.capital_expenditure,
            "research_development": metrics.research_development,
            "dividends_paid": metrics.dividends_paid,
            "capex_intensity": metrics.capex_intensity,
            "r_d_intensity": metrics.r_d_intensity,
            "dividend_yield": metrics.dividend_yield,
            "payout_ratio": metrics.payout_ratio,
            "reinvestment_rate": metrics.reinvestment_rate
        },
        "assessment": {
            "investment_strategy": insights.investment_strategy,
            "capital_allocation_quality": insights.capital_allocation_quality,
            "growth_investment_level": insights.growth_investment_level,
            "shareholder_return_focus": insights.shareholder_return_focus,
            "investment_efficiency": insights.investment_efficiency
        },
        "insights": insights.insights,
        "warnings": insights.warnings,
        "recommendations": insights.recommendations,
        "analysis_date": datetime.now().isoformat()
    }
