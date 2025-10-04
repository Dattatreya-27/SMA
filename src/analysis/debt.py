"""
Debt Analysis Module
Comprehensive analysis of company debt structure and financial health
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime


@dataclass
class DebtMetrics:
    """Debt-related financial metrics"""
    total_debt: Optional[float]
    debt_to_equity: Optional[float]
    debt_to_assets: Optional[float]
    interest_coverage: Optional[float]
    debt_service_coverage: Optional[float]
    current_ratio: Optional[float]
    quick_ratio: Optional[float]
    cash_to_debt: Optional[float]
    net_debt: Optional[float]
    debt_maturity_profile: Optional[Dict[str, float]]


@dataclass
class DebtInsights:
    """Debt analysis insights"""
    debt_level: str  # "Low", "Moderate", "High", "Very High"
    debt_sustainability: str  # "Sustainable", "Manageable", "Concerning", "Critical"
    liquidity_position: str  # "Strong", "Adequate", "Weak", "Critical"
    credit_rating_estimate: str  # "AAA", "AA", "A", "BBB", "BB", "B", "CCC", "D"
    debt_service_capacity: str  # "Strong", "Adequate", "Weak", "Critical"
    insights: List[str]
    warnings: List[str]
    recommendations: List[str]


def calculate_debt_metrics(company_info: Dict[str, Any]) -> DebtMetrics:
    """
    Calculate comprehensive debt metrics
    
    Args:
        company_info: Company financial data
    
    Returns:
        DebtMetrics object with calculated metrics
    """
    # Extract debt-related data
    total_debt = company_info.get('totalDebt')
    total_assets = company_info.get('totalAssets')
    total_equity = company_info.get('totalStockholderEquity')
    current_assets = company_info.get('totalCurrentAssets')
    current_liabilities = company_info.get('totalCurrentLiabilities')
    cash_and_equivalents = company_info.get('totalCash')
    ebit = company_info.get('ebit')
    interest_expense = company_info.get('interestExpense')
    
    # Calculate debt ratios
    debt_to_equity = company_info.get('debtToEquity')
    debt_to_assets = None
    if total_debt and total_assets and total_assets > 0:
        debt_to_assets = total_debt / total_assets
    
    # Interest coverage ratio
    interest_coverage = None
    if ebit and interest_expense and interest_expense > 0:
        interest_coverage = ebit / interest_expense
    
    # Debt service coverage (simplified - would need more detailed data)
    debt_service_coverage = None
    if interest_coverage:
        # Assume principal payments are 20% of interest expense
        debt_service_coverage = ebit / (interest_expense * 1.2)
    
    # Liquidity ratios
    current_ratio = company_info.get('currentRatio')
    quick_ratio = company_info.get('quickRatio')
    
    # Cash to debt ratio
    cash_to_debt = None
    if cash_and_equivalents and total_debt and total_debt > 0:
        cash_to_debt = cash_and_equivalents / total_debt
    
    # Net debt
    net_debt = None
    if total_debt and cash_and_equivalents:
        net_debt = total_debt - cash_and_equivalents
    
    # Debt maturity profile (simplified - would need detailed debt schedule)
    debt_maturity_profile = None
    if total_debt:
        # Assume typical maturity profile: 30% short-term, 70% long-term
        debt_maturity_profile = {
            "short_term": total_debt * 0.3,
            "long_term": total_debt * 0.7
        }
    
    return DebtMetrics(
        total_debt=total_debt,
        debt_to_equity=debt_to_equity,
        debt_to_assets=debt_to_assets,
        interest_coverage=interest_coverage,
        debt_service_coverage=debt_service_coverage,
        current_ratio=current_ratio,
        quick_ratio=quick_ratio,
        cash_to_debt=cash_to_debt,
        net_debt=net_debt,
        debt_maturity_profile=debt_maturity_profile
    )


def analyze_debt_structure(metrics: DebtMetrics, company_info: Dict[str, Any]) -> DebtInsights:
    """
    Analyze debt structure and generate insights
    
    Args:
        metrics: DebtMetrics object
        company_info: Company financial data
    
    Returns:
        DebtInsights with analysis and recommendations
    """
    insights = []
    warnings = []
    recommendations = []
    
    # Debt Level Assessment
    debt_level = "Moderate"
    if metrics.debt_to_equity is not None:
        if metrics.debt_to_equity < 0.3:
            debt_level = "Low"
            insights.append("Low debt-to-equity ratio indicates conservative capital structure")
        elif metrics.debt_to_equity < 0.6:
            debt_level = "Moderate"
            insights.append("Moderate debt levels with balanced capital structure")
        elif metrics.debt_to_equity < 1.0:
            debt_level = "High"
            warnings.append("High debt-to-equity ratio increases financial risk")
            recommendations.append("Consider reducing debt levels or improving equity base")
        else:
            debt_level = "Very High"
            warnings.append("Very high debt-to-equity ratio - significant financial risk")
            recommendations.append("Urgent need to reduce debt or raise equity")
    
    # Debt Sustainability Assessment
    debt_sustainability = "Manageable"
    if metrics.interest_coverage is not None:
        if metrics.interest_coverage > 5.0:
            debt_sustainability = "Sustainable"
            insights.append("Strong interest coverage indicates sustainable debt levels")
        elif metrics.interest_coverage > 2.5:
            debt_sustainability = "Manageable"
            insights.append("Adequate interest coverage for current debt levels")
        elif metrics.interest_coverage > 1.0:
            debt_sustainability = "Concerning"
            warnings.append("Low interest coverage - debt service concerns")
            recommendations.append("Improve profitability or reduce debt to strengthen coverage")
        else:
            debt_sustainability = "Critical"
            warnings.append("Critical interest coverage - high default risk")
            recommendations.append("Immediate debt restructuring or equity infusion needed")
    
    # Liquidity Position Assessment
    liquidity_position = "Adequate"
    if metrics.current_ratio is not None:
        if metrics.current_ratio > 2.0:
            liquidity_position = "Strong"
            insights.append("Strong current ratio indicates excellent liquidity position")
        elif metrics.current_ratio > 1.2:
            liquidity_position = "Adequate"
            insights.append("Adequate current ratio for normal operations")
        elif metrics.current_ratio > 1.0:
            liquidity_position = "Weak"
            warnings.append("Low current ratio indicates liquidity concerns")
            recommendations.append("Improve working capital management and cash generation")
        else:
            liquidity_position = "Critical"
            warnings.append("Critical current ratio - immediate liquidity crisis risk")
            recommendations.append("Urgent need to improve liquidity through cash generation or financing")
    
    # Credit Rating Estimate
    credit_rating_estimate = "BBB"
    score = 0
    
    # Interest coverage scoring
    if metrics.interest_coverage:
        if metrics.interest_coverage > 5.0:
            score += 3
        elif metrics.interest_coverage > 2.5:
            score += 2
        elif metrics.interest_coverage > 1.0:
            score += 1
        else:
            score -= 2
    
    # Debt-to-equity scoring
    if metrics.debt_to_equity is not None:
        if metrics.debt_to_equity < 0.3:
            score += 2
        elif metrics.debt_to_equity < 0.6:
            score += 1
        elif metrics.debt_to_equity > 1.0:
            score -= 2
        else:
            score -= 1
    
    # Current ratio scoring
    if metrics.current_ratio:
        if metrics.current_ratio > 2.0:
            score += 2
        elif metrics.current_ratio > 1.2:
            score += 1
        elif metrics.current_ratio < 1.0:
            score -= 2
        else:
            score -= 1
    
    # Cash to debt scoring
    if metrics.cash_to_debt:
        if metrics.cash_to_debt > 0.5:
            score += 2
        elif metrics.cash_to_debt > 0.2:
            score += 1
        elif metrics.cash_to_debt < 0.1:
            score -= 1
    
    # Convert score to credit rating
    if score >= 6:
        credit_rating_estimate = "AAA"
    elif score >= 4:
        credit_rating_estimate = "AA"
    elif score >= 2:
        credit_rating_estimate = "A"
    elif score >= 0:
        credit_rating_estimate = "BBB"
    elif score >= -2:
        credit_rating_estimate = "BB"
    elif score >= -4:
        credit_rating_estimate = "B"
    elif score >= -6:
        credit_rating_estimate = "CCC"
    else:
        credit_rating_estimate = "D"
    
    # Debt Service Capacity
    debt_service_capacity = "Adequate"
    if metrics.debt_service_coverage is not None:
        if metrics.debt_service_coverage > 3.0:
            debt_service_capacity = "Strong"
            insights.append("Strong debt service capacity with comfortable coverage")
        elif metrics.debt_service_coverage > 1.5:
            debt_service_capacity = "Adequate"
            insights.append("Adequate debt service capacity")
        elif metrics.debt_service_coverage > 1.0:
            debt_service_capacity = "Weak"
            warnings.append("Weak debt service capacity - monitor closely")
            recommendations.append("Improve cash generation to strengthen debt service capacity")
        else:
            debt_service_capacity = "Critical"
            warnings.append("Critical debt service capacity - high default risk")
            recommendations.append("Immediate action needed to improve debt service capacity")
    
    # Sector-specific insights
    sector = company_info.get('sector', '').lower()
    if 'banking' in sector or 'financial' in sector:
        if metrics.debt_to_equity and metrics.debt_to_equity > 5.0:
            insights.append("High leverage typical for financial institutions")
        else:
            warnings.append("Low leverage unusual for financial sector")
    
    if 'utilities' in sector or 'infrastructure' in sector:
        if metrics.debt_to_equity and metrics.debt_to_equity > 1.0:
            insights.append("High leverage common for capital-intensive utilities")
        else:
            warnings.append("Low leverage may indicate underinvestment in infrastructure")
    
    if 'technology' in sector or 'software' in sector:
        if metrics.debt_to_equity and metrics.debt_to_equity < 0.3:
            insights.append("Low leverage typical for technology companies")
        else:
            warnings.append("High leverage unusual for technology sector")
    
    # Generate plain language explanations
    if debt_level == "Low":
        insights.append("The company maintains a conservative debt structure, which provides financial flexibility and reduces risk.")
    elif debt_level == "Moderate":
        insights.append("The company has a balanced approach to debt, using leverage appropriately while maintaining financial stability.")
    elif debt_level == "High":
        insights.append("The company carries significant debt, which increases financial risk but may be appropriate for growth or capital-intensive operations.")
    else:
        insights.append("The company has very high debt levels that pose significant financial risks and require careful monitoring.")
    
    return DebtInsights(
        debt_level=debt_level,
        debt_sustainability=debt_sustainability,
        liquidity_position=liquidity_position,
        credit_rating_estimate=credit_rating_estimate,
        debt_service_capacity=debt_service_capacity,
        insights=insights,
        warnings=warnings,
        recommendations=recommendations
    )


def generate_debt_summary(metrics: DebtMetrics, insights: DebtInsights) -> Dict[str, Any]:
    """
    Generate a comprehensive debt summary
    
    Args:
        metrics: DebtMetrics object
        insights: DebtInsights object
    
    Returns:
        Dictionary with summary information
    """
    return {
        "metrics": {
            "total_debt": metrics.total_debt,
            "debt_to_equity": metrics.debt_to_equity,
            "debt_to_assets": metrics.debt_to_assets,
            "interest_coverage": metrics.interest_coverage,
            "debt_service_coverage": metrics.debt_service_coverage,
            "current_ratio": metrics.current_ratio,
            "quick_ratio": metrics.quick_ratio,
            "cash_to_debt": metrics.cash_to_debt,
            "net_debt": metrics.net_debt
        },
        "assessment": {
            "debt_level": insights.debt_level,
            "debt_sustainability": insights.debt_sustainability,
            "liquidity_position": insights.liquidity_position,
            "credit_rating_estimate": insights.credit_rating_estimate,
            "debt_service_capacity": insights.debt_service_capacity
        },
        "insights": insights.insights,
        "warnings": insights.warnings,
        "recommendations": insights.recommendations,
        "analysis_date": datetime.now().isoformat()
    }
