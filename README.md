# SMA MVP (India) - Comprehensive Stock Analysis Platform

A sophisticated stock analysis platform that combines fundamental valuation, FII (Foreign Institutional Investor) analysis, and business strength assessment to provide comprehensive investment decisions.

## 🚀 Features

### Core Analysis Components
- **Intrinsic Value Calculation**: DDM (Dividend Discount Model) + Fair P/E ratio fallback
- **FII Investment Analysis**: Tracks foreign institutional investment trends and categorizes stocks
- **Business Strength Analysis**: Evaluates financial health, business segments, and operational efficiency
- **Comprehensive Decision Matrix**: Combines all factors for BUY/HOLD/SELL recommendations

### FII Analysis Rules
1. **FII +ve ↑**: FII investment > 7.5% with increasing trend
2. **FII +ve ↓**: FII investment > 7.5% with decreasing trend  
3. **FII -ve ↑**: FII investment < 7.5% with increasing trend
4. **FII -ve ↓**: FII investment < 7.5% with decreasing trend

### Business Analysis
- **Financial Strength Metrics**: Debt-to-equity, current ratio, ROE, operating margins, free cash flow
- **Business Segment Analysis**: Revenue breakdown by products/services
- **Risk Assessment**: Comprehensive risk scoring and recommendations
- **Strengths & Weaknesses**: Automated identification of key business factors

### Visualization & Insights
- **Interactive Charts**: Price trends, FII investment patterns, financial metrics
- **Portfolio Analysis**: Multi-stock comparison and portfolio-level insights
- **Decision Tracking**: Confidence scoring and reasoning for each recommendation
- **Risk Distribution**: Portfolio risk assessment and diversification analysis

## 🛠️ Local Setup (Windows PowerShell)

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

## 📊 Usage

### Single Stock Analysis
1. Select "Single Stock" mode
2. Enter ticker symbol (e.g., `RELIANCE`, `TCS`, `HDFCBANK`)
3. View comprehensive analysis including:
   - Price chart with intrinsic value
   - FII investment trend
   - Business strength metrics
   - Final decision with reasoning

### Portfolio Analysis
1. Select "Portfolio Analysis" mode
2. Enter multiple ticker symbols (one per line)
3. View portfolio-level insights:
   - Decision distribution
   - Risk level analysis
   - Score vs FII correlation
   - Individual stock details

## 🏗️ Architecture

```
src/
├── data/
│   ├── ingestion.py      # Price data fetching
│   └── fii_data.py       # FII data management
├── signals/
│   ├── rules.py          # Basic valuation signals
│   ├── fii_analysis.py   # FII investment analysis
│   ├── business_analysis.py  # Business strength analysis
│   └── decision_matrix.py    # Comprehensive decision logic
├── valuation/
│   └── basic.py          # Intrinsic value calculations
└── db.py                 # Database models and setup

app/
└── streamlit_app.py      # Main application interface
```

## 📈 Key Metrics

### FII Analysis
- **FII Percentage**: Current foreign institutional investment level
- **Trend Analysis**: Quarter-over-quarter change detection
- **Confidence Score**: Reliability of FII data and analysis

### Business Analysis
- **Financial Score**: 0-100 scale based on key financial metrics
- **Risk Level**: LOW/MEDIUM/HIGH based on multiple risk factors
- **Strengths/Weaknesses**: Automated identification of key business factors

### Decision Matrix
- **Overall Score**: Weighted combination of all analysis components
- **Final Decision**: BUY/HOLD/SELL with confidence level
- **Reasoning**: Detailed explanation of decision factors

## 🔧 Configuration

Environment variables (optional):
- `RISK_FREE_RATE_INR`: Risk-free rate for valuation (default: 7%)
- `EQUITY_RISK_PREMIUM`: Equity risk premium (default: 5%)
- `DEFAULT_DIV_GROWTH`: Default dividend growth rate (default: 4%)

## 📝 Notes

- **Data Sources**: Uses yfinance for price and fundamental data
- **FII Data**: Currently uses mock data for demonstration (can be extended to real FII data sources)
- **Educational Purpose**: Treat outputs as educational and perform additional due diligence
- **NSE Tickers**: Use `.NS` suffix for NSE stocks (e.g., `RELIANCE.NS`)

## 🚀 Future Enhancements

- Real-time FII data integration
- Additional technical indicators
- Sector-specific analysis
- Backtesting capabilities
- Export functionality for reports
