from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


@dataclass
class FIIAnalysisResult:
    fii_percentage: Optional[float]
    trend: str  # "increasing", "decreasing", "stable"
    category: str  # "FII +ve", "FII -ve"
    arrow: str  # "↑", "↓"
    confidence: float  # 0-1 scale
    details: Dict[str, Any]


def calculate_trend(quarters_data: List[float], min_quarters: int = 2) -> str:
    """
    Calculate trend from quarterly FII data.
    Returns 'increasing', 'decreasing', or 'stable'
    """
    if len(quarters_data) < min_quarters:
        return "stable"
    
    # Calculate slope using linear regression
    x = np.arange(len(quarters_data))
    y = np.array(quarters_data)
    
    # Remove NaN values
    mask = ~np.isnan(y)
    if np.sum(mask) < min_quarters:
        return "stable"
    
    x_clean = x[mask]
    y_clean = y[mask]
    
    if len(x_clean) < 2:
        return "stable"
    
    # Simple linear regression
    slope = np.polyfit(x_clean, y_clean, 1)[0]
    
    # Define thresholds for trend determination
    if slope > 0.5:  # 0.5% increase per quarter
        return "increasing"
    elif slope < -0.5:  # 0.5% decrease per quarter
        return "decreasing"
    else:
        return "stable"


def analyze_fii_investment(fii_data: pd.DataFrame, threshold: float = 7.5) -> FIIAnalysisResult:
    """
    Analyze FII investment data and categorize according to rules.
    
    Args:
        fii_data: DataFrame with columns ['date', 'fii_percentage']
        threshold: FII percentage threshold (default 7.5%)
    
    Returns:
        FIIAnalysisResult with analysis
    """
    if fii_data is None or fii_data.empty:
        return FIIAnalysisResult(
            fii_percentage=None,
            trend="stable",
            category="Unknown",
            arrow="?",
            confidence=0.0,
            details={"error": "No FII data available"}
        )
    
    # Get latest FII percentage
    latest_fii = fii_data['fii_percentage'].iloc[-1] if 'fii_percentage' in fii_data.columns else None
    
    if latest_fii is None or np.isnan(latest_fii):
        return FIIAnalysisResult(
            fii_percentage=None,
            trend="stable",
            category="Unknown",
            arrow="?",
            confidence=0.0,
            details={"error": "Invalid FII data"}
        )
    
    # Calculate trend from recent quarters
    quarters_data = fii_data['fii_percentage'].dropna().tolist()
    trend = calculate_trend(quarters_data)
    
    # Determine category and arrow based on rules
    if latest_fii > threshold:
        if trend == "increasing":
            category = "FII +ve"
            arrow = "↑"
            confidence = 0.8
        elif trend == "decreasing":
            category = "FII +ve"
            arrow = "↓"
            confidence = 0.7
        else:
            category = "FII +ve"
            arrow = "→"
            confidence = 0.6
    else:
        if trend == "increasing":
            category = "FII -ve"
            arrow = "↑"
            confidence = 0.8
        elif trend == "decreasing":
            category = "FII -ve"
            arrow = "↓"
            confidence = 0.7
        else:
            category = "FII -ve"
            arrow = "→"
            confidence = 0.6
    
    # Calculate additional metrics
    fii_volatility = fii_data['fii_percentage'].std() if len(fii_data) > 1 else 0
    quarters_analyzed = len(quarters_data)
    
    details = {
        "latest_fii": latest_fii,
        "threshold": threshold,
        "trend": trend,
        "quarters_analyzed": quarters_analyzed,
        "volatility": fii_volatility,
        "data_points": len(fii_data)
    }
    
    return FIIAnalysisResult(
        fii_percentage=latest_fii,
        trend=trend,
        category=category,
        arrow=arrow,
        confidence=confidence,
        details=details
    )


def get_fii_insights(fii_results: List[FIIAnalysisResult]) -> Dict[str, Any]:
    """
    Generate insights from multiple FII analysis results.
    
    Args:
        fii_results: List of FIIAnalysisResult objects
    
    Returns:
        Dictionary with aggregated insights
    """
    if not fii_results:
        return {"error": "No FII data to analyze"}
    
    # Count categories
    categories = [result.category for result in fii_results if result.category != "Unknown"]
    category_counts = pd.Series(categories).value_counts().to_dict()
    
    # Count trends
    trends = [result.trend for result in fii_results if result.trend != "stable"]
    trend_counts = pd.Series(trends).value_counts().to_dict()
    
    # Calculate average confidence
    confidences = [result.confidence for result in fii_results if result.confidence > 0]
    avg_confidence = np.mean(confidences) if confidences else 0
    
    # Find high confidence signals
    high_confidence = [result for result in fii_results if result.confidence > 0.7]
    
    return {
        "total_stocks": len(fii_results),
        "category_distribution": category_counts,
        "trend_distribution": trend_counts,
        "average_confidence": avg_confidence,
        "high_confidence_signals": len(high_confidence),
        "fii_positive_count": category_counts.get("FII +ve", 0),
        "fii_negative_count": category_counts.get("FII -ve", 0),
        "increasing_trend_count": trend_counts.get("increasing", 0),
        "decreasing_trend_count": trend_counts.get("decreasing", 0)
    }
