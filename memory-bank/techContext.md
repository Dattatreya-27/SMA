# Technical Context - SMA MVP (India)

## Technology Stack

### Core Technologies
- **Python 3.8+**: Primary development language
- **Streamlit**: Web application framework for dashboard
- **SQLAlchemy**: Database ORM and data management
- **yfinance**: Primary data source for price and fundamental data
- **Plotly**: Interactive visualization library
- **Pandas**: Data manipulation and analysis
- **NumPy**: Numerical computing

### Development Environment
- **Virtual Environment**: Python venv for dependency isolation
- **Package Management**: pip with requirements.txt
- **Database**: SQLite for local data storage
- **IDE Support**: Compatible with VS Code, PyCharm, etc.

### Dependencies Overview
```
streamlit          # Web dashboard framework
pandas             # Data manipulation
numpy              # Numerical computing
yfinance           # Financial data API
SQLAlchemy         # Database ORM
pydantic           # Data validation
plotly             # Interactive charts
requests           # HTTP client
python-dotenv      # Environment variables
scikit-learn       # Machine learning utilities
tqdm               # Progress bars
beautifulsoup4     # Web scraping
selenium           # Browser automation
lxml               # XML/HTML parsing
```

## Development Setup

### Local Development (Windows PowerShell)
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
. .venv/Scripts/Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Create environment file (optional)
copy .env.example .env

# Run the application
streamlit run app/streamlit_app.py
```

### Environment Configuration
**Optional Environment Variables**:
- `RISK_FREE_RATE_INR`: Risk-free rate for valuation (default: 7%)
- `EQUITY_RISK_PREMIUM`: Equity risk premium (default: 5%)
- `DEFAULT_DIV_GROWTH`: Default dividend growth rate (default: 4%)

## Data Sources and Integration

### Current Data Sources
1. **yfinance (Primary)**
   - Price data (OHLCV)
   - Fundamental data (P/E, ROE, margins, etc.)
   - Dividend history
   - Company information
   - **Limitation**: Limited shareholding data for Indian stocks

2. **SQLite Database**
   - Local price data storage
   - Historical data caching
   - Performance optimization

### Planned Data Sources
1. **NSE Official API**
   - Shareholding patterns
   - Corporate actions
   - Real-time data
   - **Status**: Integration planned

2. **BSE Official API**
   - Backup data source
   - Additional fundamental data
   - **Status**: Integration planned

3. **Web Scraping Sources**
   - MoneyControl: Shareholding data
   - Screener.in: Detailed analysis
   - **Status**: Fallback option

## Technical Constraints

### API Limitations
- **yfinance Rate Limits**: No official rate limits, but respectful usage required
- **NSE/BSE APIs**: Require authentication and may have usage limits
- **Web Scraping**: Rate limiting required to avoid blocking

### Data Quality Constraints
- **Indian Market Data**: Limited availability through free APIs
- **Shareholding Data**: Requires paid services or web scraping
- **Real-time Updates**: Dependent on data source refresh rates

### Performance Constraints
- **Single-threaded**: Streamlit runs in single thread
- **Memory Usage**: Large datasets may impact performance
- **Database Size**: SQLite may become slow with large datasets

## Architecture Patterns

### Module Structure
```
src/
├── data/           # Data ingestion and management
│   ├── ingestion.py    # Price data fetching
│   ├── fii_data.py     # FII data management
│   └── indian_data.py  # Indian market data integration
├── signals/        # Analysis and signal generation
│   ├── rules.py        # Basic valuation signals
│   ├── fii_analysis.py # FII investment analysis
│   ├── business_analysis.py # Business strength analysis
│   └── decision_matrix.py # Comprehensive decision logic
├── valuation/      # Intrinsic value calculations
│   └── basic.py        # DDM and P/E valuation methods
└── db.py          # Database models and setup
```

### Data Flow Architecture
```
User Input → Data Ingestion → Analysis Pipeline → Decision Matrix → Visualization → User Output
```

## Development Tools and Patterns

### Code Organization
- **Dataclasses**: Structured data objects for analysis results
- **Type Hints**: Full type annotation for better code clarity
- **Error Handling**: Graceful degradation for missing data
- **Configuration**: Environment-based configuration management

### Testing Strategy
- **Unit Tests**: Individual component testing
- **Integration Tests**: End-to-end analysis pipeline testing
- **Data Validation**: Input validation and error handling
- **Performance Testing**: Large dataset handling

### Deployment Considerations
- **Local Development**: Streamlit local server
- **Production Deployment**: Streamlit Cloud or similar platform
- **Database Migration**: SQLite to PostgreSQL for production
- **API Integration**: Proper authentication and rate limiting

## Technical Debt and Improvements

### Current Technical Debt
1. **Mock Data Usage**: FII analysis uses placeholder data
2. **Limited Error Handling**: Some edge cases not covered
3. **No Caching Strategy**: Repeated API calls for same data
4. **Single Data Source**: Heavy reliance on yfinance

### Planned Improvements
1. **Real Data Integration**: NSE/BSE API integration
2. **Caching Layer**: Redis or similar for performance
3. **Error Recovery**: Better handling of API failures
4. **Data Validation**: Comprehensive input validation
5. **Performance Optimization**: Async data fetching

## Security Considerations

### Data Security
- **No Sensitive Data**: No user personal information stored
- **API Key Management**: Secure storage of API credentials
- **Input Validation**: Protection against injection attacks
- **Rate Limiting**: Prevention of API abuse

### Application Security
- **Streamlit Security**: Built-in security features
- **Database Security**: SQLAlchemy ORM protection
- **Error Handling**: No sensitive information in error messages

## Monitoring and Maintenance

### Performance Monitoring
- **API Response Times**: Monitor external API performance
- **Database Performance**: Track query execution times
- **Memory Usage**: Monitor application memory consumption
- **Error Rates**: Track and analyze error patterns

### Maintenance Tasks
- **Data Freshness**: Ensure data is up-to-date
- **API Key Rotation**: Regular API key updates
- **Dependency Updates**: Keep libraries current
- **Database Cleanup**: Regular data archival and cleanup

## Scalability Considerations

### Current Limitations
- **Single Instance**: Streamlit single-threaded nature
- **Local Database**: SQLite not suitable for high concurrency
- **Memory Constraints**: Large datasets may cause issues

### Scaling Strategies
- **Horizontal Scaling**: Multiple Streamlit instances
- **Database Migration**: PostgreSQL for production
- **Caching Layer**: Redis for performance
- **CDN Integration**: Static asset optimization
- **Load Balancing**: Multiple server instances
