from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime


@dataclass
class BusinessSegment:
    name: str
    revenue_percentage: float
    description: str
    growth_rate: Optional[float] = None
    profitability: Optional[float] = None


@dataclass
class FinancialStrengthMetrics:
    debt_to_equity: Optional[float]
    current_ratio: Optional[float]
    quick_ratio: Optional[float]
    interest_coverage: Optional[float]
    roe: Optional[float]  # Return on Equity
    roa: Optional[float]  # Return on Assets
    operating_margin: Optional[float]
    net_margin: Optional[float]
    free_cash_flow: Optional[float]
    cash_flow_growth: Optional[float]


@dataclass
class BusinessAnalysisResult:
    business_segments: List[BusinessSegment]
    financial_strength: FinancialStrengthMetrics
    overall_score: float  # 0-100 scale
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]
    details: Dict[str, Any]


def analyze_business_segments(company_info: Dict[str, Any]) -> List[BusinessSegment]:
    """
    Analyze business segments from company information.
    This is a simplified version - in practice, you'd need more detailed data.
    """
    segments = []
    
    # Try to extract business segments from available data
    # This is a placeholder - real implementation would need more detailed data
    if 'sector' in company_info and 'industry' in company_info:
        # Create a basic segment from sector/industry info
        sector = company_info.get('sector', 'Unknown')
        industry = company_info.get('industry', 'Unknown')
        
        segments.append(BusinessSegment(
            name=f"{sector} - {industry}",
            revenue_percentage=100.0,  # Assume single segment if no breakdown
            description=f"Primary business in {sector} sector, {industry} industry",
            growth_rate=None,
            profitability=None
        ))
    
    # If we have more detailed segment data, we would parse it here
    # For now, return the basic segment
    
    return segments


def calculate_financial_strength(company_info: Dict[str, Any]) -> FinancialStrengthMetrics:
    """
    Calculate financial strength metrics from company information.
    """
    # Extract financial metrics from company info
    # These would typically come from financial statements
    
    debt_to_equity = company_info.get('debtToEquity')
    current_ratio = company_info.get('currentRatio')
    quick_ratio = company_info.get('quickRatio')
    interest_coverage = company_info.get('interestCoverage')
    roe = company_info.get('returnOnEquity')
    roa = company_info.get('returnOnAssets')
    operating_margin = company_info.get('operatingMargins')
    net_margin = company_info.get('profitMargins')
    free_cash_flow = company_info.get('freeCashflow')
    
    # Calculate cash flow growth (simplified)
    cash_flow_growth = None
    if free_cash_flow and 'previousFreeCashflow' in company_info:
        prev_fcf = company_info.get('previousFreeCashflow')
        if prev_fcf and prev_fcf != 0:
            cash_flow_growth = ((free_cash_flow - prev_fcf) / abs(prev_fcf)) * 100
    
    return FinancialStrengthMetrics(
        debt_to_equity=debt_to_equity,
        current_ratio=current_ratio,
        quick_ratio=quick_ratio,
        interest_coverage=interest_coverage,
        roe=roe,
        roa=roa,
        operating_margin=operating_margin,
        net_margin=net_margin,
        free_cash_flow=free_cash_flow,
        cash_flow_growth=cash_flow_growth
    )


def calculate_financial_score(metrics: FinancialStrengthMetrics) -> float:
    """
    Calculate overall financial strength score (0-100).
    """
    score = 0
    max_score = 0
    
    # Debt to Equity (lower is better, optimal < 0.5)
    if metrics.debt_to_equity is not None:
        if metrics.debt_to_equity <= 0.3:
            score += 20
        elif metrics.debt_to_equity <= 0.5:
            score += 15
        elif metrics.debt_to_equity <= 1.0:
            score += 10
        elif metrics.debt_to_equity <= 2.0:
            score += 5
        max_score += 20
    
    # Current Ratio (1.5-3.0 is optimal)
    if metrics.current_ratio is not None:
        if 1.5 <= metrics.current_ratio <= 3.0:
            score += 15
        elif 1.0 <= metrics.current_ratio < 1.5 or 3.0 < metrics.current_ratio <= 4.0:
            score += 10
        elif 0.5 <= metrics.current_ratio < 1.0 or 4.0 < metrics.current_ratio <= 6.0:
            score += 5
        max_score += 15
    
    # ROE (higher is better, >15% is good)
    if metrics.roe is not None:
        if metrics.roe >= 20:
            score += 15
        elif metrics.roe >= 15:
            score += 12
        elif metrics.roe >= 10:
            score += 8
        elif metrics.roe >= 5:
            score += 4
        max_score += 15
    
    # Operating Margin (higher is better, >10% is good)
    if metrics.operating_margin is not None:
        if metrics.operating_margin >= 20:
            score += 15
        elif metrics.operating_margin >= 15:
            score += 12
        elif metrics.operating_margin >= 10:
            score += 8
        elif metrics.operating_margin >= 5:
            score += 4
        max_score += 15
    
    # Interest Coverage (higher is better, >5 is good)
    if metrics.interest_coverage is not None:
        if metrics.interest_coverage >= 10:
            score += 15
        elif metrics.interest_coverage >= 5:
            score += 12
        elif metrics.interest_coverage >= 3:
            score += 8
        elif metrics.interest_coverage >= 1:
            score += 4
        max_score += 15
    
    # Free Cash Flow (positive is good)
    if metrics.free_cash_flow is not None:
        if metrics.free_cash_flow > 0:
            score += 10
        max_score += 10
    
    # Cash Flow Growth (positive growth is good)
    if metrics.cash_flow_growth is not None:
        if metrics.cash_flow_growth > 10:
            score += 10
        elif metrics.cash_flow_growth > 0:
            score += 5
        max_score += 10
    
    return (score / max_score * 100) if max_score > 0 else 0


