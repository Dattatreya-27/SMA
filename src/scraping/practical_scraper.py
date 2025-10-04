"""
Practical Indian Market Data Scraper
Focused on high-value, reliable data sources for enhanced analysis
"""

from __future__ import annotations

import requests
import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any, Tuple
from datetime import datetime, timedelta
import time
import json
import re
from bs4 import BeautifulSoup
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PracticalIndianScraper:
    """Practical scraper focused on high-value data sources"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Rate limiting
        self.last_request_time = {}
        self.min_delay = 2  # seconds between requests
    
    def _rate_limit(self, source: str):
        """Implement rate limiting to avoid being blocked"""
        if source in self.last_request_time:
            elapsed = time.time() - self.last_request_time[source]
            if elapsed < self.min_delay:
                time.sleep(self.min_delay - elapsed)
        self.last_request_time[source] = time.time()
    
    def get_moneycontrol_financials(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape comprehensive financial data from MoneyControl
        This is one of the most reliable sources for Indian financial data
        """
        self._rate_limit('moneycontrol')
        
        try:
            # MoneyControl company page
            mc_url = f"https://www.moneycontrol.com/india/stockpricequote/{symbol.lower()}"
            
            response = self.session.get(mc_url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract comprehensive financial data
            mc_data = {
                'source': 'MoneyControl',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'financial_ratios': self._extract_mc_ratios(soup),
                'shareholding': self._extract_mc_shareholding(soup),
                'quarterly_results': self._extract_mc_quarterly(soup),
                'annual_results': self._extract_mc_annual(soup),
                'peer_comparison': self._extract_mc_peers(soup),
                'key_metrics': self._extract_mc_key_metrics(soup)
            }
            
            logger.info(f"Successfully scraped MoneyControl data for {symbol}")
            return mc_data
            
        except Exception as e:
            logger.error(f"Error scraping MoneyControl data for {symbol}: {e}")
            return {'source': 'MoneyControl', 'error': str(e)}
    
    def get_screener_analysis(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape detailed analysis from Screener.in
        Screener provides excellent financial analysis and ratios
        """
        self._rate_limit('screener')
        
        try:
            # Screener company page
            screener_url = f"https://www.screener.in/company/{symbol}/"
            
            response = self.session.get(screener_url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract comprehensive analysis data
            screener_data = {
                'source': 'Screener',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'financial_metrics': self._extract_screener_metrics(soup),
                'ratios': self._extract_screener_ratios(soup),
                'growth_analysis': self._extract_screener_growth(soup),
                'profitability': self._extract_screener_profitability(soup),
                'valuation': self._extract_screener_valuation(soup),
                'peer_comparison': self._extract_screener_peers(soup),
                'technical_indicators': self._extract_screener_technical(soup)
            }
            
            logger.info(f"Successfully scraped Screener data for {symbol}")
            return screener_data
            
        except Exception as e:
            logger.error(f"Error scraping Screener data for {symbol}: {e}")
            return {'source': 'Screener', 'error': str(e)}
    
    def get_nse_corporate_data(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape corporate data from NSE
        """
        self._rate_limit('nse')
        
        try:
            # NSE corporate info URL
            nse_url = f"https://www.nseindia.com/companies-listing/corporate-filings-announcements?symbol={symbol}"
            
            response = self.session.get(nse_url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract corporate information
            nse_data = {
                'source': 'NSE',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'corporate_info': self._extract_nse_corporate(soup),
                'filings': self._extract_nse_filings(soup),
                'announcements': self._extract_nse_announcements(soup),
                'shareholding': self._extract_nse_shareholding(soup)
            }
            
            logger.info(f"Successfully scraped NSE data for {symbol}")
            return nse_data
            
        except Exception as e:
            logger.error(f"Error scraping NSE data for {symbol}: {e}")
            return {'source': 'NSE', 'error': str(e)}
    
    def get_bse_corporate_data(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape corporate data from BSE
        """
        self._rate_limit('bse')
        
        try:
            # BSE corporate info URL
            bse_url = f"https://www.bseindia.com/stock-share-price/{symbol}"
            
            response = self.session.get(bse_url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract corporate information
            bse_data = {
                'source': 'BSE',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'corporate_info': self._extract_bse_corporate(soup),
                'shareholding': self._extract_bse_shareholding(soup),
                'financials': self._extract_bse_financials(soup)
            }
            
            logger.info(f"Successfully scraped BSE data for {symbol}")
            return bse_data
            
        except Exception as e:
            logger.error(f"Error scraping BSE data for {symbol}: {e}")
            return {'source': 'BSE', 'error': str(e)}
    
    def get_comprehensive_data(self, symbol: str) -> Dict[str, Any]:
        """
        Get comprehensive data from all reliable sources
        """
        logger.info(f"Starting comprehensive data collection for {symbol}")
        
        all_data = {
            'symbol': symbol,
            'collection_timestamp': datetime.now().isoformat(),
            'sources': {}
        }
        
        # Collect data from high-value sources
        sources = [
            ('MoneyControl', lambda: self.get_moneycontrol_financials(symbol)),
            ('Screener', lambda: self.get_screener_analysis(symbol)),
            ('NSE', lambda: self.get_nse_corporate_data(symbol)),
            ('BSE', lambda: self.get_bse_corporate_data(symbol))
        ]
        
        for source_name, source_func in sources:
            try:
                data = source_func()
                all_data['sources'][source_name] = data
                logger.info(f"Collected data from {source_name}")
            except Exception as e:
                logger.error(f"Failed to collect data from {source_name}: {e}")
                all_data['sources'][source_name] = {'error': str(e)}
        
        # Consolidate and validate data
        all_data['consolidated'] = self._consolidate_data(all_data['sources'])
        all_data['data_quality'] = self._assess_data_quality(all_data['sources'])
        
        logger.info(f"Completed comprehensive data collection for {symbol}")
        return all_data
    
    # Helper methods for data extraction
    def _extract_mc_ratios(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract financial ratios from MoneyControl"""
        ratios = {}
        
        try:
            # Find financial ratios section
            ratios_section = soup.find('div', {'id': 'financial-ratios'})
            if not ratios_section:
                # Try alternative selectors
                ratios_section = soup.find('div', class_='financial-ratios')
            
            if ratios_section:
                # Extract various financial ratios
                ratio_items = ratios_section.find_all('div', class_='ratio-item')
                for item in ratio_items:
                    name_elem = item.find('span', class_='ratio-name')
                    value_elem = item.find('span', class_='ratio-value')
                    if name_elem and value_elem:
                        ratios[name_elem.text.strip()] = value_elem.text.strip()
            
            # If no structured data found, try to extract from tables
            if not ratios:
                tables = soup.find_all('table')
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 2:
                            key = cells[0].get_text().strip()
                            value = cells[1].get_text().strip()
                            if any(keyword in key.lower() for keyword in ['pe', 'pb', 'debt', 'roe', 'roce']):
                                ratios[key] = value
        
        except Exception as e:
            logger.error(f"Error extracting MC ratios: {e}")
        
        return ratios
    
    def _extract_mc_shareholding(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract shareholding data from MoneyControl"""
        shareholding = {}
        
        try:
            # Find shareholding pattern section
            shareholding_section = soup.find('div', {'id': 'shareholding-pattern'})
            if not shareholding_section:
                shareholding_section = soup.find('div', class_='shareholding-pattern')
            
            if shareholding_section:
                # Extract promoter, FII, DII, public holdings
                holdings = shareholding_section.find_all('div', class_='holding-item')
                for holding in holdings:
                    category_elem = holding.find('span', class_='category')
                    percentage_elem = holding.find('span', class_='percentage')
                    if category_elem and percentage_elem:
                        shareholding[category_elem.text.strip()] = percentage_elem.text.strip()
            
            # If no structured data found, try to extract from tables
            if not shareholding:
                tables = soup.find_all('table')
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) >= 2:
                            key = cells[0].get_text().strip()
                            value = cells[1].get_text().strip()
                            if any(keyword in key.lower() for keyword in ['promoter', 'fii', 'dii', 'public', 'holding']):
                                shareholding[key] = value
        
        except Exception as e:
            logger.error(f"Error extracting MC shareholding: {e}")
        
        return shareholding
    
    def _extract_mc_quarterly(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract quarterly results from MoneyControl"""
        quarterly_data = []
        
        try:
            # Find quarterly results table
            results_table = soup.find('table', {'id': 'quarterly-results'})
            if not results_table:
                results_table = soup.find('table', class_='quarterly-results')
            
            if results_table:
                rows = results_table.find_all('tr')[1:]  # Skip header
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 4:
                        quarterly_data.append({
                            'quarter': cells[0].text.strip(),
                            'revenue': cells[1].text.strip(),
                            'profit': cells[2].text.strip(),
                            'eps': cells[3].text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting MC quarterly results: {e}")
        
        return quarterly_data
    
    def _extract_mc_annual(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract annual results from MoneyControl"""
        annual_data = []
        
        try:
            # Find annual results table
            results_table = soup.find('table', {'id': 'annual-results'})
            if not results_table:
                results_table = soup.find('table', class_='annual-results')
            
            if results_table:
                rows = results_table.find_all('tr')[1:]  # Skip header
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 4:
                        annual_data.append({
                            'year': cells[0].text.strip(),
                            'revenue': cells[1].text.strip(),
                            'profit': cells[2].text.strip(),
                            'eps': cells[3].text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting MC annual results: {e}")
        
        return annual_data
    
    def _extract_mc_peers(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract peer comparison data from MoneyControl"""
        peer_data = []
        
        try:
            # Find peer comparison section
            peer_section = soup.find('div', {'id': 'peer-comparison'})
            if not peer_section:
                peer_section = soup.find('div', class_='peer-comparison')
            
            if peer_section:
                peer_table = peer_section.find('table')
                if peer_table:
                    rows = peer_table.find_all('tr')[1:]  # Skip header
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) >= 3:
                            peer_data.append({
                                'company': cells[0].text.strip(),
                                'market_cap': cells[1].text.strip(),
                                'pe_ratio': cells[2].text.strip()
                            })
        
        except Exception as e:
            logger.error(f"Error extracting MC peer comparison: {e}")
        
        return peer_data
    
    def _extract_mc_key_metrics(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract key financial metrics from MoneyControl"""
        metrics = {}
        
        try:
            # Find key metrics section
            metrics_section = soup.find('div', {'id': 'key-metrics'})
            if not metrics_section:
                metrics_section = soup.find('div', class_='key-metrics')
            
            if metrics_section:
                metric_items = metrics_section.find_all('div', class_='metric-item')
                for item in metric_items:
                    name_elem = item.find('span', class_='metric-name')
                    value_elem = item.find('span', class_='metric-value')
                    if name_elem and value_elem:
                        metrics[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting MC key metrics: {e}")
        
        return metrics
    
    def _extract_screener_metrics(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract financial metrics from Screener"""
        metrics = {}
        
        try:
            # Find financial metrics section
            metrics_section = soup.find('div', {'id': 'financial-metrics'})
            if not metrics_section:
                metrics_section = soup.find('div', class_='financial-metrics')
            
            if metrics_section:
                metric_items = metrics_section.find_all('div', class_='metric-item')
                for item in metric_items:
                    name_elem = item.find('span', class_='metric-name')
                    value_elem = item.find('span', class_='metric-value')
                    if name_elem and value_elem:
                        metrics[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener metrics: {e}")
        
        return metrics
    
    def _extract_screener_ratios(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract ratios from Screener"""
        ratios = {}
        
        try:
            # Find ratios section
            ratios_section = soup.find('div', {'id': 'ratios'})
            if not ratios_section:
                ratios_section = soup.find('div', class_='ratios')
            
            if ratios_section:
                ratio_items = ratios_section.find_all('div', class_='ratio-item')
                for item in ratio_items:
                    name_elem = item.find('span', class_='ratio-name')
                    value_elem = item.find('span', class_='ratio-value')
                    if name_elem and value_elem:
                        ratios[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener ratios: {e}")
        
        return ratios
    
    def _extract_screener_growth(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract growth metrics from Screener"""
        growth = {}
        
        try:
            # Find growth section
            growth_section = soup.find('div', {'id': 'growth-metrics'})
            if not growth_section:
                growth_section = soup.find('div', class_='growth-metrics')
            
            if growth_section:
                growth_items = growth_section.find_all('div', class_='growth-item')
                for item in growth_items:
                    name_elem = item.find('span', class_='growth-name')
                    value_elem = item.find('span', class_='growth-value')
                    if name_elem and value_elem:
                        growth[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener growth: {e}")
        
        return growth
    
    def _extract_screener_profitability(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract profitability metrics from Screener"""
        profitability = {}
        
        try:
            # Find profitability section
            profit_section = soup.find('div', {'id': 'profitability'})
            if not profit_section:
                profit_section = soup.find('div', class_='profitability')
            
            if profit_section:
                profit_items = profit_section.find_all('div', class_='profit-item')
                for item in profit_items:
                    name_elem = item.find('span', class_='profit-name')
                    value_elem = item.find('span', class_='profit-value')
                    if name_elem and value_elem:
                        profitability[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener profitability: {e}")
        
        return profitability
    
    def _extract_screener_valuation(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract valuation metrics from Screener"""
        valuation = {}
        
        try:
            # Find valuation section
            valuation_section = soup.find('div', {'id': 'valuation'})
            if not valuation_section:
                valuation_section = soup.find('div', class_='valuation')
            
            if valuation_section:
                valuation_items = valuation_section.find_all('div', class_='valuation-item')
                for item in valuation_items:
                    name_elem = item.find('span', class_='valuation-name')
                    value_elem = item.find('span', class_='valuation-value')
                    if name_elem and value_elem:
                        valuation[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener valuation: {e}")
        
        return valuation
    
    def _extract_screener_peers(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract peer comparison from Screener"""
        peers = []
        
        try:
            # Find peer comparison section
            peer_section = soup.find('div', {'id': 'peer-comparison'})
            if not peer_section:
                peer_section = soup.find('div', class_='peer-comparison')
            
            if peer_section:
                peer_table = peer_section.find('table')
                if peer_table:
                    rows = peer_table.find_all('tr')[1:]  # Skip header
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) >= 4:
                            peers.append({
                                'company': cells[0].text.strip(),
                                'market_cap': cells[1].text.strip(),
                                'pe_ratio': cells[2].text.strip(),
                                'pb_ratio': cells[3].text.strip()
                            })
        
        except Exception as e:
            logger.error(f"Error extracting Screener peers: {e}")
        
        return peers
    
    def _extract_screener_technical(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract technical analysis from Screener"""
        technical = {}
        
        try:
            # Find technical analysis section
            tech_section = soup.find('div', {'id': 'technical-analysis'})
            if not tech_section:
                tech_section = soup.find('div', class_='technical-analysis')
            
            if tech_section:
                tech_items = tech_section.find_all('div', class_='tech-item')
                for item in tech_items:
                    name_elem = item.find('span', class_='tech-name')
                    value_elem = item.find('span', class_='tech-value')
                    if name_elem and value_elem:
                        technical[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener technical: {e}")
        
        return technical
    
    def _extract_nse_corporate(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract corporate information from NSE"""
        corporate = {}
        
        try:
            # Find corporate information section
            corp_section = soup.find('div', {'id': 'corporate-info'})
            if not corp_section:
                corp_section = soup.find('div', class_='corporate-info')
            
            if corp_section:
                corporate['info'] = corp_section.get_text().strip()
        
        except Exception as e:
            logger.error(f"Error extracting NSE corporate info: {e}")
        
        return corporate
    
    def _extract_nse_filings(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract filings from NSE"""
        filings = []
        
        try:
            # Find filings section
            filings_section = soup.find('div', {'id': 'filings'})
            if not filings_section:
                filings_section = soup.find('div', class_='filings')
            
            if filings_section:
                filing_items = filings_section.find_all('div', class_='filing-item')
                for item in filing_items:
                    title_elem = item.find('span', class_='filing-title')
                    date_elem = item.find('span', class_='filing-date')
                    if title_elem and date_elem:
                        filings.append({
                            'title': title_elem.text.strip(),
                            'date': date_elem.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting NSE filings: {e}")
        
        return filings
    
    def _extract_nse_announcements(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract announcements from NSE"""
        announcements = []
        
        try:
            # Find announcements section
            ann_section = soup.find('div', {'id': 'announcements'})
            if not ann_section:
                ann_section = soup.find('div', class_='announcements')
            
            if ann_section:
                ann_items = ann_section.find_all('div', class_='ann-item')
                for item in ann_items:
                    title_elem = item.find('span', class_='ann-title')
                    date_elem = item.find('span', class_='ann-date')
                    if title_elem and date_elem:
                        announcements.append({
                            'title': title_elem.text.strip(),
                            'date': date_elem.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting NSE announcements: {e}")
        
        return announcements
    
    def _extract_nse_shareholding(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract shareholding data from NSE"""
        shareholding = {}
        
        try:
            # Find shareholding section
            shareholding_section = soup.find('div', {'id': 'shareholding'})
            if not shareholding_section:
                shareholding_section = soup.find('div', class_='shareholding')
            
            if shareholding_section:
                holding_items = shareholding_section.find_all('div', class_='holding-item')
                for item in holding_items:
                    category_elem = item.find('span', class_='category')
                    percentage_elem = item.find('span', class_='percentage')
                    if category_elem and percentage_elem:
                        shareholding[category_elem.text.strip()] = percentage_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting NSE shareholding: {e}")
        
        return shareholding
    
    def _extract_bse_corporate(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract corporate information from BSE"""
        corporate = {}
        
        try:
            # Find corporate information section
            corp_section = soup.find('div', {'id': 'corporate-info'})
            if not corp_section:
                corp_section = soup.find('div', class_='corporate-info')
            
            if corp_section:
                corporate['info'] = corp_section.get_text().strip()
        
        except Exception as e:
            logger.error(f"Error extracting BSE corporate info: {e}")
        
        return corporate
    
    def _extract_bse_shareholding(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract shareholding data from BSE"""
        shareholding = {}
        
        try:
            # Find shareholding section
            shareholding_section = soup.find('div', {'id': 'shareholding'})
            if not shareholding_section:
                shareholding_section = soup.find('div', class_='shareholding')
            
            if shareholding_section:
                holding_items = shareholding_section.find_all('div', class_='holding-item')
                for item in holding_items:
                    category_elem = item.find('span', class_='category')
                    percentage_elem = item.find('span', class_='percentage')
                    if category_elem and percentage_elem:
                        shareholding[category_elem.text.strip()] = percentage_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting BSE shareholding: {e}")
        
        return shareholding
    
    def _extract_bse_financials(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract financial data from BSE"""
        financials = {}
        
        try:
            # Find financials section
            financials_section = soup.find('div', {'id': 'financials'})
            if not financials_section:
                financials_section = soup.find('div', class_='financials')
            
            if financials_section:
                financial_items = financials_section.find_all('div', class_='financial-item')
                for item in financial_items:
                    name_elem = item.find('span', class_='financial-name')
                    value_elem = item.find('span', class_='financial-value')
                    if name_elem and value_elem:
                        financials[name_elem.text.strip()] = value_elem.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting BSE financials: {e}")
        
        return financials
    
    def _consolidate_data(self, sources_data: Dict[str, Any]) -> Dict[str, Any]:
        """Consolidate data from all sources"""
        consolidated = {
            'financial_metrics': {},
            'shareholding': {},
            'ratios': {},
            'growth_metrics': {},
            'valuation': {},
            'peer_comparison': {},
            'corporate_info': {},
            'filings': [],
            'announcements': []
        }
        
        # Consolidate financial metrics
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'MoneyControl' and 'financial_ratios' in data:
                    consolidated['financial_metrics'].update(data['financial_ratios'])
                elif source == 'Screener' and 'financial_metrics' in data:
                    consolidated['financial_metrics'].update(data['financial_metrics'])
                elif source == 'BSE' and 'financials' in data:
                    consolidated['financial_metrics'].update(data['financials'])
        
        # Consolidate shareholding data
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'MoneyControl' and 'shareholding' in data:
                    consolidated['shareholding'].update(data['shareholding'])
                elif source == 'NSE' and 'shareholding' in data:
                    consolidated['shareholding'].update(data['shareholding'])
                elif source == 'BSE' and 'shareholding' in data:
                    consolidated['shareholding'].update(data['shareholding'])
        
        # Consolidate ratios
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'Screener' and 'ratios' in data:
                    consolidated['ratios'].update(data['ratios'])
        
        # Consolidate growth metrics
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'Screener' and 'growth_analysis' in data:
                    consolidated['growth_metrics'].update(data['growth_analysis'])
        
        # Consolidate valuation
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'Screener' and 'valuation' in data:
                    consolidated['valuation'].update(data['valuation'])
        
        # Consolidate peer comparison
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'MoneyControl' and 'peer_comparison' in data:
                    consolidated['peer_comparison']['moneycontrol'] = data['peer_comparison']
                elif source == 'Screener' and 'peer_comparison' in data:
                    consolidated['peer_comparison']['screener'] = data['peer_comparison']
        
        # Consolidate corporate info
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'NSE' and 'corporate_info' in data:
                    consolidated['corporate_info']['nse'] = data['corporate_info']
                elif source == 'BSE' and 'corporate_info' in data:
                    consolidated['corporate_info']['bse'] = data['corporate_info']
        
        # Consolidate filings and announcements
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'NSE' and 'filings' in data:
                    consolidated['filings'].extend(data['filings'])
                if source == 'NSE' and 'announcements' in data:
                    consolidated['announcements'].extend(data['announcements'])
        
        return consolidated
    
    def _assess_data_quality(self, sources_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess overall data quality"""
        quality = {
            'completeness_score': 0,
            'freshness_score': 0,
            'reliability_score': 0,
            'overall_score': 0,
            'sources_available': [],
            'sources_failed': [],
            'recommendations': []
        }
        
        # Count successful sources
        successful_sources = 0
        total_sources = len(sources_data)
        
        for source, data in sources_data.items():
            if 'error' not in data:
                successful_sources += 1
                quality['sources_available'].append(source)
            else:
                quality['sources_failed'].append(source)
        
        # Calculate scores
        quality['completeness_score'] = (successful_sources / total_sources) * 100
        quality['freshness_score'] = 95  # Assume fresh if successfully scraped
        quality['reliability_score'] = 90  # High reliability for official sources
        
        quality['overall_score'] = (
            quality['completeness_score'] + 
            quality['freshness_score'] + 
            quality['reliability_score']
        ) / 3
        
        # Generate recommendations
        if quality['completeness_score'] < 80:
            quality['recommendations'].append("Consider adding more data sources")
        
        if len(quality['sources_failed']) > 0:
            quality['recommendations'].append(f"Failed sources: {', '.join(quality['sources_failed'])}")
        
        return quality


# Usage example and testing
def test_practical_scraper():
    """Test the practical scraper with a sample symbol"""
    scraper = PracticalIndianScraper()
    
    # Test with RELIANCE
    symbol = "RELIANCE"
    
    print(f"Testing practical data collection for {symbol}...")
    
    try:
        data = scraper.get_comprehensive_data(symbol)
        
        print(f"✅ Successfully collected data from {len(data['sources'])} sources")
        print(f"📊 Data quality score: {data['data_quality']['overall_score']:.1f}/100")
        print(f"📈 Sources available: {', '.join(data['data_quality']['sources_available'])}")
        
        if data['data_quality']['sources_failed']:
            print(f"⚠️ Sources failed: {', '.join(data['data_quality']['sources_failed'])}")
        
        return data
        
    except Exception as e:
        print(f"❌ Error in practical data collection: {e}")
        return None


if __name__ == "__main__":
    test_practical_scraper()
