from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
import pandas as pd

from src.signals.rules import SignalOutput
from src.signals.fii_analysis import FIIAnalysisResult
from src.signals.business_analysis import BusinessAnalysisResult


@dataclass
class ComprehensiveSignal:
    symbol: str
    basic_signal: SignalOutput
    fii_analysis: FIIAnalysisResult
    business_analysis: BusinessAnalysisResult
    final_decision: str  # BUY / HOLD / SELL
    confidence: float  # 0-1 scale
    reasoning: List[str]
    risk_level: str  # LOW / MEDIUM / HIGH
    score: float  # Overall score 0-100


def calculate_decision_score(
    basic_signal: SignalOutput,
    fii_analysis: FIIAnalysisResult,
    business_analysis: BusinessAnalysisResult
) -> tuple[float, List[str], str]:
    """
    Calculate comprehensive decision score and reasoning.
    
    Returns:
        (score, reasoning, risk_level)
    """
    score = 0
    reasoning = []
    risk_factors = 0
    
    # Basic valuation signal (40% weight)
    if basic_signal.label == "BUY":
        score += 40
        reasoning.append("Stock appears undervalued based on intrinsic value")
    elif basic_signal.label == "SELL":
        score += 0
        reasoning.append("Stock appears overvalued based on intrinsic value")
        risk_factors += 1
    else:
        score += 20
        reasoning.append("Stock appears fairly valued")
    
    # FII analysis (30% weight)
    if fii_analysis.category == "FII +ve" and fii_analysis.arrow == "↑":
        score += 30
        reasoning.append("Strong FII support with increasing trend")
    elif fii_analysis.category == "FII +ve" and fii_analysis.arrow == "↓":
        score += 15
        reasoning.append("FII support but decreasing trend")
        risk_factors += 1
    elif fii_analysis.category == "FII -ve" and fii_analysis.arrow == "↑":
        score += 20
        reasoning.append("Limited FII support but improving trend")
    elif fii_analysis.category == "FII -ve" and fii_analysis.arrow == "↓":
        score += 5
        reasoning.append("Limited FII support with decreasing trend")
        risk_factors += 1
    else:
        score += 10
        reasoning.append("FII data inconclusive")
    
    # Business analysis (30% weight)
    business_score = business_analysis.overall_score
    if business_score >= 80:
        score += 30
        reasoning.append("Excellent business fundamentals")
    elif business_score >= 60:
        score += 20
        reasoning.append("Good business fundamentals")
    elif business_score >= 40:
        score += 10
        reasoning.append("Moderate business fundamentals")
        risk_factors += 1
    else:
        score += 0
        reasoning.append("Weak business fundamentals")
        risk_factors += 2
    
    # Risk assessment
    if risk_factors == 0:
        risk_level = "LOW"
    elif risk_factors <= 2:
        risk_level = "MEDIUM"
    else:
        risk_level = "HIGH"
    
    # Adjust score based on confidence levels
    fii_confidence = fii_analysis.confidence
    if fii_confidence < 0.5:
        score *= 0.9  # Reduce score if FII data is unreliable
        reasoning.append("FII data reliability concerns")
    
    return min(100, max(0, score)), reasoning, risk_level


def determine_final_decision(score: float, risk_level: str) -> str:
    """
    Determine final BUY/HOLD/SELL decision based on score and risk.
    """
    if risk_level == "HIGH":
        return "HOLD"  # Don't buy high-risk stocks regardless of score
    
    if score >= 70:
        return "BUY"
    elif score >= 40:
        return "HOLD"
    else:
        return "SELL"


def create_comprehensive_signal(
    symbol: str,
    basic_signal: SignalOutput,
    fii_analysis: FIIAnalysisResult,
    business_analysis: BusinessAnalysisResult
) -> ComprehensiveSignal:
    """
    Create a comprehensive signal combining all analysis components.
    """
    score, reasoning, risk_level = calculate_decision_score(
        basic_signal, fii_analysis, business_analysis
    )
    
    final_decision = determine_final_decision(score, risk_level)
    
    # Calculate overall confidence
    confidence = (
        (1.0 if basic_signal.mispricing_pct is not None else 0.5) +
        fii_analysis.confidence +
        (business_analysis.overall_score / 100)
    ) / 3
    
    return ComprehensiveSignal(
        symbol=symbol,
        basic_signal=basic_signal,
        fii_analysis=fii_analysis,
        business_analysis=business_analysis,
        final_decision=final_decision,
        confidence=confidence,
        reasoning=reasoning,
        risk_level=risk_level,
        score=score
    )


def create_decision_summary(signals: List[ComprehensiveSignal]) -> Dict[str, Any]:
    """
    Create a summary of multiple stock decisions.
    """
    if not signals:
        return {"error": "No signals to analyze"}
    
    # Count decisions
    decisions = [signal.final_decision for signal in signals]
    decision_counts = pd.Series(decisions).value_counts().to_dict()
    
    # Count risk levels
    risks = [signal.risk_level for signal in signals]
    risk_counts = pd.Series(risks).value_counts().to_dict()
    
    # Calculate average scores
    scores = [signal.score for signal in signals]
    avg_score = sum(scores) / len(scores)
    
    # Count high-confidence signals
    high_confidence = [s for s in signals if s.confidence > 0.7]
    
    # FII analysis summary
    fii_positive = [s for s in signals if s.fii_analysis.category == "FII +ve"]
    fii_negative = [s for s in signals if s.fii_analysis.category == "FII -ve"]
    
    # Business analysis summary
    strong_business = [s for s in signals if s.business_analysis.overall_score >= 70]
    weak_business = [s for s in signals if s.business_analysis.overall_score < 40]
    
    return {
        "total_stocks": len(signals),
        "decisions": decision_counts,
        "risk_distribution": risk_counts,
        "average_score": avg_score,
        "high_confidence_signals": len(high_confidence),
        "fii_positive_stocks": len(fii_positive),
        "fii_negative_stocks": len(fii_negative),
        "strong_business_stocks": len(strong_business),
        "weak_business_stocks": len(weak_business),
        "buy_recommendations": decision_counts.get("BUY", 0),
        "sell_recommendations": decision_counts.get("SELL", 0),
        "hold_recommendations": decision_counts.get("HOLD", 0)
    }
