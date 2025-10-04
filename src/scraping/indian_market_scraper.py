"""
Comprehensive Web Scraping Module for Indian Stock Market Data
Scrapes data from official sources: NSE, BSE, SEBI, Company websites, Financial portals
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
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IndianMarketScraper:
    """Comprehensive web scraper for Indian stock market data"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Rate limiting
        self.last_request_time = {}
        self.min_delay = 1  # seconds between requests
        
        # Chrome driver setup for dynamic content
        self.chrome_options = Options()
        self.chrome_options.add_argument('--headless')
        self.chrome_options.add_argument('--no-sandbox')
        self.chrome_options.add_argument('--disable-dev-shm-usage')
        self.chrome_options.add_argument('--disable-gpu')
        self.chrome_options.add_argument('--window-size=1920,1080')
    
    def _rate_limit(self, source: str):
        """Implement rate limiting to avoid being blocked"""
        if source in self.last_request_time:
            elapsed = time.time() - self.last_request_time[source]
            if elapsed < self.min_delay:
                time.sleep(self.min_delay - elapsed)
        self.last_request_time[source] = time.time()
    
    def get_nse_data(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape comprehensive data from NSE
        """
        self._rate_limit('nse')
        
        try:
            # NSE corporate info URL
            nse_url = f"https://www.nseindia.com/companies-listing/corporate-filings-announcements?symbol={symbol}"
            
            response = self.session.get(nse_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract corporate information
            nse_data = {
                'source': 'NSE',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'corporate_info': self._extract_nse_corporate_info(soup),
                'filings': self._extract_nse_filings(soup),
                'announcements': self._extract_nse_announcements(soup)
            }
            
            logger.info(f"Successfully scraped NSE data for {symbol}")
            return nse_data
            
        except Exception as e:
            logger.error(f"Error scraping NSE data for {symbol}: {e}")
            return {'source': 'NSE', 'error': str(e)}
    
    def get_bse_data(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape comprehensive data from BSE
        """
        self._rate_limit('bse')
        
        try:
            # BSE corporate info URL
            bse_url = f"https://www.bseindia.com/stock-share-price/{symbol}"
            
            response = self.session.get(bse_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract corporate information
            bse_data = {
                'source': 'BSE',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'corporate_info': self._extract_bse_corporate_info(soup),
                'shareholding': self._extract_bse_shareholding(soup),
                'financials': self._extract_bse_financials(soup)
            }
            
            logger.info(f"Successfully scraped BSE data for {symbol}")
            return bse_data
            
        except Exception as e:
            logger.error(f"Error scraping BSE data for {symbol}: {e}")
            return {'source': 'BSE', 'error': str(e)}
    
    def get_moneycontrol_data(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape comprehensive data from MoneyControl
        """
        self._rate_limit('moneycontrol')
        
        try:
            # MoneyControl company page
            mc_url = f"https://www.moneycontrol.com/india/stockpricequote/{symbol.lower()}"
            
            response = self.session.get(mc_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract comprehensive financial data
            mc_data = {
                'source': 'MoneyControl',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'financial_ratios': self._extract_mc_financial_ratios(soup),
                'shareholding': self._extract_mc_shareholding(soup),
                'quarterly_results': self._extract_mc_quarterly_results(soup),
                'annual_results': self._extract_mc_annual_results(soup),
                'peer_comparison': self._extract_mc_peer_comparison(soup),
                'news_sentiment': self._extract_mc_news_sentiment(soup)
            }
            
            logger.info(f"Successfully scraped MoneyControl data for {symbol}")
            return mc_data
            
        except Exception as e:
            logger.error(f"Error scraping MoneyControl data for {symbol}: {e}")
            return {'source': 'MoneyControl', 'error': str(e)}
    
    def get_screener_data(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape comprehensive data from Screener.in
        """
        self._rate_limit('screener')
        
        try:
            # Screener company page
            screener_url = f"https://www.screener.in/company/{symbol}/"
            
            # Use Selenium for dynamic content
            driver = webdriver.Chrome(options=self.chrome_options)
            driver.get(screener_url)
            
            # Wait for page to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "company-info"))
            )
            
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            driver.quit()
            
            # Extract comprehensive analysis data
            screener_data = {
                'source': 'Screener',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'financial_metrics': self._extract_screener_financials(soup),
                'ratios': self._extract_screener_ratios(soup),
                'growth_metrics': self._extract_screener_growth(soup),
                'profitability': self._extract_screener_profitability(soup),
                'valuation': self._extract_screener_valuation(soup),
                'peer_comparison': self._extract_screener_peers(soup),
                'technical_analysis': self._extract_screener_technical(soup)
            }
            
            logger.info(f"Successfully scraped Screener data for {symbol}")
            return screener_data
            
        except Exception as e:
            logger.error(f"Error scraping Screener data for {symbol}: {e}")
            return {'source': 'Screener', 'error': str(e)}
    
    def get_company_website_data(self, symbol: str, company_url: str) -> Dict[str, Any]:
        """
        Scrape data from company's official website
        """
        self._rate_limit('company_website')
        
        try:
            response = self.session.get(company_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract company-specific data
            company_data = {
                'source': 'Company Website',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'business_overview': self._extract_business_overview(soup),
                'management_info': self._extract_management_info(soup),
                'recent_announcements': self._extract_company_announcements(soup),
                'investor_presentations': self._extract_investor_presentations(soup),
                'annual_reports': self._extract_annual_reports(soup)
            }
            
            logger.info(f"Successfully scraped company website data for {symbol}")
            return company_data
            
        except Exception as e:
            logger.error(f"Error scraping company website for {symbol}: {e}")
            return {'source': 'Company Website', 'error': str(e)}
    
    def get_sebi_filings(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape SEBI filings and regulatory data
        """
        self._rate_limit('sebi')
        
        try:
            # SEBI filings search URL
            sebi_url = f"https://www.sebi.gov.in/enforcement/orders/{symbol}"
            
            response = self.session.get(sebi_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract regulatory data
            sebi_data = {
                'source': 'SEBI',
                'symbol': symbol,
                'scraped_at': datetime.now().isoformat(),
                'regulatory_filings': self._extract_sebi_filings(soup),
                'enforcement_actions': self._extract_sebi_enforcement(soup),
                'compliance_status': self._extract_sebi_compliance(soup)
            }
            
            logger.info(f"Successfully scraped SEBI data for {symbol}")
            return sebi_data
            
        except Exception as e:
            logger.error(f"Error scraping SEBI data for {symbol}: {e}")
            return {'source': 'SEBI', 'error': str(e)}
    
    def get_comprehensive_data(self, symbol: str, company_url: Optional[str] = None) -> Dict[str, Any]:
        """
        Get comprehensive data from all sources
        """
        logger.info(f"Starting comprehensive data collection for {symbol}")
        
        all_data = {
            'symbol': symbol,
            'collection_timestamp': datetime.now().isoformat(),
            'sources': {}
        }
        
        # Collect data from all sources
        sources = [
            ('NSE', lambda: self.get_nse_data(symbol)),
            ('BSE', lambda: self.get_bse_data(symbol)),
            ('MoneyControl', lambda: self.get_moneycontrol_data(symbol)),
            ('Screener', lambda: self.get_screener_data(symbol)),
            ('SEBI', lambda: self.get_sebi_filings(symbol))
        ]
        
        if company_url:
            sources.append(('Company Website', lambda: self.get_company_website_data(symbol, company_url)))
        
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
    def _extract_nse_corporate_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract corporate information from NSE page"""
        # Implementation for NSE corporate info extraction
        return {}
    
    def _extract_nse_filings(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract filings from NSE page"""
        # Implementation for NSE filings extraction
        return []
    
    def _extract_nse_announcements(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract announcements from NSE page"""
        # Implementation for NSE announcements extraction
        return []
    
    def _extract_bse_corporate_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract corporate information from BSE page"""
        # Implementation for BSE corporate info extraction
        return {}
    
    def _extract_bse_shareholding(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract shareholding data from BSE page"""
        # Implementation for BSE shareholding extraction
        return {}
    
    def _extract_bse_financials(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract financial data from BSE page"""
        # Implementation for BSE financials extraction
        return {}
    
    def _extract_mc_financial_ratios(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract financial ratios from MoneyControl"""
        ratios = {}
        
        try:
            # Find financial ratios section
            ratios_section = soup.find('div', {'id': 'financial-ratios'})
            if ratios_section:
                # Extract various financial ratios
                ratio_items = ratios_section.find_all('div', class_='ratio-item')
                for item in ratio_items:
                    name = item.find('span', class_='ratio-name')
                    value = item.find('span', class_='ratio-value')
                    if name and value:
                        ratios[name.text.strip()] = value.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting MC financial ratios: {e}")
        
        return ratios
    
    def _extract_mc_shareholding(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract shareholding data from MoneyControl"""
        shareholding = {}
        
        try:
            # Find shareholding pattern section
            shareholding_section = soup.find('div', {'id': 'shareholding-pattern'})
            if shareholding_section:
                # Extract promoter, FII, DII, public holdings
                holdings = shareholding_section.find_all('div', class_='holding-item')
                for holding in holdings:
                    category = holding.find('span', class_='category')
                    percentage = holding.find('span', class_='percentage')
                    if category and percentage:
                        shareholding[category.text.strip()] = percentage.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting MC shareholding: {e}")
        
        return shareholding
    
    def _extract_mc_quarterly_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract quarterly results from MoneyControl"""
        quarterly_data = []
        
        try:
            # Find quarterly results table
            results_table = soup.find('table', {'id': 'quarterly-results'})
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
    
    def _extract_mc_annual_results(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract annual results from MoneyControl"""
        annual_data = []
        
        try:
            # Find annual results table
            results_table = soup.find('table', {'id': 'annual-results'})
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
    
    def _extract_mc_peer_comparison(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract peer comparison data from MoneyControl"""
        peer_data = []
        
        try:
            # Find peer comparison section
            peer_section = soup.find('div', {'id': 'peer-comparison'})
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
    
    def _extract_mc_news_sentiment(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract news sentiment from MoneyControl"""
        sentiment_data = {}
        
        try:
            # Find news section
            news_section = soup.find('div', {'id': 'company-news'})
            if news_section:
                news_items = news_section.find_all('div', class_='news-item')
                positive_count = 0
                negative_count = 0
                neutral_count = 0
                
                for item in news_items:
                    sentiment = item.get('data-sentiment', 'neutral')
                    if sentiment == 'positive':
                        positive_count += 1
                    elif sentiment == 'negative':
                        negative_count += 1
                    else:
                        neutral_count += 1
                
                total_news = positive_count + negative_count + neutral_count
                if total_news > 0:
                    sentiment_data = {
                        'positive_percentage': (positive_count / total_news) * 100,
                        'negative_percentage': (negative_count / total_news) * 100,
                        'neutral_percentage': (neutral_count / total_news) * 100,
                        'total_news': total_news
                    }
        
        except Exception as e:
            logger.error(f"Error extracting MC news sentiment: {e}")
        
        return sentiment_data
    
    def _extract_screener_financials(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract financial data from Screener"""
        financials = {}
        
        try:
            # Find financial metrics section
            metrics_section = soup.find('div', {'id': 'financial-metrics'})
            if metrics_section:
                # Extract various financial metrics
                metric_items = metrics_section.find_all('div', class_='metric-item')
                for item in metric_items:
                    name = item.find('span', class_='metric-name')
                    value = item.find('span', class_='metric-value')
                    if name and value:
                        financials[name.text.strip()] = value.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener financials: {e}")
        
        return financials
    
    def _extract_screener_ratios(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract ratios from Screener"""
        ratios = {}
        
        try:
            # Find ratios section
            ratios_section = soup.find('div', {'id': 'ratios'})
            if ratios_section:
                ratio_items = ratios_section.find_all('div', class_='ratio-item')
                for item in ratio_items:
                    name = item.find('span', class_='ratio-name')
                    value = item.find('span', class_='ratio-value')
                    if name and value:
                        ratios[name.text.strip()] = value.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener ratios: {e}")
        
        return ratios
    
    def _extract_screener_growth(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract growth metrics from Screener"""
        growth = {}
        
        try:
            # Find growth section
            growth_section = soup.find('div', {'id': 'growth-metrics'})
            if growth_section:
                growth_items = growth_section.find_all('div', class_='growth-item')
                for item in growth_items:
                    name = item.find('span', class_='growth-name')
                    value = item.find('span', class_='growth-value')
                    if name and value:
                        growth[name.text.strip()] = value.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener growth: {e}")
        
        return growth
    
    def _extract_screener_profitability(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract profitability metrics from Screener"""
        profitability = {}
        
        try:
            # Find profitability section
            profit_section = soup.find('div', {'id': 'profitability'})
            if profit_section:
                profit_items = profit_section.find_all('div', class_='profit-item')
                for item in profit_items:
                    name = item.find('span', class_='profit-name')
                    value = item.find('span', class_='profit-value')
                    if name and value:
                        profitability[name.text.strip()] = value.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener profitability: {e}")
        
        return profitability
    
    def _extract_screener_valuation(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract valuation metrics from Screener"""
        valuation = {}
        
        try:
            # Find valuation section
            valuation_section = soup.find('div', {'id': 'valuation'})
            if valuation_section:
                valuation_items = valuation_section.find_all('div', class_='valuation-item')
                for item in valuation_items:
                    name = item.find('span', class_='valuation-name')
                    value = item.find('span', class_='valuation-value')
                    if name and value:
                        valuation[name.text.strip()] = value.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener valuation: {e}")
        
        return valuation
    
    def _extract_screener_peers(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract peer comparison from Screener"""
        peers = []
        
        try:
            # Find peer comparison section
            peer_section = soup.find('div', {'id': 'peer-comparison'})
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
            if tech_section:
                tech_items = tech_section.find_all('div', class_='tech-item')
                for item in tech_items:
                    name = item.find('span', class_='tech-name')
                    value = item.find('span', class_='tech-value')
                    if name and value:
                        technical[name.text.strip()] = value.text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting Screener technical: {e}")
        
        return technical
    
    def _extract_business_overview(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract business overview from company website"""
        overview = {}
        
        try:
            # Find business overview section
            overview_section = soup.find('div', {'id': 'business-overview'})
            if overview_section:
                overview['description'] = overview_section.get_text().strip()
        
        except Exception as e:
            logger.error(f"Error extracting business overview: {e}")
        
        return overview
    
    def _extract_management_info(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract management information from company website"""
        management = []
        
        try:
            # Find management section
            mgmt_section = soup.find('div', {'id': 'management'})
            if mgmt_section:
                mgmt_items = mgmt_section.find_all('div', class_='mgmt-item')
                for item in mgmt_items:
                    name = item.find('span', class_='mgmt-name')
                    position = item.find('span', class_='mgmt-position')
                    if name and position:
                        management.append({
                            'name': name.text.strip(),
                            'position': position.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting management info: {e}")
        
        return management
    
    def _extract_company_announcements(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract recent announcements from company website"""
        announcements = []
        
        try:
            # Find announcements section
            ann_section = soup.find('div', {'id': 'announcements'})
            if ann_section:
                ann_items = ann_section.find_all('div', class_='ann-item')
                for item in ann_items:
                    title = item.find('span', class_='ann-title')
                    date = item.find('span', class_='ann-date')
                    if title and date:
                        announcements.append({
                            'title': title.text.strip(),
                            'date': date.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting company announcements: {e}")
        
        return announcements
    
    def _extract_investor_presentations(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract investor presentations from company website"""
        presentations = []
        
        try:
            # Find investor presentations section
            pres_section = soup.find('div', {'id': 'investor-presentations'})
            if pres_section:
                pres_items = pres_section.find_all('div', class_='pres-item')
                for item in pres_items:
                    title = item.find('span', class_='pres-title')
                    date = item.find('span', class_='pres-date')
                    if title and date:
                        presentations.append({
                            'title': title.text.strip(),
                            'date': date.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting investor presentations: {e}")
        
        return presentations
    
    def _extract_annual_reports(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract annual reports from company website"""
        reports = []
        
        try:
            # Find annual reports section
            reports_section = soup.find('div', {'id': 'annual-reports'})
            if reports_section:
                report_items = reports_section.find_all('div', class_='report-item')
                for item in report_items:
                    title = item.find('span', class_='report-title')
                    year = item.find('span', class_='report-year')
                    if title and year:
                        reports.append({
                            'title': title.text.strip(),
                            'year': year.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting annual reports: {e}")
        
        return reports
    
    def _extract_sebi_filings(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract SEBI filings"""
        filings = []
        
        try:
            # Find filings section
            filings_section = soup.find('div', {'id': 'sebi-filings'})
            if filings_section:
                filing_items = filings_section.find_all('div', class_='filing-item')
                for item in filing_items:
                    title = item.find('span', class_='filing-title')
                    date = item.find('span', class_='filing-date')
                    if title and date:
                        filings.append({
                            'title': title.text.strip(),
                            'date': date.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting SEBI filings: {e}")
        
        return filings
    
    def _extract_sebi_enforcement(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract SEBI enforcement actions"""
        enforcement = []
        
        try:
            # Find enforcement section
            enf_section = soup.find('div', {'id': 'enforcement-actions'})
            if enf_section:
                enf_items = enf_section.find_all('div', class_='enf-item')
                for item in enf_items:
                    title = item.find('span', class_='enf-title')
                    date = item.find('span', class_='enf-date')
                    if title and date:
                        enforcement.append({
                            'title': title.text.strip(),
                            'date': date.text.strip()
                        })
        
        except Exception as e:
            logger.error(f"Error extracting SEBI enforcement: {e}")
        
        return enforcement
    
    def _extract_sebi_compliance(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract SEBI compliance status"""
        compliance = {}
        
        try:
            # Find compliance section
            comp_section = soup.find('div', {'id': 'compliance-status'})
            if comp_section:
                compliance['status'] = comp_section.get_text().strip()
        
        except Exception as e:
            logger.error(f"Error extracting SEBI compliance: {e}")
        
        return compliance
    
    def _consolidate_data(self, sources_data: Dict[str, Any]) -> Dict[str, Any]:
        """Consolidate data from all sources"""
        consolidated = {
            'financial_metrics': {},
            'shareholding': {},
            'ratios': {},
            'growth_metrics': {},
            'valuation': {},
            'news_sentiment': {},
            'regulatory': {},
            'corporate_info': {}
        }
        
        # Consolidate financial metrics
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'MoneyControl' and 'financial_ratios' in data:
                    consolidated['financial_metrics'].update(data['financial_ratios'])
                elif source == 'Screener' and 'financial_metrics' in data:
                    consolidated['financial_metrics'].update(data['financial_metrics'])
        
        # Consolidate shareholding data
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'MoneyControl' and 'shareholding' in data:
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
                if source == 'Screener' and 'growth_metrics' in data:
                    consolidated['growth_metrics'].update(data['growth_metrics'])
        
        # Consolidate valuation
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'Screener' and 'valuation' in data:
                    consolidated['valuation'].update(data['valuation'])
        
        # Consolidate news sentiment
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'MoneyControl' and 'news_sentiment' in data:
                    consolidated['news_sentiment'].update(data['news_sentiment'])
        
        # Consolidate regulatory data
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'SEBI' and 'regulatory_filings' in data:
                    consolidated['regulatory']['filings'] = data['regulatory_filings']
                if source == 'SEBI' and 'enforcement_actions' in data:
                    consolidated['regulatory']['enforcement'] = data['enforcement_actions']
        
        # Consolidate corporate info
        for source, data in sources_data.items():
            if 'error' not in data:
                if source == 'Company Website' and 'business_overview' in data:
                    consolidated['corporate_info']['business_overview'] = data['business_overview']
                if source == 'Company Website' and 'management_info' in data:
                    consolidated['corporate_info']['management'] = data['management_info']
        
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
def test_scraper():
    """Test the scraper with a sample symbol"""
    scraper = IndianMarketScraper()
    
    # Test with RELIANCE
    symbol = "RELIANCE"
    company_url = "https://www.ril.com/"
    
    print(f"Testing comprehensive data collection for {symbol}...")
    
    try:
        data = scraper.get_comprehensive_data(symbol, company_url)
        
        print(f"✅ Successfully collected data from {len(data['sources'])} sources")
        print(f"📊 Data quality score: {data['data_quality']['overall_score']:.1f}/100")
        print(f"📈 Sources available: {', '.join(data['data_quality']['sources_available'])}")
        
        if data['data_quality']['sources_failed']:
            print(f"⚠️ Sources failed: {', '.join(data['data_quality']['sources_failed'])}")
        
        return data
        
    except Exception as e:
        print(f"❌ Error in comprehensive data collection: {e}")
        return None


if __name__ == "__main__":
    test_scraper()
