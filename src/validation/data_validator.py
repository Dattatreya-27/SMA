"""
Data Validation Module
Comprehensive data validation and quality assessment for Indian stock market data
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Dict, List, Any, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import time


@dataclass
class DataQualityMetrics:
    """Data quality assessment metrics"""
    completeness_score: float  # 0-100
    freshness_score: float     # 0-100
    consistency_score: float   # 0-100
    accuracy_score: float     # 0-100
    overall_score: float      # 0-100
    warnings: List[str]
    recommendations: List[str]


@dataclass
class ValidationResult:
    """Result of data validation"""
    value: Optional[float]
    confidence: float  # 0-1
    sources: List[str]
    warnings: List[str]
    last_updated: Optional[datetime]


class DataValidator:
    """Comprehensive data validation system"""
    
    def __init__(self):
        self.validation_history = {}
        self.source_reliability = {
            'yfinance': 0.8,
            'nse': 0.95,
            'bse': 0.95,
            'moneycontrol': 0.85,
            'screener': 0.9
        }
    
    def validate_price_data(self, symbol: str) -> ValidationResult:
        """
        Validate price data across multiple sources
        """
        sources_data = {}
        
        # Try yfinance first (current primary source)
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d")
            if not hist.empty:
                price = float(hist['Close'].iloc[-1])
                sources_data['yfinance'] = price
        except Exception as e:
            pass
        
        # Try NSE API (if available)
        try:
            nse_price = self._get_nse_price(symbol)
            if nse_price:
                sources_data['nse'] = nse_price
        except Exception as e:
            pass
        
        # Try BSE API (if available)
        try:
            bse_price = self._get_bse_price(symbol)
            if bse_price:
                sources_data['bse'] = bse_price
        except Exception as e:
            pass
        
        return self._cross_validate_values(sources_data, 'price')
    
    def validate_financial_metric(self, symbol: str, metric: str, value: Optional[float]) -> ValidationResult:
        """
        Validate a specific financial metric
        """
        if value is None:
            return ValidationResult(
                value=None,
                confidence=0.0,
                sources=[],
                warnings=[f"No {metric} data available"],
                last_updated=None
            )
        
        # Check for reasonable ranges
        warnings = []
        confidence = 0.7  # Base confidence for yfinance data
        
        if metric == 'trailingEps':
            if value < 0:
                warnings.append("Negative EPS - verify with official sources")
                confidence -= 0.2
            elif value > 1000:  # Unrealistic EPS
                warnings.append("Unusually high EPS - verify with official sources")
                confidence -= 0.2
        
        elif metric == 'debtToEquity':
            if value > 5:  # Very high debt
                warnings.append("Very high debt-to-equity ratio")
                confidence -= 0.1
            elif value < 0:
                warnings.append("Negative debt-to-equity ratio - verify data")
                confidence -= 0.3
        
        elif metric == 'currentRatio':
            if value > 10:  # Unusually high
                warnings.append("Unusually high current ratio")
                confidence -= 0.1
            elif value < 0:
                warnings.append("Negative current ratio - verify data")
                confidence -= 0.3
        
        elif metric == 'freeCashflow':
            # Check against market cap for reasonableness
            try:
                import yfinance as yf
                ticker = yf.Ticker(symbol)
                market_cap = ticker.info.get('marketCap')
                if market_cap and abs(value) > market_cap * 0.5:
                    warnings.append("Free cash flow unusually high relative to market cap")
                    confidence -= 0.1
            except:
                pass
        
        return ValidationResult(
            value=value,
            confidence=max(0.1, confidence),
            sources=['yfinance'],
            warnings=warnings,
            last_updated=datetime.now()
        )
    
    def calculate_data_quality_score(self, symbol: str, company_info: Dict[str, Any]) -> DataQualityMetrics:
        """
        Calculate comprehensive data quality score
        """
        warnings = []
        recommendations = []
        
        # Completeness Score (0-100)
        completeness_score = self._calculate_completeness_score(company_info)
        
        # Freshness Score (0-100)
        freshness_score = self._calculate_freshness_score(symbol)
        
        # Consistency Score (0-100)
        consistency_score = self._calculate_consistency_score(company_info)
        
        # Accuracy Score (0-100)
        accuracy_score = self._calculate_accuracy_score(company_info)
        
        # Overall Score
        overall_score = (completeness_score + freshness_score + consistency_score + accuracy_score) / 4
        
        # Generate warnings and recommendations
        if completeness_score < 70:
            warnings.append("Incomplete financial data")
            recommendations.append("Consider integrating additional data sources")
        
        if freshness_score < 80:
            warnings.append("Data may be outdated")
            recommendations.append("Implement real-time data updates")
        
        if consistency_score < 75:
            warnings.append("Data consistency issues detected")
            recommendations.append("Cross-validate with official sources")
        
        if accuracy_score < 80:
            warnings.append("Data accuracy concerns")
            recommendations.append("Verify critical metrics with multiple sources")
        
        return DataQualityMetrics(
            completeness_score=completeness_score,
            freshness_score=freshness_score,
            consistency_score=consistency_score,
            accuracy_score=accuracy_score,
            overall_score=overall_score,
            warnings=warnings,
            recommendations=recommendations
        )
    
    def _calculate_completeness_score(self, company_info: Dict[str, Any]) -> float:
        """Calculate data completeness score"""
        critical_fields = [
            'trailingEps', 'marketCap', 'debtToEquity', 'currentRatio',
            'returnOnEquity', 'operatingMargins', 'profitMargins', 'freeCashflow'
        ]
        
        available_fields = sum(1 for field in critical_fields if company_info.get(field) is not None)
        return (available_fields / len(critical_fields)) * 100
    
    def _calculate_freshness_score(self, symbol: str) -> float:
        """Calculate data freshness score"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d")
            
            if not hist.empty:
                last_update = hist.index[-1].date()
                days_old = (datetime.now().date() - last_update).days
                
                if days_old == 0:
                    return 100
                elif days_old <= 1:
                    return 95
                elif days_old <= 3:
                    return 85
                elif days_old <= 7:
                    return 70
                else:
                    return 50
        except:
            return 60  # Default score if can't determine freshness
    
    def _calculate_consistency_score(self, company_info: Dict[str, Any]) -> float:
        """Calculate data consistency score"""
        score = 100
        
        # Check for logical consistency
        debt_to_equity = company_info.get('debtToEquity')
        current_ratio = company_info.get('currentRatio')
        
        if debt_to_equity and current_ratio:
            # High debt should correlate with lower current ratio
            if debt_to_equity > 2 and current_ratio > 3:
                score -= 20  # Inconsistent - high debt but high liquidity
        
        # Check P/E ratio reasonableness
        pe_ratio = company_info.get('trailingPE')
        if pe_ratio:
            if pe_ratio < 0:
                score -= 30  # Negative P/E
            elif pe_ratio > 100:
                score -= 20  # Unrealistically high P/E
        
        # Check ROE reasonableness
        roe = company_info.get('returnOnEquity')
        if roe:
            if roe > 1:  # >100% ROE
                score -= 15  # Unusually high ROE
            elif roe < -0.5:  # <-50% ROE
                score -= 20  # Very negative ROE
        
        return max(0, score)
    
    def _calculate_accuracy_score(self, company_info: Dict[str, Any]) -> float:
        """Calculate data accuracy score based on validation results"""
        score = 80  # Base score for yfinance data
        
        # Reduce score for suspicious values
        eps = company_info.get('trailingEps')
        if eps and eps < 0:
            score -= 10  # Negative EPS
        
        debt_equity = company_info.get('debtToEquity')
        if debt_equity and debt_equity > 3:
            score -= 5  # Very high debt
        
        current_ratio = company_info.get('currentRatio')
        if current_ratio and current_ratio < 0.5:
            score -= 10  # Very low liquidity
        
        return max(0, score)
    
    def _cross_validate_values(self, sources_data: Dict[str, float], metric_type: str) -> ValidationResult:
        """Cross-validate values from multiple sources"""
        if not sources_data:
            return ValidationResult(
                value=None,
                confidence=0.0,
                sources=[],
                warnings=["No data available from any source"],
                last_updated=None
            )
        
        if len(sources_data) == 1:
            source, value = list(sources_data.items())[0]
            return ValidationResult(
                value=value,
                confidence=self.source_reliability.get(source, 0.5),
                sources=[source],
                warnings=[f"Only {source} data available"],
                last_updated=datetime.now()
            )
        
        # Multiple sources - check agreement
        values = list(sources_data.values())
        sources = list(sources_data.keys())
        
        # Calculate confidence based on agreement
        if self._values_agree(values, tolerance=0.02):  # 2% tolerance
            confidence = 0.95
            warnings = []
        elif self._values_agree(values, tolerance=0.05):  # 5% tolerance
            confidence = 0.85
            warnings = ["Minor discrepancies between sources"]
        else:
            confidence = 0.7
            warnings = ["Significant discrepancies between sources"]
        
        return ValidationResult(
            value=np.mean(values),
            confidence=confidence,
            sources=sources,
            warnings=warnings,
            last_updated=datetime.now()
        )
    
    def _values_agree(self, values: List[float], tolerance: float = 0.05) -> bool:
        """Check if values agree within tolerance"""
        if len(values) < 2:
            return True
        
        min_val = min(values)
        max_val = max(values)
        
        if min_val == 0:
            return max_val <= tolerance
        
        return (max_val - min_val) / min_val <= tolerance
    
    def _get_nse_price(self, symbol: str) -> Optional[float]:
        """Get price from NSE API (placeholder implementation)"""
        # This would implement actual NSE API call
        # For now, return None to indicate not implemented
        return None
    
    def _get_bse_price(self, symbol: str) -> Optional[float]:
        """Get price from BSE API (placeholder implementation)"""
        # This would implement actual BSE API call
        # For now, return None to indicate not implemented
        return None


