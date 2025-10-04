"""
Integration Example: Enhanced Data Collection
Shows how to integrate web scraping with existing analysis
"""

from __future__ import annotations

import time
from typing import Dict, Any, Optional
from src.scraping.practical_scraper import PracticalIndianScraper
from src.validation.data_validator import validate_company_data
import logging

logger = logging.getLogger(__name__)


class EnhancedDataCollector:
    """Enhanced data collector combining yfinance with web scraping"""
    
    def __init__(self):
        self.scraper = PracticalIndianScraper()
    
    def get_enhanced_company_data(self, symbol: str) -> Dict[str, Any]:
        """
        Get enhanced company data combining multiple sources
        
        Args:
            symbol: Stock symbol (e.g., 'RELIANCE')
        
        Returns:
            Comprehensive company data with quality assessment
        """
        logger.info(f"Starting enhanced data collection for {symbol}")
        
        # Step 1: Get basic data from yfinance (existing)
        try:
            import yfinance as yf
            ticker = yf.Ticker(f"{symbol}.NS")
            basic_info = ticker.info or {}
            logger.info("✅ Basic data collected from yfinance")
        except Exception as e:
            logger.error(f"❌ Error getting basic data: {e}")
            basic_info = {}
        
        # Step 2: Get enhanced data from web scraping
        try:
            scraped_data = self.scraper.get_comprehensive_data(symbol)
            logger.info("✅ Enhanced data collected from web scraping")
        except Exception as e:
            logger.error(f"❌ Error getting scraped data: {e}")
            scraped_data = {'sources': {}, 'consolidated': {}, 'data_quality': {}}
        
        # Step 3: Combine and enhance data
        enhanced_data = self._combine_data_sources(basic_info, scraped_data)
        
        # Step 4: Validate data quality
        validation_results = validate_company_data(symbol, enhanced_data)
        
        # Step 5: Calculate enhanced metrics
        enhanced_metrics = self._calculate_enhanced_metrics(enhanced_data)
        
        return {
            'symbol': symbol,
            'collection_timestamp': time.time(),
            'basic_data': basic_info,
            'scraped_data': scraped_data,
            'enhanced_data': enhanced_data,
            'validation_results': validation_results,
            'enhanced_metrics': enhanced_metrics,
            'data_quality_score': validation_results['quality_metrics']['overall_score']
        }
    
    def _combine_data_sources(self, basic_info: Dict[str, Any], scraped_data: Dict[str, Any]) -> Dict[str, Any]:
        """Combine data from yfinance and web scraping"""
        combined = basic_info.copy()
        
        # Add scraped financial metrics
        if 'consolidated' in scraped_data:
            consolidated = scraped_data['consolidated']
            
            # Add financial ratios
            if 'financial_metrics' in consolidated:
                combined.update(consolidated['financial_metrics'])
            
            # Add shareholding data
            if 'shareholding' in consolidated:
                combined['shareholding_pattern'] = consolidated['shareholding']
            
            # Add growth metrics
            if 'growth_metrics' in consolidated:
                combined.update(consolidated['growth_metrics'])
            
            # Add valuation metrics
            if 'valuation' in consolidated:
                combined.update(consolidated['valuation'])
            
            # Add peer comparison
            if 'peer_comparison' in consolidated:
                combined['peer_comparison'] = consolidated['peer_comparison']
        
        return combined
    
    def _calculate_enhanced_metrics(self, enhanced_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate enhanced metrics from combined data"""
        metrics = {}
        
        # Enhanced growth metrics
        if 'revenue_growth_yoy' in enhanced_data:
            metrics['revenue_growth_score'] = self._score_growth_rate(
                enhanced_data['revenue_growth_yoy']
            )
        
        if 'profit_growth_yoy' in enhanced_data:
            metrics['profit_growth_score'] = self._score_growth_rate(
                enhanced_data['profit_growth_yoy']
            )
        
        # Enhanced profitability metrics
        if 'roe' in enhanced_data:
            metrics['roe_score'] = self._score_roe(enhanced_data['roe'])
        
        if 'roce' in enhanced_data:
            metrics['roce_score'] = self._score_roce(enhanced_data['roce'])
        
        # Enhanced valuation metrics
        if 'pe_ratio' in enhanced_data and 'peg_ratio' in enhanced_data:
            metrics['valuation_score'] = self._score_valuation(
                enhanced_data['pe_ratio'], 
                enhanced_data['peg_ratio']
            )
        
        # Enhanced shareholding analysis
        if 'shareholding_pattern' in enhanced_data:
            metrics['shareholding_score'] = self._score_shareholding(
                enhanced_data['shareholding_pattern']
            )
        
        # Overall enhanced score
        if metrics:
            metrics['overall_enhanced_score'] = sum(metrics.values()) / len(metrics)
        
        return metrics
    
    def _score_growth_rate(self, growth_rate: str) -> float:
        """Score growth rate (0-100)"""
        try:
            # Extract numeric value from string
            import re
            numbers = re.findall(r'-?\d+\.?\d*', str(growth_rate))
            if numbers:
                rate = float(numbers[0])
                if rate > 20:
                    return 100
                elif rate > 15:
                    return 90
                elif rate > 10:
                    return 80
                elif rate > 5:
                    return 70
                elif rate > 0:
                    return 60
                else:
                    return 30
        except:
            pass
        return 50  # Default score
    
    def _score_roe(self, roe: str) -> float:
        """Score ROE (0-100)"""
        try:
            import re
            numbers = re.findall(r'-?\d+\.?\d*', str(roe))
            if numbers:
                roe_value = float(numbers[0])
                if roe_value > 20:
                    return 100
                elif roe_value > 15:
                    return 90
                elif roe_value > 10:
                    return 80
                elif roe_value > 5:
                    return 70
                else:
                    return 50
        except:
            pass
        return 50
    
    def _score_roce(self, roce: str) -> float:
        """Score ROCE (0-100)"""
        try:
            import re
            numbers = re.findall(r'-?\d+\.?\d*', str(roce))
            if numbers:
                roce_value = float(numbers[0])
                if roce_value > 15:
                    return 100
                elif roce_value > 12:
                    return 90
                elif roce_value > 8:
                    return 80
                elif roce_value > 5:
                    return 70
                else:
                    return 50
        except:
            pass
        return 50
    
    def _score_valuation(self, pe_ratio: float, peg_ratio: str) -> float:
        """Score valuation based on P/E and PEG ratios"""
        score = 50  # Default
        
        try:
            # P/E ratio scoring
            if pe_ratio:
                if pe_ratio < 15:
                    score += 20
                elif pe_ratio < 25:
                    score += 10
                elif pe_ratio > 50:
                    score -= 20
            
            # PEG ratio scoring
            import re
            numbers = re.findall(r'-?\d+\.?\d*', str(peg_ratio))
            if numbers:
                peg_value = float(numbers[0])
                if peg_value < 1:
                    score += 20
                elif peg_value < 1.5:
                    score += 10
                elif peg_value > 3:
                    score -= 20
        
        except:
            pass
        
        return max(0, min(100, score))
    
    def _score_shareholding(self, shareholding: Dict[str, str]) -> float:
        """Score shareholding pattern (0-100)"""
        score = 50  # Default
        
        try:
            # Check promoter holding
            if 'promoter' in shareholding:
                import re
                numbers = re.findall(r'-?\d+\.?\d*', str(shareholding['promoter']))
                if numbers:
                    promoter_holding = float(numbers[0])
                    if 25 <= promoter_holding <= 75:  # Optimal range
                        score += 20
                    elif promoter_holding < 25:
                        score -= 10
            
            # Check FII holding
            if 'fii' in shareholding:
                import re
                numbers = re.findall(r'-?\d+\.?\d*', str(shareholding['fii']))
                if numbers:
                    fii_holding = float(numbers[0])
                    if fii_holding > 10:  # Good FII interest
                        score += 15
                    elif fii_holding < 5:
                        score -= 10
        
        except:
            pass
        
        return max(0, min(100, score))


def demonstrate_enhanced_data_collection():
    """Demonstrate enhanced data collection"""
    collector = EnhancedDataCollector()
    
    # Test with RELIANCE
    symbol = "RELIANCE"
    
    print(f"🚀 Demonstrating enhanced data collection for {symbol}")
    print("=" * 60)
    
    try:
        # Get enhanced data
        enhanced_data = collector.get_enhanced_company_data(symbol)
        
        print(f"✅ Data collection completed")
        print(f"📊 Data quality score: {enhanced_data['data_quality_score']:.1f}/100")
        
        # Show enhanced metrics
        if 'enhanced_metrics' in enhanced_data:
            print("\n📈 Enhanced Metrics:")
            for metric, score in enhanced_data['enhanced_metrics'].items():
                print(f"  • {metric}: {score:.1f}/100")
        
        # Show data sources
        if 'scraped_data' in enhanced_data and 'data_quality' in enhanced_data['scraped_data']:
            quality = enhanced_data['scraped_data']['data_quality']
            print(f"\n🔍 Data Sources:")
            print(f"  • Available: {', '.join(quality.get('sources_available', []))}")
            if quality.get('sources_failed'):
                print(f"  • Failed: {', '.join(quality['sources_failed'])}")
        
        # Show validation results
        if 'validation_results' in enhanced_data:
            validation = enhanced_data['validation_results']
            print(f"\n✅ Validation Results:")
            print(f"  • Completeness: {validation['quality_metrics']['completeness_score']:.1f}/100")
            print(f"  • Freshness: {validation['quality_metrics']['freshness_score']:.1f}/100")
            print(f"  • Consistency: {validation['quality_metrics']['consistency_score']:.1f}/100")
            print(f"  • Accuracy: {validation['quality_metrics']['accuracy_score']:.1f}/100")
        
        print("\n🎯 Enhanced data collection successful!")
        return enhanced_data
        
    except Exception as e:
        print(f"❌ Error in enhanced data collection: {e}")
        return None


if __name__ == "__main__":
    demonstrate_enhanced_data_collection()
