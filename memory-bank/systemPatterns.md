# System Patterns - SMA MVP (India)

## Architecture Overview

### High-Level Architecture
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Streamlit     │    │   Analysis      │    │   Data Layer    │
│   Frontend      │◄──►│   Engine        │◄──►│   (yfinance +   │
│   (Dashboard)   │    │   (Core Logic)  │    │    APIs)        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Visualization │    │   Decision      │    │   Database      │
│   (Plotly)      │    │   Matrix        │    │   (SQLite)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Component Relationships

#### Data Flow Pattern
1. **Data Ingestion**: yfinance → SQLite → Analysis Engine
2. **Analysis Pipeline**: Raw Data → Metrics Calculation → Signal Generation → Decision Matrix
3. **Presentation Layer**: Analysis Results → Visualization → User Dashboard

#### Analysis Pipeline Pattern
```
Input Symbol → Data Fetching → Valuation Analysis → FII Analysis → Business Analysis → Decision Matrix → Final Recommendation
```

## Key Technical Decisions

### 1. Valuation Methodology
**Decision**: Hybrid DDM + Fair P/E approach
**Rationale**: 
- DDM for dividend-paying stocks (more accurate)
- Fair P/E fallback for non-dividend stocks
- Ensures coverage for all stock types

**Implementation Pattern**:
```python
def intrinsic_value(symbol, price, eps_ttm, beta, last_dividend):
    ke = estimate_ke(beta)  # Risk-adjusted required return
    g = infer_div_growth(symbol)  # Growth rate from historical data
    
    ddm_res = ddm_gordon(last_dividend, g, ke)
    pe_res = intrinsic_via_pe(eps_ttm, ke, g)
    
    # Ensemble approach: prefer DDM if valid, else P/E
    return ddm_res if valid else pe_res
```

### 2. FII Analysis Framework
**Decision**: Categorical analysis with trend detection
**Rationale**: 
- FII investment > 7.5% threshold for categorization
- Trend analysis using linear regression
- Arrow notation for visual clarity

**Implementation Pattern**:
```python
# FII Categories
FII +ve ↑: FII > 7.5% + increasing trend
FII +ve ↓: FII > 7.5% + decreasing trend  
FII -ve ↑: FII < 7.5% + increasing trend
FII -ve ↓: FII < 7.5% + decreasing trend
```

### 3. Business Analysis Scoring
**Decision**: Weighted scoring system (0-100 scale)
**Rationale**:
- Multiple financial metrics with different weights
- Standardized scoring for comparison
- Risk-adjusted recommendations

**Scoring Weights**:
- Debt-to-Equity: 20 points (lower is better)
- Current Ratio: 15 points (1.5-3.0 optimal)
- ROE: 15 points (higher is better)
- Operating Margin: 15 points (higher is better)
- Interest Coverage: 15 points (higher is better)
- Free Cash Flow: 10 points (positive is good)
- Cash Flow Growth: 10 points (positive growth is good)

### 4. Decision Matrix Integration
**Decision**: Weighted combination of all analysis components
**Rationale**:
- Valuation: 40% weight (primary factor)
- FII Analysis: 30% weight (institutional confidence)
- Business Analysis: 30% weight (fundamental strength)

**Risk Override Pattern**:
- HIGH risk stocks → Always HOLD regardless of score
- Score ≥ 70 → BUY (if not high risk)
- Score 40-69 → HOLD
- Score < 40 → SELL

## Design Patterns in Use

### 1. Data Access Pattern
**Repository Pattern**: Centralized data access through ingestion module
```python
# Single point of data access
from src.data.ingestion import fetch_daily_history, get_last_close
from src.data.indian_data import fetch_indian_shareholding
```

### 2. Analysis Pipeline Pattern
**Chain of Responsibility**: Each analysis component processes data independently
```python
# Modular analysis components
basic_signal = simple_signal(price, intrinsic_value)
fii_analysis = analyze_fii_investment(fii_data)
business_analysis = analyze_business(company_info)
comprehensive_signal = create_comprehensive_signal(...)
```

### 3. Result Object Pattern
**Data Classes**: Structured results for each analysis component
```python
@dataclass
class ValuationResult:
    intrinsic_value: Optional[float]
    method: str
    details: dict

@dataclass
class FIIAnalysisResult:
    fii_percentage: Optional[float]
    trend: str
    category: str
    arrow: str
    confidence: float
```

### 4. Configuration Pattern
**Environment Variables**: Externalized configuration
```python
RISK_FREE = float(os.getenv("RISK_FREE_RATE_INR", 0.07))
EQUITY_RISK_PREMIUM = float(os.getenv("EQUITY_RISK_PREMIUM", 0.05))
DEFAULT_DIV_GROWTH = float(os.getenv("DEFAULT_DIV_GROWTH", 0.04))
```

## Critical Implementation Paths

### 1. Data Ingestion Path
```
Symbol Input → ensure_symbol_suffix() → yfinance.Ticker → fetch_daily_history() → SQLite Storage
```

### 2. Valuation Calculation Path
```
Price Data → estimate_ke() → infer_div_growth() → ddm_gordon() OR intrinsic_via_pe() → ValuationResult
```

### 3. Signal Generation Path
```
ValuationResult → simple_signal() → SignalOutput → Decision Matrix → Final Recommendation
```

### 4. Visualization Path
```
Analysis Results → Plotly Charts → Streamlit Dashboard → User Interface
```

## Error Handling Patterns

### 1. Graceful Degradation
- Missing data → Default values or "N/A" display
- API failures → Fallback to cached data
- Invalid inputs → Clear error messages

### 2. Data Validation
- Price validation: Changes < 20% from previous day
- Volume validation: > 0 for trading days
- FII data validation: Total holdings ≈ 100%

### 3. Confidence Scoring
- Data availability affects confidence levels
- Multiple data sources increase reliability
- Historical data quality impacts analysis confidence

## Performance Patterns

### 1. Caching Strategy
- SQLite database for price data persistence
- Session-based caching for analysis results
- API rate limiting to prevent blocking

### 2. Lazy Loading
- Data fetched only when needed
- Analysis components loaded on demand
- Charts rendered only when visible

### 3. Batch Processing
- Multiple stocks analyzed in sequence
- Portfolio analysis processes all stocks together
- Database operations batched for efficiency

## Security Patterns

### 1. Input Sanitization
- Symbol validation and normalization
- SQL injection prevention through SQLAlchemy
- XSS prevention in Streamlit components

### 2. API Security
- Rate limiting for external API calls
- Error message sanitization
- No sensitive data in logs

### 3. Data Privacy
- No user data storage beyond analysis results
- No personal information collection
- Analysis results not persisted permanently