def validate_company_data(symbol: str, company_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Comprehensive validation of company data
    
    Args:
        symbol: Stock symbol
        company_info: Company information dictionary
    
    Returns:
        Dictionary with validation results and quality metrics
    """
    validator = DataValidator()
    
    # Validate key metrics
    validation_results = {}
    key_metrics = ['trailingEps', 'debtToEquity', 'currentRatio', 'freeCashflow']
    
    for metric in key_metrics:
        value = company_info.get(metric)
        validation_results[metric] = validator.validate_financial_metric(symbol, metric, value)
    
    # Calculate overall data quality
    quality_metrics = validator.calculate_data_quality_score(symbol, company_info)
    
    # Validate price data
    price_validation = validator.validate_price_data(symbol)
    
    return {
        'symbol': symbol,
        'validation_timestamp': datetime.now().isoformat(),
        'price_validation': {
            'value': price_validation.value,
            'confidence': price_validation.confidence,
            'sources': price_validation.sources,
            'warnings': price_validation.warnings
        },
        'metric_validations': {
            metric: {
                'value': result.value,
                'confidence': result.confidence,
                'warnings': result.warnings
            }
            for metric, result in validation_results.items()
        },
        'quality_metrics': {
            'completeness_score': quality_metrics.completeness_score,
            'freshness_score': quality_metrics.freshness_score,
            'consistency_score': quality_metrics.consistency_score,
            'accuracy_score': quality_metrics.accuracy_score,
            'overall_score': quality_metrics.overall_score,
            'warnings': quality_metrics.warnings,
            'recommendations': quality_metrics.recommendations
        }
    }
