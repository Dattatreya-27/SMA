import os
import sys
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import yfinance as yf

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data.ingestion import ensure_symbol_suffix, fetch_daily_history, get_last_close
from src.data.indian_data import fetch_indian_shareholding, format_shareholding_data
from src.valuation.basic import intrinsic_value
from src.signals.rules import simple_signal

st.set_page_config(page_title="SMA MVP - India", layout="wide")

st.sidebar.title("SMA MVP (India)")
user_symbol = st.sidebar.text_input("Ticker (e.g., RELIANCE or RELIANCE.NS)", value="RELIANCE")
period = st.sidebar.selectbox("History", options=["1y", "3y", "5y", "max"], index=1)

col_a, col_b, col_c = st.columns([2, 2, 2])

if user_symbol:
    symbol = ensure_symbol_suffix(user_symbol.strip().upper())
    with st.spinner("Fetching data and performing comprehensive analysis..."):
        # Basic data
        hist = fetch_daily_history(symbol, period=period)
        price = get_last_close(symbol)
        info = yf.Ticker(symbol).info or {}
        eps_ttm = info.get("trailingEps") or info.get("trailingEps", None)
        beta = info.get("beta")
        last_div = None
        try:
            divs = yf.Ticker(symbol).dividends
            if divs is not None and len(divs) > 0:
                last_div = float(divs.iloc[-1])
        except Exception:
            pass

        # Basic valuation
        val = intrinsic_value(symbol, price=price, eps_ttm=eps_ttm, beta=beta, last_dividend=last_div)
        basic_sig = simple_signal(price, val.intrinsic_value)

    st.title(f"{symbol} - Stock Analysis")

    # Top KPIs
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Last Close", f"₹{price:,.2f}" if price else "-")
    with col2:
        st.metric("Intrinsic Value", f"₹{val.intrinsic_value:,.2f}" if val.intrinsic_value else "-", help=f"Method: {val.method}")
    with col3:
        mp = basic_sig.mispricing_pct * 100 if basic_sig.mispricing_pct is not None else None
        st.metric("Mispricing", f"{mp:.1f}%" if mp is not None else "-", help="(IV - Price) / Price")

    # Decision Section
    st.subheader("🎯 Investment Decision")
    decision_col1, decision_col2, decision_col3 = st.columns([1, 2, 1])
    
    with decision_col2:
        if basic_sig.label == "BUY":
            st.success(f"🟢 {basic_sig.label}")
        elif basic_sig.label == "SELL":
            st.error(f"🔴 {basic_sig.label}")
        else:
            st.info(f"🟡 {basic_sig.label}")

    # Decision Reasoning
    st.subheader("📊 Decision Reasoning")
    if val.intrinsic_value and price:
        mispricing = (val.intrinsic_value - price) / price * 100
        if mispricing > 15:
            st.write("✅ Stock is significantly undervalued (>15%)")
        elif mispricing > 0:
            st.write("📊 Stock appears undervalued")
        elif mispricing > -10:
            st.write("📊 Stock appears fairly valued")
        else:
            st.write("⚠️ Stock appears overvalued")
        
        st.write(f"• Current Price: ₹{price:,.2f}")
        st.write(f"• Intrinsic Value: ₹{val.intrinsic_value:,.2f}")
        st.write(f"• Valuation Method: {val.method}")
    else:
        st.write("⚠️ Insufficient data for complete analysis")

    # Charts Section
    st.subheader("📈 Charts & Visualizations")
    
    # Price Chart
    if hist is not None and not hist.empty:
        fig_price = go.Figure()
        fig_price.add_trace(
            go.Candlestick(
                x=hist["date"],
                open=hist["open"], high=hist["high"], low=hist["low"], close=hist["close"], 
                name="Price"
            )
        )
        if val.intrinsic_value:
            fig_price.add_hline(y=val.intrinsic_value, line_color="green", line_dash="dash", 
                              annotation_text="Intrinsic Value")
        fig_price.update_layout(title="Price Chart with Intrinsic Value", height=400)
        st.plotly_chart(fig_price, use_container_width=True)
    
    # Shareholding Pattern Chart
    st.subheader("👥 Shareholding Pattern Analysis")
    
    # Try to get real shareholding data from Indian sources
    try:
        # First try yfinance (works for some stocks)
        ticker = yf.Ticker(symbol)
        major_holders = ticker.major_holders
        institutional_holders = ticker.institutional_holders
        
        # Check if we have valid data from yfinance
        has_major_data = major_holders is not None and not major_holders.empty
        has_institutional_data = institutional_holders is not None and not institutional_holders.empty
        
        # If yfinance doesn't have data, try Indian data sources
        if not has_major_data and not has_institutional_data:
            st.info("🔄 Fetching data from Indian sources...")
            indian_data = fetch_indian_shareholding(symbol)
            
            if indian_data:
                formatted_data = format_shareholding_data(indian_data)
                if formatted_data:
                    st.success(f"✅ Data retrieved from {formatted_data['source']}")
                    # Process the Indian data
                    major_holders_clean = formatted_data.get('major_holders', [])
                    institutional_holders_clean = formatted_data.get('institutional_holders', [])
                    has_major_data = len(major_holders_clean) > 0
                    has_institutional_data = len(institutional_holders_clean) > 0
                else:
                    has_major_data = False
                    has_institutional_data = False
            else:
                has_major_data = False
                has_institutional_data = False
        
        if has_major_data or has_institutional_data:
            # Process major holders data
            major_holders_clean = []
            for _, row in major_holders.iterrows():
                if len(row) >= 2:
                    value = row.iloc[0]
                    if isinstance(value, str) and '%' in value:
                        try:
                            percentage = float(value.replace('%', ''))
                            holder_name = row.iloc[1] if len(row) > 1 else "Unknown"
                            major_holders_clean.append({
                                'name': holder_name,
                                'percentage': percentage,
                                'type': 'Major Holder'
                            })
                        except:
                            continue
            
            # Process institutional holders data
            institutional_holders_clean = []
            if institutional_holders is not None and not institutional_holders.empty:
                for _, row in institutional_holders.iterrows():
                    if len(row) >= 2:
                        try:
                            percentage = float(row.iloc[1]) if pd.notna(row.iloc[1]) else 0
                            holder_name = row.iloc[0] if pd.notna(row.iloc[0]) else "Unknown"
                            institutional_holders_clean.append({
                                'name': holder_name,
                                'percentage': percentage,
                                'type': 'Institutional'
                            })
                        except:
                            continue
            
            # Create shareholding visualization
            col_share1, col_share2 = st.columns(2)
            
            with col_share1:
                # Major Holders Pie Chart
                if major_holders_clean:
                    major_df = pd.DataFrame(major_holders_clean)
                    fig_major = px.pie(
                        major_df, 
                        values='percentage', 
                        names='name',
                        title="Major Shareholders Distribution",
                        color_discrete_sequence=px.colors.qualitative.Set3
                    )
                    fig_major.update_traces(textposition='inside', textinfo='percent+label')
                    fig_major.update_layout(height=400)
                    st.plotly_chart(fig_major, use_container_width=True)
                else:
                    st.info("Major shareholders data not available")
            
            with col_share2:
                # Institutional Holders Bar Chart
                if institutional_holders_clean:
                    inst_df = pd.DataFrame(institutional_holders_clean)
                    # Show top 10 institutional holders
                    inst_df_top = inst_df.nlargest(10, 'percentage')
                    
                    fig_inst = px.bar(
                        inst_df_top,
                        x='percentage',
                        y='name',
                        orientation='h',
                        title="Top 10 Institutional Holders",
                        color='percentage',
                        color_continuous_scale='Blues'
                    )
                    fig_inst.update_layout(height=400, yaxis={'categoryorder':'total ascending'})
                    st.plotly_chart(fig_inst, use_container_width=True)
                else:
                    st.info("Institutional holders data not available")
            
            # Shareholding Analysis Summary
            st.subheader("📊 Shareholding Analysis")
            
            col_analysis1, col_analysis2, col_analysis3 = st.columns(3)
            
            with col_analysis1:
                st.write("**🏢 Promoter Holdings:**")
                promoter_holdings = 0
                for holder in major_holders_clean:
                    if any(keyword in holder['name'].lower() for keyword in ['promoter', 'founder', 'family', 'group']):
                        promoter_holdings += holder['percentage']
                        st.write(f"• {holder['name']}: {holder['percentage']:.1f}%")
                
                if promoter_holdings == 0:
                    st.write("• Promoter data not clearly identified")
                else:
                    if promoter_holdings > 50:
                        st.success(f"**Total: {promoter_holdings:.1f}%** - Strong promoter control")
                    elif promoter_holdings > 25:
                        st.info(f"**Total: {promoter_holdings:.1f}%** - Moderate promoter control")
                    else:
                        st.warning(f"**Total: {promoter_holdings:.1f}%** - Low promoter control")
            
            with col_analysis2:
                st.write("**🏛️ Institutional Holdings:**")
                total_institutional = sum(holder['percentage'] for holder in institutional_holders_clean)
                if total_institutional > 0:
                    st.write(f"• **Total Institutional:** {total_institutional:.1f}%")
                    if total_institutional > 30:
                        st.success("High institutional confidence")
                    elif total_institutional > 15:
                        st.info("Moderate institutional interest")
                    else:
                        st.warning("Low institutional interest")
                    
                    # Show top 3 institutional holders
                    if institutional_holders_clean:
                        st.write("**Top 3 Institutions:**")
                        for i, holder in enumerate(sorted(institutional_holders_clean, key=lambda x: x['percentage'], reverse=True)[:3]):
                            st.write(f"{i+1}. {holder['name']}: {holder['percentage']:.1f}%")
                else:
                    st.write("• Institutional data not available")
            
            with col_analysis3:
                st.write("**📈 Public Holdings:**")
                total_major = sum(holder['percentage'] for holder in major_holders_clean)
                public_holdings = 100 - total_major - total_institutional
                
                if public_holdings > 0:
                    st.write(f"• **Public Float:** {public_holdings:.1f}%")
                    if public_holdings > 50:
                        st.success("High public participation")
                    elif public_holdings > 25:
                        st.info("Moderate public participation")
                    else:
                        st.warning("Low public participation")
                else:
                    st.write("• Public holdings data not available")
            
            # Shareholding Quality Assessment
            st.write("**🎯 Shareholding Quality Assessment:**")
            
            quality_indicators = []
            
            # Promoter holding assessment
            if promoter_holdings > 0:
                if 25 <= promoter_holdings <= 60:
                    quality_indicators.append("✅ Optimal promoter holding (25-60%)")
                elif promoter_holdings > 60:
                    quality_indicators.append("⚠️ High promoter concentration (may reduce liquidity)")
                else:
                    quality_indicators.append("⚠️ Low promoter holding (may indicate weak commitment)")
            
            # Institutional holding assessment
            if total_institutional > 0:
                if total_institutional > 20:
                    quality_indicators.append("✅ Strong institutional backing")
                elif total_institutional > 10:
                    quality_indicators.append("📊 Moderate institutional interest")
                else:
                    quality_indicators.append("⚠️ Low institutional interest")
            
            # Public float assessment
            if public_holdings > 0:
                if public_holdings > 40:
                    quality_indicators.append("✅ Good public float (high liquidity)")
                elif public_holdings > 20:
                    quality_indicators.append("📊 Adequate public float")
                else:
                    quality_indicators.append("⚠️ Low public float (may impact liquidity)")
            
            # Concentration risk assessment
            top_5_holdings = sum(sorted([h['percentage'] for h in major_holders_clean + institutional_holders_clean], reverse=True)[:5])
            if top_5_holdings > 80:
                quality_indicators.append("⚠️ High concentration risk (top 5 hold >80%)")
            elif top_5_holdings > 60:
                quality_indicators.append("📊 Moderate concentration (top 5 hold 60-80%)")
            else:
                quality_indicators.append("✅ Well-diversified holdings")
            
            for indicator in quality_indicators:
                st.write(indicator)
            
            # Investment Implications
            st.write("**💡 Investment Implications:**")
            
            implications = []
            
            if promoter_holdings > 50:
                implications.append("• High promoter control may provide stability but could limit minority shareholder influence")
            elif promoter_holdings < 25:
                implications.append("• Low promoter holding may indicate weak commitment or potential for management changes")
            
            if total_institutional > 30:
                implications.append("• Strong institutional backing suggests professional analysis and confidence")
            elif total_institutional < 10:
                implications.append("• Low institutional interest may indicate concerns or limited coverage")
            
            if public_holdings < 25:
                implications.append("• Low public float may lead to higher volatility and liquidity issues")
            
            if top_5_holdings > 70:
                implications.append("• High concentration risk - price movements may be influenced by few large holders")
            
            for implication in implications:
                st.write(implication)
                
        else:
            # No mock data - show proper data source integration
            st.warning("⚠️ Shareholding data not available from yfinance for Indian stocks")
            
            # Show data source integration options
            st.subheader("📊 Real Data Sources for Indian Stocks")
            
            col_data1, col_data2 = st.columns(2)
            
            with col_data1:
                st.write("**🏛️ Official Sources:**")
                st.write("• **NSE Official**: https://www.nseindia.com/")
                st.write("• **BSE Official**: https://www.bseindia.com/")
                st.write("• **SEBI Filings**: https://www.sebi.gov.in/")
                st.write("• **Company Annual Reports**")
            
            with col_data2:
                st.write("**🔌 API Integration Options:**")
                st.write("• **MoneyControl API**: Real-time data")
                st.write("• **Screener.in API**: Detailed analysis")
                st.write("• **Alpha Vantage**: Global + Indian data")
                st.write("• **Financial Modeling Prep**: Comprehensive data")
            
            # Show implementation status
            st.subheader("🚧 Implementation Status")
            st.info("**Next Steps for Production:**")
            st.write("1. **Integrate NSE/BSE APIs** for real shareholding data")
            st.write("2. **Add data caching** to reduce API calls")
            st.write("3. **Implement data validation** and error handling")
            st.write("4. **Add data freshness indicators**")
            
            # Educational content about shareholding analysis
            st.subheader("📚 Understanding Shareholding Patterns")
            
            col_edu1, col_edu2 = st.columns(2)
            
            with col_edu1:
                st.write("**🏢 Why Shareholding Matters:**")
                st.write("• **Promoter Holdings**: Shows management commitment")
                st.write("• **Institutional Holdings**: Indicates professional confidence")
                st.write("• **Public Float**: Affects liquidity and volatility")
                st.write("• **Concentration Risk**: High concentration = higher volatility")
            
            with col_edu2:
                st.write("**📊 Ideal Shareholding Pattern:**")
                st.write("• **Promoters**: 25-60% (balanced control)")
                st.write("• **Institutions**: 20-40% (professional backing)")
                st.write("• **Public**: 30-50% (good liquidity)")
                st.write("• **Top 5**: <70% (diversified holdings)")
            
            # Skip the rest of the shareholding analysis since we don't have real data
            # Continue with other analysis sections
            
    except Exception as e:
        st.error(f"Error fetching shareholding data: {str(e)}")
        st.info("This may be due to data limitations or API restrictions")
        
        # Show educational content about shareholding analysis
        st.subheader("📚 Understanding Shareholding Patterns")
        
        col_edu1, col_edu2 = st.columns(2)
        
        with col_edu1:
            st.write("**🏢 Why Shareholding Matters:**")
            st.write("• **Promoter Holdings**: Shows management commitment")
            st.write("• **Institutional Holdings**: Indicates professional confidence")
            st.write("• **Public Float**: Affects liquidity and volatility")
            st.write("• **Concentration Risk**: High concentration = higher volatility")
        
        with col_edu2:
            st.write("**📊 Ideal Shareholding Pattern:**")
            st.write("• **Promoters**: 25-60% (balanced control)")
            st.write("• **Institutions**: 20-40% (professional backing)")
            st.write("• **Public**: 30-50% (good liquidity)")
            st.write("• **Top 5**: <70% (diversified holdings)")
        
        st.write("**💡 For Real Data:**")
        st.write("• Use NSE/BSE official websites")
        st.write("• Integrate with financial data APIs (MoneyControl, Screener.in)")
        st.write("• Consider paid data providers (Bloomberg, Refinitiv)")
        st.write("• Check company annual reports for detailed shareholding")

    # Additional analysis charts can be added here

    # Detailed Analysis Tabs
    tab1, tab2, tab3 = st.tabs(["💰 Valuation", "📋 Company Data", "📊 Technical Analysis"])
    
    with tab1:
        st.subheader("💰 Valuation Analysis")
        
        # Valuation Method Explanation
        col_val1, col_val2 = st.columns(2)
        
        with col_val1:
            st.write("**📊 Valuation Method:**")
            if val.method == "DDM":
                st.success("**Dividend Discount Model**")
                st.write("Used because the company pays regular dividends")
                st.write(f"• Last Dividend: ₹{val.details.get('last_div', 'N/A'):.2f}")
                st.write(f"• Growth Rate: {val.details.get('g', 0)*100:.1f}% per year")
                st.write(f"• Required Return: {val.details.get('ke', 0)*100:.1f}% per year")
            else:
                st.info("**Fair P/E Method**")
                st.write("Used because company doesn't pay dividends or insufficient data")
                st.write(f"• Trailing EPS: ₹{val.details.get('eps_ttm', 'N/A'):.2f}")
                st.write(f"• Fair P/E Ratio: {val.details.get('fair_pe', 'N/A'):.1f}x")
                st.write(f"• Growth Rate: {val.details.get('g', 0)*100:.1f}% per year")
        
        with col_val2:
            st.write("**🎯 Valuation Summary:**")
            if val.intrinsic_value and price:
                mispricing = (val.intrinsic_value - price) / price * 100
                if mispricing > 15:
                    st.success(f"**Undervalued by {mispricing:.1f}%**")
                    st.write("Stock appears significantly undervalued")
                elif mispricing < -10:
                    st.error(f"**Overvalued by {abs(mispricing):.1f}%**")
                    st.write("Stock appears overvalued")
                else:
                    st.info(f"**Fairly valued ({mispricing:+.1f}%)**")
                    st.write("Stock appears reasonably priced")
            
            st.write(f"• Current Price: ₹{price:,.2f}")
            st.write(f"• Intrinsic Value: ₹{val.intrinsic_value:,.2f}")
        
        # Key Assumptions
        st.write("**⚙️ Key Assumptions:**")
        col_ass1, col_ass2, col_ass3 = st.columns(3)
        
        with col_ass1:
            st.write("**Risk-Free Rate:**")
            st.write(f"{val.details.get('ke', 0)*100 - 5:.1f}%")
            st.caption("10-year Indian government bond yield")
        
        with col_ass2:
            st.write("**Equity Risk Premium:**")
            st.write("5.0%")
            st.caption("Additional return for stock market risk")
        
        with col_ass3:
            st.write("**Growth Rate:**")
            st.write(f"{val.details.get('g', 0)*100:.1f}%")
            st.caption("Expected annual growth (from historical data)")
        
        # Valuation Quality Indicators
        st.write("**📈 Valuation Quality:**")
        quality_score = 0
        quality_factors = []
        
        if val.method == "DDM" and val.details.get('last_div', 0) > 0:
            quality_score += 40
            quality_factors.append("✅ Has dividend history")
        else:
            quality_factors.append("⚠️ No dividend data")
        
        if val.details.get('eps_ttm', 0) > 0:
            quality_score += 30
            quality_factors.append("✅ Has earnings data")
        else:
            quality_factors.append("❌ No earnings data")
        
        if val.details.get('ke', 0) > 0:
            quality_score += 20
            quality_factors.append("✅ Risk assessment available")
        else:
            quality_factors.append("⚠️ Using default risk assumptions")
        
        if val.details.get('g', 0) > 0:
            quality_score += 10
            quality_factors.append("✅ Growth rate calculated")
        else:
            quality_factors.append("⚠️ Using default growth rate")
        
        # Display quality score
        if quality_score >= 80:
            st.success(f"**High Quality ({quality_score}/100)** - Reliable valuation")
        elif quality_score >= 60:
            st.warning(f"**Medium Quality ({quality_score}/100)** - Reasonable valuation")
        else:
            st.error(f"**Low Quality ({quality_score}/100)** - Use with caution")
        
        for factor in quality_factors:
            st.write(factor)
        
        # Investment Recommendation
        st.write("**💡 Investment Insight:**")
        if val.intrinsic_value and price:
            if mispricing > 20:
                st.success("**Strong Buy Opportunity** - Significant undervaluation detected")
            elif mispricing > 10:
                st.info("**Buy Consideration** - Stock appears undervalued")
            elif mispricing < -20:
                st.error("**Avoid/Reduce** - Stock appears significantly overvalued")
            elif mispricing < -10:
                st.warning("**Caution** - Stock may be overvalued")
            else:
                st.info("**Hold** - Stock appears fairly valued")
        
        # Raw details (collapsible)
        with st.expander("🔧 Technical Details (for advanced users)"):
            st.json(val.details)
    
    with tab2:
        st.subheader("🏢 Company Information")
        
        # Company Overview
        col_comp1, col_comp2 = st.columns(2)
        
        with col_comp1:
            st.write("**📋 Basic Information:**")
            st.write(f"• **Company:** {info.get('longName', 'N/A')}")
            st.write(f"• **Sector:** {info.get('sector', 'N/A')}")
            st.write(f"• **Industry:** {info.get('industry', 'N/A')}")
            st.write(f"• **Market Cap:** ₹{info.get('marketCap', 0):,.0f}" if info.get('marketCap') else "• **Market Cap:** N/A")
        
        with col_comp2:
            st.write("**📊 Key Ratios:**")
            pe_ratio = info.get('trailingPE')
            if pe_ratio:
                st.write(f"• **P/E Ratio:** {pe_ratio:.1f}x")
                if pe_ratio < 15:
                    st.caption("✅ Reasonable valuation")
                elif pe_ratio > 25:
                    st.caption("⚠️ High valuation")
                else:
                    st.caption("📊 Moderate valuation")
            else:
                st.write("• **P/E Ratio:** N/A")
            
            forward_pe = info.get('forwardPE')
            if forward_pe:
                st.write(f"• **Forward P/E:** {forward_pe:.1f}x")
                if forward_pe < pe_ratio:
                    st.caption("📈 Earnings expected to grow")
                elif forward_pe > pe_ratio:
                    st.caption("📉 Earnings expected to decline")
            else:
                st.write("• **Forward P/E:** N/A")
        
        # Financial Health
        st.write("**💪 Financial Health:**")
        col_fin1, col_fin2, col_fin3 = st.columns(3)
        
        with col_fin1:
            st.write("**Profitability:**")
            roe = info.get('returnOnEquity')
            if roe:
                st.write(f"• ROE: {roe*100:.1f}%")
                if roe > 0.15:
                    st.caption("✅ Strong profitability")
                elif roe > 0.10:
                    st.caption("📊 Good profitability")
                else:
                    st.caption("⚠️ Weak profitability")
            else:
                st.write("• ROE: N/A")
            
            op_margin = info.get('operatingMargins')
            if op_margin:
                st.write(f"• Operating Margin: {op_margin*100:.1f}%")
            else:
                st.write("• Operating Margin: N/A")
        
        with col_fin2:
            st.write("**Liquidity & Leverage:**")
            debt_equity = info.get('debtToEquity')
            if debt_equity:
                st.write(f"• Debt/Equity: {debt_equity:.2f}")
                if debt_equity < 0.5:
                    st.caption("✅ Low debt")
                elif debt_equity < 1.0:
                    st.caption("📊 Moderate debt")
                else:
                    st.caption("⚠️ High debt")
            else:
                st.write("• Debt/Equity: N/A")
            
            current_ratio = info.get('currentRatio')
            if current_ratio:
                st.write(f"• Current Ratio: {current_ratio:.2f}")
                if current_ratio > 2.0:
                    st.caption("✅ Strong liquidity")
                elif current_ratio > 1.0:
                    st.caption("📊 Adequate liquidity")
                else:
                    st.caption("⚠️ Poor liquidity")
            else:
                st.write("• Current Ratio: N/A")
        
        with col_fin3:
            st.write("**Risk Profile:**")
            beta = info.get('beta')
            if beta:
                st.write(f"• Beta: {beta:.2f}")
                if beta < 0.8:
                    st.caption("✅ Low volatility")
                elif beta < 1.2:
                    st.caption("📊 Market-like volatility")
                else:
                    st.caption("⚠️ High volatility")
            else:
                st.write("• Beta: N/A")
            
            fcf = info.get('freeCashflow')
            if fcf:
                fcf_cr = fcf / 10000000  # Convert to crores
                st.write(f"• Free Cash Flow: ₹{fcf_cr:,.0f} Cr")
                if fcf > 0:
                    st.caption("✅ Positive cash flow")
                else:
                    st.caption("⚠️ Negative cash flow")
            else:
                st.write("• Free Cash Flow: N/A")
        
        # Earnings Information
        st.write("**💰 Earnings Information:**")
        col_earn1, col_earn2 = st.columns(2)
        
        with col_earn1:
            eps_ttm = info.get('trailingEps')
            if eps_ttm:
                st.write(f"• **Trailing EPS:** ₹{eps_ttm:.2f}")
                if eps_ttm > 0:
                    st.caption("✅ Profitable company")
                else:
                    st.caption("❌ Loss-making company")
            else:
                st.write("• **Trailing EPS:** N/A")
        
        with col_earn2:
            profit_margin = info.get('profitMargins')
            if profit_margin:
                st.write(f"• **Profit Margin:** {profit_margin*100:.1f}%")
                if profit_margin > 0.10:
                    st.caption("✅ High profitability")
                elif profit_margin > 0.05:
                    st.caption("📊 Good profitability")
                else:
                    st.caption("⚠️ Low profitability")
            else:
                st.write("• **Profit Margin:** N/A")
        
        # Investment Summary
        st.write("**🎯 Quick Assessment:**")
        assessment_points = []
        
        if pe_ratio and pe_ratio < 15:
            assessment_points.append("✅ Reasonable P/E ratio")
        elif pe_ratio and pe_ratio > 25:
            assessment_points.append("⚠️ High P/E ratio")
        
        if roe and roe > 0.15:
            assessment_points.append("✅ Strong return on equity")
        elif roe and roe < 0.10:
            assessment_points.append("⚠️ Weak return on equity")
        
        if debt_equity and debt_equity < 0.5:
            assessment_points.append("✅ Low debt levels")
        elif debt_equity and debt_equity > 1.0:
            assessment_points.append("⚠️ High debt levels")
        
        if beta and beta < 0.8:
            assessment_points.append("✅ Low volatility")
        elif beta and beta > 1.2:
            assessment_points.append("⚠️ High volatility")
        
        if assessment_points:
            for point in assessment_points:
                st.write(point)
        else:
            st.write("⚠️ Limited data available for assessment")
        
        # Raw data (collapsible)
        with st.expander("🔧 Raw Data (for technical analysis)"):
            slim = {k: info.get(k) for k in ["longName", "sector", "industry", "trailingPE", "forwardPE", 
                                           "trailingEps", "beta", "marketCap", "debtToEquity", "currentRatio",
                                           "returnOnEquity", "operatingMargins", "profitMargins", "freeCashflow"]}
            st.json(slim)
    
    with tab3:
        st.subheader("📊 Technical Analysis")
        st.write("**Basic Technical Indicators:**")
        
        if hist is not None and not hist.empty:
            # Calculate basic technical indicators
            hist['SMA_20'] = hist['close'].rolling(window=20).mean()
            hist['SMA_50'] = hist['close'].rolling(window=50).mean()
            hist['RSI'] = 50  # Placeholder for RSI calculation
            
            # Price vs Moving Averages
            fig_tech = go.Figure()
            fig_tech.add_trace(go.Scatter(x=hist['date'], y=hist['close'], name='Price', line=dict(color='blue')))
            fig_tech.add_trace(go.Scatter(x=hist['date'], y=hist['SMA_20'], name='SMA 20', line=dict(color='orange')))
            fig_tech.add_trace(go.Scatter(x=hist['date'], y=hist['SMA_50'], name='SMA 50', line=dict(color='red')))
            
            if val.intrinsic_value:
                fig_tech.add_hline(y=val.intrinsic_value, line_color="green", line_dash="dash", 
                                  annotation_text="Intrinsic Value")
            
            fig_tech.update_layout(title="Price with Moving Averages", height=400)
            st.plotly_chart(fig_tech, use_container_width=True)
            
            # Technical indicators summary
            col_tech1, col_tech2 = st.columns(2)
            with col_tech1:
                current_price = hist['close'].iloc[-1]
                sma_20 = hist['SMA_20'].iloc[-1]
                sma_50 = hist['SMA_50'].iloc[-1]
                
                st.write("**Moving Average Analysis:**")
                if current_price > sma_20 > sma_50:
                    st.success("✅ Bullish trend (Price > SMA20 > SMA50)")
                elif current_price < sma_20 < sma_50:
                    st.error("❌ Bearish trend (Price < SMA20 < SMA50)")
                else:
                    st.info("📊 Mixed signals")
                
                st.write(f"• Current Price: ₹{current_price:.2f}")
                st.write(f"• SMA 20: ₹{sma_20:.2f}")
                st.write(f"• SMA 50: ₹{sma_50:.2f}")
            
            with col_tech2:
                st.write("**Price Action:**")
                price_change = ((current_price - hist['close'].iloc[-2]) / hist['close'].iloc[-2]) * 100
                if price_change > 0:
                    st.success(f"📈 Up {price_change:.2f}% today")
                else:
                    st.error(f"📉 Down {abs(price_change):.2f}% today")
                
                high_52w = hist['high'].max()
                low_52w = hist['low'].min()
                st.write(f"• 52W High: ₹{high_52w:.2f}")
                st.write(f"• 52W Low: ₹{low_52w:.2f}")
        else:
            st.warning("Price data not available for technical analysis")

else:
    st.title("SMA MVP - India")
    st.write("Enter a ticker symbol in the sidebar to begin analysis.")
    st.write("**Supported formats:** RELIANCE, TCS, HDFCBANK (or add .NS suffix)")
    st.write("**Features:**")
    st.write("• ✅ Real-time price data")
    st.write("• ✅ Intrinsic value calculation (DDM + P/E)")
    st.write("• ✅ Buy/Sell/Hold recommendations")
    st.write("• ✅ Technical analysis with moving averages")
    st.write("• ✅ Company financial health assessment")
    st.write("• 🔄 Shareholding pattern (coming soon with real data APIs)")