def generate_insights(segments: List[BusinessSegment], metrics: FinancialStrengthMetrics, score: float) -> tuple[List[str], List[str], List[str]]:
    """
    Generate strengths, weaknesses, and recommendations.
    """
    strengths = []
    weaknesses = []
    recommendations = []
    
    # Analyze business segments
    if len(segments) == 1:
        strengths.append("Focused business model with clear market positioning")
    elif len(segments) > 3:
        strengths.append("Diversified business portfolio reducing single-segment risk")
    else:
        strengths.append("Balanced business portfolio")
    
    # Analyze financial metrics
    if metrics.debt_to_equity is not None and metrics.debt_to_equity < 0.5:
        strengths.append("Low debt-to-equity ratio indicating strong financial position")
    elif metrics.debt_to_equity is not None and metrics.debt_to_equity > 2.0:
        weaknesses.append("High debt-to-equity ratio indicating financial risk")
        recommendations.append("Consider reducing debt levels or improving equity base")
    
    if metrics.current_ratio is not None and 1.5 <= metrics.current_ratio <= 3.0:
        strengths.append("Healthy current ratio indicating good liquidity")
    elif metrics.current_ratio is not None and metrics.current_ratio < 1.0:
        weaknesses.append("Low current ratio indicating potential liquidity issues")
        recommendations.append("Improve working capital management")
    
    if metrics.roe is not None and metrics.roe > 15:
        strengths.append("Strong return on equity indicating efficient capital utilization")
    elif metrics.roe is not None and metrics.roe < 5:
        weaknesses.append("Low return on equity indicating inefficient capital utilization")
        recommendations.append("Review capital allocation and operational efficiency")
    
    if metrics.operating_margin is not None and metrics.operating_margin > 15:
        strengths.append("Strong operating margins indicating operational efficiency")
    elif metrics.operating_margin is not None and metrics.operating_margin < 5:
        weaknesses.append("Low operating margins indicating operational challenges")
        recommendations.append("Focus on cost optimization and operational efficiency")
    
    if metrics.free_cash_flow is not None and metrics.free_cash_flow > 0:
        strengths.append("Positive free cash flow indicating financial health")
    elif metrics.free_cash_flow is not None and metrics.free_cash_flow < 0:
        weaknesses.append("Negative free cash flow indicating cash generation challenges")
        recommendations.append("Improve cash flow generation and working capital management")
    
    # Overall score insights
    if score >= 80:
        strengths.append("Excellent overall financial strength")
    elif score >= 60:
        strengths.append("Good financial strength with room for improvement")
    elif score >= 40:
        weaknesses.append("Moderate financial strength requiring attention")
        recommendations.append("Focus on improving key financial metrics")
    else:
        weaknesses.append("Weak financial strength requiring immediate attention")
        recommendations.append("Comprehensive financial restructuring may be needed")
    
    return strengths, weaknesses, recommendations


def analyze_business(company_info: Dict[str, Any]) -> BusinessAnalysisResult:
    """
    Perform comprehensive business analysis.
    
    Args:
        company_info: Dictionary containing company financial and business data
    
    Returns:
        BusinessAnalysisResult with complete analysis
    """
    # Analyze business segments
    segments = analyze_business_segments(company_info)
    
    # Calculate financial strength
    financial_metrics = calculate_financial_strength(company_info)
    
    # Calculate overall score
    score = calculate_financial_score(financial_metrics)
    
    # Generate insights
    strengths, weaknesses, recommendations = generate_insights(segments, financial_metrics, score)
    
    # Prepare details
    details = {
        "analysis_date": datetime.now().isoformat(),
        "metrics_available": sum(1 for v in financial_metrics.__dict__.values() if v is not None),
        "total_metrics": len(financial_metrics.__dict__),
        "segments_count": len(segments)
    }
    
    return BusinessAnalysisResult(
        business_segments=segments,
        financial_strength=financial_metrics,
        overall_score=score,
        strengths=strengths,
        weaknesses=weaknesses,
        recommendations=recommendations,
        details=details
    )
