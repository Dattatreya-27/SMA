import os
import sys
from datetime import datetime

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
from src.analysis.cash_flow import calculate_cash_flow_metrics, analyze_cash_flow_patterns, generate_cash_flow_summary
from src.analysis.debt import calculate_debt_metrics, analyze_debt_structure, generate_debt_summary
from src.analysis.investment import calculate_investment_metrics, analyze_investment_patterns, generate_investment_summary
from src.validation.data_validator import validate_company_data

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

        # Basic valuation with enhanced DCF method
        val = intrinsic_value(symbol, price=price, eps_ttm=eps_ttm, beta=beta, last_dividend=last_div, company_info=info)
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

    # Decision Reasoning with Legend
    st.subheader("📊 Decision Reasoning")
    
    # Add legend sidebar
    with st.sidebar:
        st.write("---")
        st.subheader("📖 Quick Legend")
        st.write("**Intrinsic Value**: What the company is actually worth")
        st.write("**Current Price**: What market is paying right now")
        st.write("**Mispricing**: How much over/under valued")
        st.write("**DCF**: Discounted Cash Flow (most accurate)")
        st.write("**DDM**: Dividend Discount Model")
        st.write("**Fair P/E**: Price-to-Earnings method")
        st.write("---")
    
    if val.intrinsic_value and price:
        mispricing = (val.intrinsic_value - price) / price * 100
        
        # Create visual decision card
        col_decision1, col_decision2 = st.columns([2, 1])
        
        with col_decision1:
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
        
        with col_decision2:
            st.write("**📈 Value Analysis:**")
            st.write(f"• **Gap**: ₹{abs(val.intrinsic_value - price):,.2f}")
            st.write(f"• **Percentage**: {mispricing:+.1f}%")
            if val.method == "DCF":
                st.write(f"• **FCF per Share**: ₹{val.details.get('free_cash_flow', 0):,.2f}")
                st.write(f"• **Growth Rate**: {val.details.get('growth_rate', 0)*100:.1f}%")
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
                        except Exception:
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
                        except Exception:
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
    tab1, tab2, tab3, tab4 = st.tabs(["💰 Valuation", "📋 Company Data", "📊 Technical Analysis", "📚 Plain Language Guide"])
    
    with tab1:
        st.subheader("💰 Valuation Analysis")
        
        # Valuation Method Explanation
        col_val1, col_val2 = st.columns(2)
        
        with col_val1:
            st.write("**📊 Valuation Method:**")
            if val.method == "DCF":
                st.success("**Discounted Cash Flow (DCF)**")
                st.write("Most comprehensive method - projects future cash flows")
                
                # Create detailed explanation with legend
                col_dcf_params, col_dcf_legend = st.columns([1, 1])
                
                with col_dcf_params:
                    st.write("**📊 DCF Parameters:**")
                    st.write(f"• **Free Cash Flow per Share**: ₹{val.details.get('free_cash_flow', 0):,.2f}")
                    st.write(f"• **Growth Rate**: {val.details.get('growth_rate', 0)*100:.1f}% per year")
                    st.write(f"• **WACC**: {val.details.get('wacc', 0)*100:.1f}% per year")
                    st.write(f"• **Terminal Growth**: {val.details.get('terminal_growth', 0)*100:.1f}% per year")
                    st.write(f"• **Projection Years**: {val.details.get('projection_years', 10)} years")
                
                with col_dcf_legend:
                    st.write("**📖 What These Mean:**")
                    st.write("**FCF per Share**: Cash each share generates annually")
                    st.write("**Growth Rate**: Expected cash flow growth")
                    st.write("**WACC**: Company's cost of capital")
                    st.write("**Terminal Growth**: Long-term growth assumption")
                    st.write("**Projection Years**: Future projection period")
                
                # Add detailed breakdown
                with st.expander("🔍 Detailed FCF Calculation"):
                    st.write("**How we calculated Free Cash Flow per Share:**")
                    
                    # Get company info for breakdown
                    ebitda = info.get('ebitda', 0)
                    shares = info.get('sharesOutstanding', 0)
                    
                    if ebitda and shares:
                        fcf_total = ebitda * 0.6
                        fcf_per_share = fcf_total / shares
                        
                        st.write(f"1. **EBITDA**: ₹{ebitda:,.0f}")
                        st.write(f"2. **Estimated FCF** (60% of EBITDA): ₹{fcf_total:,.0f}")
                        st.write(f"3. **Shares Outstanding**: {shares:,.0f}")
                        st.write(f"4. **FCF per Share**: ₹{fcf_total:,.0f} ÷ {shares:,.0f} = ₹{fcf_per_share:.2f}")
                        
                        st.write("")
                        st.write("**What this means:**")
                        st.write(f"• Each share generates ₹{fcf_per_share:.2f} in free cash flow per year")
                        st.write(f"• Total company generates ₹{fcf_total/10000000:,.0f} Cr annually")
                        st.write("• This is cash available after all expenses and investments")
                        st.write("• Can be used for dividends, buybacks, or growth")
                    
                    st.write("")
                    st.write("**Why 60% of EBITDA?**")
                    st.write("• ~40% goes to taxes, working capital, and capex")
                    st.write("• Remaining 60% is free cash flow for shareholders")
            elif val.method == "DDM":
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
        
        # DCF Breakdown (if DCF method was used)
        if val.method == "DCF" and val.details.get('terminal_value') and val.details.get('projected_fcf_pv'):
            st.write("**📈 DCF Breakdown:**")
            col_dcf1, col_dcf2 = st.columns(2)
            
            with col_dcf1:
                # DCF Components Pie Chart
                terminal_value = val.details.get('terminal_value', 0)
                projected_fcf = val.details.get('projected_fcf_pv', 0)
                total_value = terminal_value + projected_fcf
                
                if total_value > 0:
                    fig_dcf = go.Figure(data=[go.Pie(
                        labels=['Projected Cash Flows (10 years)', 'Terminal Value'],
                        values=[projected_fcf, terminal_value],
                        hole=0.3,
                        textinfo='label+percent',
                        marker_colors=['#2E8B57', '#4682B4']
                    )])
                    fig_dcf.update_layout(
                        title="DCF Value Components",
                        height=300,
                        showlegend=True
                    )
                    st.plotly_chart(fig_dcf, use_container_width=True)
            
            with col_dcf2:
                st.write("**📊 DCF Components:**")
                st.write(f"• **Projected FCF (10 years):** ₹{projected_fcf:,.0f}")
                st.write(f"• **Terminal Value:** ₹{terminal_value:,.0f}")
                st.write(f"• **Total DCF Value:** ₹{total_value:,.0f}")
                
                # Show percentage breakdown
                fcf_pct = (projected_fcf / total_value) * 100
                terminal_pct = (terminal_value / total_value) * 100
                st.write(f"• **FCF Share:** {fcf_pct:.1f}%")
                st.write(f"• **Terminal Share:** {terminal_pct:.1f}%")
                
                # Add legend explanation
                st.write("**📖 What This Means:**")
                st.write("**Projected FCF**: Cash flows for next 10 years")
                st.write("**Terminal Value**: Company value after 10 years")
                st.write("**Total Value**: Sum of both components")
                st.write("**Per Share**: Total value ÷ shares outstanding")
                
                # Interpretation
                if terminal_pct > 70:
                    st.caption("⚠️ High terminal value dependency - sensitive to assumptions")
                elif terminal_pct > 50:
                    st.caption("📊 Moderate terminal value dependency")
                else:
                    st.caption("✅ Low terminal value dependency - more reliable")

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
        
        # Cash Flow Analysis
        st.write("**💰 Cash Flow Analysis:**")
        
        # Calculate cash flow metrics
        market_cap = info.get('marketCap')
        cash_flow_metrics = calculate_cash_flow_metrics(info, market_cap)
        cash_flow_insights = analyze_cash_flow_patterns(cash_flow_metrics, info)
        cash_flow_summary = generate_cash_flow_summary(cash_flow_metrics, cash_flow_insights)
        
        col_cf1, col_cf2, col_cf3 = st.columns(3)
        
        with col_cf1:
            st.write("**Cash Generation:**")
            if cash_flow_metrics.free_cash_flow:
                fcf_cr = cash_flow_metrics.free_cash_flow / 10000000  # Convert to crores
                st.write(f"• Free Cash Flow: ₹{fcf_cr:,.0f} Cr")
                
                if cash_flow_metrics.free_cash_flow_yield:
                    st.write(f"• FCF Yield: {cash_flow_metrics.free_cash_flow_yield*100:.1f}%")
                    if cash_flow_metrics.free_cash_flow_yield > 0.05:
                        st.caption("✅ High cash flow yield")
                    elif cash_flow_metrics.free_cash_flow_yield > 0.03:
                        st.caption("📊 Good cash flow yield")
                    else:
                        st.caption("⚠️ Low cash flow yield")
                else:
                    st.caption("Yield calculation requires market cap")
            else:
                st.write("• Free Cash Flow: N/A")
            
            if cash_flow_metrics.operating_cash_flow:
                ocf_cr = cash_flow_metrics.operating_cash_flow / 10000000
                st.write(f"• Operating CF: ₹{ocf_cr:,.0f} Cr")
            else:
                st.write("• Operating CF: N/A")
        
        with col_cf2:
            st.write("**Cash Flow Quality:**")
            quality_color = {
                "Excellent": "🟢",
                "Good": "🟡", 
                "Fair": "🟠",
                "Poor": "🔴"
            }
            quality_icon = quality_color.get(cash_flow_insights.cash_flow_quality, "⚪")
            st.write(f"• Overall Quality: {quality_icon} {cash_flow_insights.cash_flow_quality}")
            
            st.write(f"• Generation: {cash_flow_insights.cash_generation_strength}")
            st.write(f"• Stability: {cash_flow_insights.cash_flow_stability}")
            st.write(f"• Investment Efficiency: {cash_flow_insights.investment_efficiency}")
        
        with col_cf3:
            st.write("**Working Capital:**")
            if cash_flow_metrics.cash_conversion_cycle:
                st.write(f"• Cash Conversion: {cash_flow_metrics.cash_conversion_cycle:.0f} days")
                if cash_flow_metrics.cash_conversion_cycle < 30:
                    st.caption("✅ Excellent management")
                elif cash_flow_metrics.cash_conversion_cycle < 45:
                    st.caption("📊 Good management")
                else:
                    st.caption("⚠️ Needs improvement")
            else:
                st.write("• Cash Conversion: N/A")
            
            if cash_flow_metrics.capex_intensity:
                st.write(f"• Capex Intensity: {cash_flow_metrics.capex_intensity*100:.1f}%")
                if cash_flow_metrics.capex_intensity < 0.05:
                    st.caption("✅ Low intensity")
                elif cash_flow_metrics.capex_intensity < 0.15:
                    st.caption("📊 Moderate intensity")
                else:
                    st.caption("⚠️ High intensity")
            else:
                st.write("• Capex Intensity: N/A")
        
        # Cash Flow Insights
        if cash_flow_insights.insights:
            st.write("**💡 Cash Flow Insights:**")
            for insight in cash_flow_insights.insights:
                st.write(f"• {insight}")
        
        # Cash Flow Warnings
        if cash_flow_insights.warnings:
            st.write("**⚠️ Cash Flow Warnings:**")
            for warning in cash_flow_insights.warnings:
                st.warning(f"• {warning}")
        
        # Cash Flow Recommendations
        if cash_flow_insights.recommendations:
            st.write("**📋 Recommendations:**")
            for rec in cash_flow_insights.recommendations:
                st.info(f"• {rec}")
        
        # Cash Flow Visualization
        if cash_flow_metrics.free_cash_flow and cash_flow_metrics.operating_cash_flow:
            st.write("**📊 Cash Flow Breakdown:**")
            
            # Create cash flow waterfall chart
            fig_cf = go.Figure()
            
            # Cash flow components
            ocf = cash_flow_metrics.operating_cash_flow / 10000000  # Convert to crores
            capex = abs(info.get('capitalExpenditures', 0)) / 10000000 if info.get('capitalExpenditures') else 0
            fcf = cash_flow_metrics.free_cash_flow / 10000000
            
            fig_cf.add_trace(go.Bar(
                name='Operating Cash Flow',
                x=['Cash Flow Components'],
                y=[ocf],
                marker_color='#2E8B57',
                text=f'₹{ocf:,.0f} Cr',
                textposition='auto'
            ))
            
            fig_cf.add_trace(go.Bar(
                name='Capital Expenditure',
                x=['Cash Flow Components'],
                y=[-capex],
                marker_color='#DC143C',
                text=f'-₹{capex:,.0f} Cr',
                textposition='auto'
            ))
            
            fig_cf.add_trace(go.Bar(
                name='Free Cash Flow',
                x=['Cash Flow Components'],
                y=[fcf],
                marker_color='#4682B4',
                text=f'₹{fcf:,.0f} Cr',
                textposition='auto'
            ))
            
            fig_cf.update_layout(
                title="Cash Flow Waterfall Chart",
                yaxis_title="Amount (₹ Crores)",
                height=400,
                barmode='relative'
            )
            
            st.plotly_chart(fig_cf, use_container_width=True)
        
        # Debt Analysis
        st.write("**🏦 Debt Structure Analysis:**")
        
        # Calculate debt metrics
        debt_metrics = calculate_debt_metrics(info)
        debt_insights = analyze_debt_structure(debt_metrics, info)
        debt_summary = generate_debt_summary(debt_metrics, debt_insights)
        
        col_debt1, col_debt2, col_debt3 = st.columns(3)
        
        with col_debt1:
            st.write("**Debt Levels:**")
            if debt_metrics.total_debt:
                debt_cr = debt_metrics.total_debt / 10000000  # Convert to crores
                st.write(f"• Total Debt: ₹{debt_cr:,.0f} Cr")
            else:
                st.write("• Total Debt: N/A")
            
            if debt_metrics.debt_to_equity is not None:
                st.write(f"• Debt/Equity: {debt_metrics.debt_to_equity:.2f}")
                if debt_metrics.debt_to_equity < 0.3:
                    st.caption("✅ Low leverage")
                elif debt_metrics.debt_to_equity < 0.6:
                    st.caption("📊 Moderate leverage")
                elif debt_metrics.debt_to_equity < 1.0:
                    st.caption("⚠️ High leverage")
                else:
                    st.caption("🔴 Very high leverage")
            else:
                st.write("• Debt/Equity: N/A")
            
            if debt_metrics.net_debt:
                net_debt_cr = debt_metrics.net_debt / 10000000
                st.write(f"• Net Debt: ₹{net_debt_cr:,.0f} Cr")
            else:
                st.write("• Net Debt: N/A")
        
        with col_debt2:
            st.write("**Debt Service:**")
            if debt_metrics.interest_coverage is not None:
                st.write(f"• Interest Coverage: {debt_metrics.interest_coverage:.1f}x")
                if debt_metrics.interest_coverage > 5.0:
                    st.caption("✅ Strong coverage")
                elif debt_metrics.interest_coverage > 2.5:
                    st.caption("📊 Adequate coverage")
                elif debt_metrics.interest_coverage > 1.0:
                    st.caption("⚠️ Weak coverage")
                else:
                    st.caption("🔴 Critical coverage")
            else:
                st.write("• Interest Coverage: N/A")
            
            if debt_metrics.debt_service_coverage is not None:
                st.write(f"• Debt Service Coverage: {debt_metrics.debt_service_coverage:.1f}x")
                if debt_metrics.debt_service_coverage > 3.0:
                    st.caption("✅ Strong capacity")
                elif debt_metrics.debt_service_coverage > 1.5:
                    st.caption("📊 Adequate capacity")
                else:
                    st.caption("⚠️ Weak capacity")
            else:
                st.write("• Debt Service Coverage: N/A")
            
            st.write(f"• Credit Rating Est: {debt_insights.credit_rating_estimate}")
        
        with col_debt3:
            st.write("**Liquidity Position:**")
            if debt_metrics.current_ratio is not None:
                st.write(f"• Current Ratio: {debt_metrics.current_ratio:.2f}")
                if debt_metrics.current_ratio > 2.0:
                    st.caption("✅ Strong liquidity")
                elif debt_metrics.current_ratio > 1.2:
                    st.caption("📊 Adequate liquidity")
                elif debt_metrics.current_ratio > 1.0:
                    st.caption("⚠️ Weak liquidity")
                else:
                    st.caption("🔴 Critical liquidity")
            else:
                st.write("• Current Ratio: N/A")
            
            if debt_metrics.quick_ratio is not None:
                st.write(f"• Quick Ratio: {debt_metrics.quick_ratio:.2f}")
            else:
                st.write("• Quick Ratio: N/A")
            
            if debt_metrics.cash_to_debt is not None:
                st.write(f"• Cash/Debt: {debt_metrics.cash_to_debt:.2f}")
                if debt_metrics.cash_to_debt > 0.5:
                    st.caption("✅ High cash buffer")
                elif debt_metrics.cash_to_debt > 0.2:
                    st.caption("📊 Adequate cash buffer")
                else:
                    st.caption("⚠️ Low cash buffer")
            else:
                st.write("• Cash/Debt: N/A")
        
        # Debt Assessment Summary
        st.write("**📊 Debt Assessment:**")
        col_assess1, col_assess2 = st.columns(2)
        
        with col_assess1:
            st.write("**Overall Assessment:**")
            debt_color = {
                "Low": "🟢",
                "Moderate": "🟡",
                "High": "🟠", 
                "Very High": "🔴"
            }
            debt_icon = debt_color.get(debt_insights.debt_level, "⚪")
            st.write(f"• Debt Level: {debt_icon} {debt_insights.debt_level}")
            st.write(f"• Sustainability: {debt_insights.debt_sustainability}")
            st.write(f"• Liquidity: {debt_insights.liquidity_position}")
        
        with col_assess2:
            st.write("**Capacity Assessment:**")
            st.write(f"• Debt Service: {debt_insights.debt_service_capacity}")
            st.write(f"• Credit Rating: {debt_insights.credit_rating_estimate}")
            
            # Risk level based on overall assessment
            risk_level = "Low"
            if debt_insights.debt_level in ["High", "Very High"] or debt_insights.debt_sustainability in ["Concerning", "Critical"]:
                risk_level = "High"
            elif debt_insights.debt_level == "Moderate" and debt_insights.debt_sustainability == "Manageable":
                risk_level = "Medium"
            
            risk_color = {"Low": "🟢", "Medium": "🟡", "High": "🔴"}
            st.write(f"• Overall Risk: {risk_color.get(risk_level, '⚪')} {risk_level}")
        
        # Debt Insights
        if debt_insights.insights:
            st.write("**💡 Debt Insights:**")
            for insight in debt_insights.insights:
                st.write(f"• {insight}")
        
        # Debt Warnings
        if debt_insights.warnings:
            st.write("**⚠️ Debt Warnings:**")
            for warning in debt_insights.warnings:
                st.warning(f"• {warning}")
        
        # Debt Recommendations
        if debt_insights.recommendations:
            st.write("**📋 Debt Recommendations:**")
            for rec in debt_insights.recommendations:
                st.info(f"• {rec}")
        
        # Debt Structure Visualization
        if debt_metrics.total_debt and debt_metrics.debt_maturity_profile:
            st.write("**📊 Debt Structure:**")
            
            # Create debt structure pie chart
            fig_debt = go.Figure(data=[go.Pie(
                labels=['Short-term Debt', 'Long-term Debt'],
                values=[
                    debt_metrics.debt_maturity_profile['short_term'] / 10000000,
                    debt_metrics.debt_maturity_profile['long_term'] / 10000000
                ],
                hole=0.3,
                textinfo='label+percent+value',
                texttemplate='%{label}<br>%{percent}<br>₹%{value:,.0f} Cr',
                marker_colors=['#FF6B6B', '#4ECDC4']
            )])
            
            fig_debt.update_layout(
                title="Debt Maturity Profile",
                height=400,
                showlegend=True
            )
            
            st.plotly_chart(fig_debt, use_container_width=True)
        
        # Investment Pattern Analysis
        st.write("**💼 Investment Pattern Analysis:**")
        
        # Calculate investment metrics
        investment_metrics = calculate_investment_metrics(info, market_cap)
        investment_insights = analyze_investment_patterns(investment_metrics, info)
        investment_summary = generate_investment_summary(investment_metrics, investment_insights)
        
        col_inv1, col_inv2, col_inv3 = st.columns(3)
        
        with col_inv1:
            st.write("**Growth Investments:**")
            if investment_metrics.capital_expenditure:
                capex_cr = abs(investment_metrics.capital_expenditure) / 10000000
                st.write(f"• Capital Expenditure: ₹{capex_cr:,.0f} Cr")
            else:
                st.write("• Capital Expenditure: N/A")
            
            if investment_metrics.research_development:
                rd_cr = investment_metrics.research_development / 10000000
                st.write(f"• R&D Investment: ₹{rd_cr:,.0f} Cr")
            else:
                st.write("• R&D Investment: N/A")
            
            if investment_metrics.capex_intensity:
                st.write(f"• Capex Intensity: {investment_metrics.capex_intensity*100:.1f}%")
                if investment_metrics.capex_intensity > 0.15:
                    st.caption("✅ High intensity")
                elif investment_metrics.capex_intensity > 0.08:
                    st.caption("📊 Moderate intensity")
                else:
                    st.caption("⚠️ Low intensity")
            else:
                st.write("• Capex Intensity: N/A")
        
        with col_inv2:
            st.write("**Shareholder Returns:**")
            if investment_metrics.dividends_paid:
                div_cr = abs(investment_metrics.dividends_paid) / 10000000
                st.write(f"• Dividends Paid: ₹{div_cr:,.0f} Cr")
            else:
                st.write("• Dividends Paid: N/A")
            
            if investment_metrics.dividend_yield:
                st.write(f"• Dividend Yield: {investment_metrics.dividend_yield*100:.1f}%")
                if investment_metrics.dividend_yield > 0.05:
                    st.caption("✅ High yield")
                elif investment_metrics.dividend_yield > 0.03:
                    st.caption("📊 Good yield")
                else:
                    st.caption("⚠️ Low yield")
            else:
                st.write("• Dividend Yield: N/A")
            
            if investment_metrics.payout_ratio:
                st.write(f"• Payout Ratio: {investment_metrics.payout_ratio*100:.1f}%")
                if 0.2 <= investment_metrics.payout_ratio <= 0.6:
                    st.caption("✅ Reasonable")
                elif investment_metrics.payout_ratio > 0.8:
                    st.caption("⚠️ High payout")
                else:
                    st.caption("📊 Conservative")
            else:
                st.write("• Payout Ratio: N/A")
        
        with col_inv3:
            st.write("**Investment Strategy:**")
            strategy_color = {
                "Growth-focused": "🚀",
                "Dividend-focused": "💰",
                "Balanced": "⚖️",
                "Conservative": "🛡️"
            }
            strategy_icon = strategy_color.get(investment_insights.investment_strategy, "⚪")
            st.write(f"• Strategy: {strategy_icon} {investment_insights.investment_strategy}")
            
            quality_color = {
                "Excellent": "🟢",
                "Good": "🟡",
                "Fair": "🟠",
                "Poor": "🔴"
            }
            quality_icon = quality_color.get(investment_insights.capital_allocation_quality, "⚪")
            st.write(f"• Allocation Quality: {quality_icon} {investment_insights.capital_allocation_quality}")
            
            st.write(f"• Growth Investment: {investment_insights.growth_investment_level}")
            st.write(f"• Shareholder Focus: {investment_insights.shareholder_return_focus}")
        
        # Investment Assessment Summary
        st.write("**📊 Investment Assessment:**")
        col_inv_assess1, col_inv_assess2 = st.columns(2)
        
        with col_inv_assess1:
            st.write("**Investment Focus:**")
            st.write(f"• Strategy: {investment_insights.investment_strategy}")
            st.write(f"• Growth Level: {investment_insights.growth_investment_level}")
            st.write(f"• Shareholder Focus: {investment_insights.shareholder_return_focus}")
        
        with col_inv_assess2:
            st.write("**Efficiency & Quality:**")
            st.write(f"• Allocation Quality: {investment_insights.capital_allocation_quality}")
            st.write(f"• Investment Efficiency: {investment_insights.investment_efficiency}")
            
            if investment_metrics.reinvestment_rate:
                st.write(f"• Reinvestment Rate: {investment_metrics.reinvestment_rate*100:.1f}%")
                if 0.3 <= investment_metrics.reinvestment_rate <= 0.7:
                    st.caption("✅ Optimal range")
                else:
                    st.caption("📊 Outside optimal range")
            else:
                st.write("• Reinvestment Rate: N/A")
        
        # Investment Insights
        if investment_insights.insights:
            st.write("**💡 Investment Insights:**")
            for insight in investment_insights.insights:
                st.write(f"• {insight}")
        
        # Investment Warnings
        if investment_insights.warnings:
            st.write("**⚠️ Investment Warnings:**")
            for warning in investment_insights.warnings:
                st.warning(f"• {warning}")
        
        # Investment Recommendations
        if investment_insights.recommendations:
            st.write("**📋 Investment Recommendations:**")
            for rec in investment_insights.recommendations:
                st.info(f"• {rec}")
        
        # Investment Allocation Visualization
        if investment_metrics.capital_expenditure or investment_metrics.research_development or investment_metrics.dividends_paid:
            st.write("**📊 Investment Allocation:**")
            
            # Create investment allocation pie chart
            investment_data = []
            labels = []
            colors = []
            
            if investment_metrics.capital_expenditure:
                investment_data.append(abs(investment_metrics.capital_expenditure) / 10000000)
                labels.append('Capital Expenditure')
                colors.append('#FF6B6B')
            
            if investment_metrics.research_development:
                investment_data.append(investment_metrics.research_development / 10000000)
                labels.append('R&D Investment')
                colors.append('#4ECDC4')
            
            if investment_metrics.dividends_paid:
                investment_data.append(abs(investment_metrics.dividends_paid) / 10000000)
                labels.append('Dividends Paid')
                colors.append('#45B7D1')
            
            if investment_data:
                fig_inv = go.Figure(data=[go.Pie(
                    labels=labels,
                    values=investment_data,
                    hole=0.3,
                    textinfo='label+percent+value',
                    texttemplate='%{label}<br>%{percent}<br>₹%{value:,.0f} Cr',
                    marker_colors=colors
                )])
                
                fig_inv.update_layout(
                    title="Investment Allocation Breakdown",
                    height=400,
                    showlegend=True
                )
                
                st.plotly_chart(fig_inv, use_container_width=True)
        
        # Comprehensive Financial Health Dashboard
        st.write("**📊 Financial Health Dashboard:**")
        
        # Create a comprehensive dashboard with multiple metrics
        col_dash1, col_dash2, col_dash3, col_dash4 = st.columns(4)
        
        with col_dash1:
            st.write("**💪 Financial Strength**")
            strength_score = 0
            strength_factors = []
            
            # Cash flow strength
            if cash_flow_metrics.free_cash_flow and cash_flow_metrics.free_cash_flow > 0:
                strength_score += 25
                strength_factors.append("✅ Positive cash flow")
            else:
                strength_factors.append("❌ Negative cash flow")
            
            # Debt strength
            if debt_metrics.debt_to_equity is not None and debt_metrics.debt_to_equity < 0.6:
                strength_score += 25
                strength_factors.append("✅ Low debt")
            elif debt_metrics.debt_to_equity and debt_metrics.debt_to_equity < 1.0:
                strength_score += 15
                strength_factors.append("📊 Moderate debt")
            else:
                strength_factors.append("❌ High debt")
            
            # Profitability strength
            roe = info.get('returnOnEquity')
            if roe and roe > 0.15:
                strength_score += 25
                strength_factors.append("✅ Strong ROE")
            elif roe and roe > 0.10:
                strength_score += 15
                strength_factors.append("📊 Good ROE")
            else:
                strength_factors.append("❌ Weak ROE")
            
            # Investment strength
            if investment_insights.capital_allocation_quality in ["Excellent", "Good"]:
                strength_score += 25
                strength_factors.append("✅ Good allocation")
            else:
                strength_factors.append("❌ Poor allocation")
            
            # Display strength score
            if strength_score >= 80:
                st.success(f"**Score: {strength_score}/100** - Excellent")
            elif strength_score >= 60:
                st.info(f"**Score: {strength_score}/100** - Good")
            elif strength_score >= 40:
                st.warning(f"**Score: {strength_score}/100** - Fair")
            else:
                st.error(f"**Score: {strength_score}/100** - Poor")
            
            for factor in strength_factors:
                st.write(factor)
        
        with col_dash2:
            st.write("**📈 Growth Potential**")
            growth_score = 0
            growth_factors = []
            
            # Revenue growth (simplified)
            if investment_metrics.capex_intensity and investment_metrics.capex_intensity > 0.08:
                growth_score += 30
                growth_factors.append("✅ High capex investment")
            elif investment_metrics.capex_intensity and investment_metrics.capex_intensity > 0.03:
                growth_score += 20
                growth_factors.append("📊 Moderate capex")
            else:
                growth_factors.append("❌ Low capex investment")
            
            # R&D investment
            if investment_metrics.r_d_intensity and investment_metrics.r_d_intensity > 0.05:
                growth_score += 30
                growth_factors.append("✅ High R&D investment")
            elif investment_metrics.r_d_intensity and investment_metrics.r_d_intensity > 0.02:
                growth_score += 20
                growth_factors.append("📊 Moderate R&D")
            else:
                growth_factors.append("❌ Low R&D investment")
            
            # Reinvestment rate
            if investment_metrics.reinvestment_rate and 0.3 <= investment_metrics.reinvestment_rate <= 0.7:
                growth_score += 40
                growth_factors.append("✅ Optimal reinvestment")
            elif investment_metrics.reinvestment_rate:
                growth_score += 20
                growth_factors.append("📊 Suboptimal reinvestment")
            else:
                growth_factors.append("❌ Unknown reinvestment")
            
            # Display growth score
            if growth_score >= 80:
                st.success(f"**Score: {growth_score}/100** - High")
            elif growth_score >= 60:
                st.info(f"**Score: {growth_score}/100** - Moderate")
            elif growth_score >= 40:
                st.warning(f"**Score: {growth_score}/100** - Low")
            else:
                st.error(f"**Score: {growth_score}/100** - Minimal")
            
            for factor in growth_factors:
                st.write(factor)
        
        with col_dash3:
            st.write("**💰 Value Attractiveness**")
            value_score = 0
            value_factors = []
            
            # Valuation attractiveness
            if val.intrinsic_value and price:
                mispricing = (val.intrinsic_value - price) / price
                if mispricing > 0.15:
                    value_score += 40
                    value_factors.append("✅ Significantly undervalued")
                elif mispricing > 0.05:
                    value_score += 30
                    value_factors.append("✅ Undervalued")
                elif mispricing > -0.05:
                    value_score += 20
                    value_factors.append("📊 Fairly valued")
                else:
                    value_factors.append("❌ Overvalued")
            else:
                value_factors.append("❌ No valuation data")
            
            # Dividend yield
            if investment_metrics.dividend_yield and investment_metrics.dividend_yield > 0.03:
                value_score += 30
                value_factors.append("✅ Good dividend yield")
            elif investment_metrics.dividend_yield and investment_metrics.dividend_yield > 0.01:
                value_score += 20
                value_factors.append("📊 Moderate yield")
            else:
                value_factors.append("❌ Low/no dividend")
            
            # P/E ratio
            pe_ratio = info.get('trailingPE')
            if pe_ratio and pe_ratio < 15:
                value_score += 30
                value_factors.append("✅ Reasonable P/E")
            elif pe_ratio and pe_ratio < 25:
                value_score += 20
                value_factors.append("📊 Moderate P/E")
            else:
                value_factors.append("❌ High P/E")
            
            # Display value score
            if value_score >= 80:
                st.success(f"**Score: {value_score}/100** - Very Attractive")
            elif value_score >= 60:
                st.info(f"**Score: {value_score}/100** - Attractive")
            elif value_score >= 40:
                st.warning(f"**Score: {value_score}/100** - Neutral")
            else:
                st.error(f"**Score: {value_score}/100** - Unattractive")
            
            for factor in value_factors:
                st.write(factor)
        
        with col_dash4:
            st.write("**⚠️ Risk Assessment**")
            risk_score = 0
            risk_factors = []
            
            # Debt risk
            if debt_metrics.debt_to_equity and debt_metrics.debt_to_equity > 1.0:
                risk_score += 40
                risk_factors.append("🔴 Very high debt")
            elif debt_metrics.debt_to_equity and debt_metrics.debt_to_equity > 0.6:
                risk_score += 20
                risk_factors.append("🟠 High debt")
            else:
                risk_factors.append("🟢 Low debt")
            
            # Cash flow risk
            if cash_flow_metrics.free_cash_flow and cash_flow_metrics.free_cash_flow < 0:
                risk_score += 30
                risk_factors.append("🔴 Negative cash flow")
            elif cash_flow_metrics.free_cash_flow_yield and cash_flow_metrics.free_cash_flow_yield < 0.02:
                risk_score += 15
                risk_factors.append("🟠 Low cash flow yield")
            else:
                risk_factors.append("🟢 Good cash flow")
            
            # Interest coverage risk
            if debt_metrics.interest_coverage and debt_metrics.interest_coverage < 1.0:
                risk_score += 30
                risk_factors.append("🔴 Poor interest coverage")
            elif debt_metrics.interest_coverage and debt_metrics.interest_coverage < 2.5:
                risk_score += 15
                risk_factors.append("🟠 Weak coverage")
            else:
                risk_factors.append("🟢 Strong coverage")
            
            # Display risk score
            if risk_score >= 80:
                st.error(f"**Score: {risk_score}/100** - Very High Risk")
            elif risk_score >= 60:
                st.warning(f"**Score: {risk_score}/100** - High Risk")
            elif risk_score >= 40:
                st.info(f"**Score: {risk_score}/100** - Medium Risk")
            else:
                st.success(f"**Score: {risk_score}/100** - Low Risk")
            
            for factor in risk_factors:
                st.write(factor)
        
        # Overall Investment Recommendation
        st.write("**🎯 Overall Investment Recommendation:**")
        
        # Calculate overall score
        overall_score = (strength_score + growth_score + value_score + (100 - risk_score)) / 4
        
        col_rec1, col_rec2, col_rec3 = st.columns(3)
        
        with col_rec1:
            if overall_score >= 80:
                st.success("**🟢 STRONG BUY**")
                st.write("Excellent investment opportunity with strong fundamentals and attractive valuation.")
            elif overall_score >= 65:
                st.info("**🟡 BUY**")
                st.write("Good investment opportunity with solid fundamentals.")
            elif overall_score >= 50:
                st.warning("**🟠 HOLD**")
                st.write("Neutral investment - monitor closely for changes.")
            elif overall_score >= 35:
                st.error("**🔴 SELL**")
                st.write("Consider selling - multiple concerns identified.")
            else:
                st.error("**🔴 AVOID**")
                st.write("High risk investment - avoid unless you have high risk tolerance.")
        
        with col_rec2:
            st.write(f"**Overall Score: {overall_score:.0f}/100**")
            st.write(f"• Financial Strength: {strength_score}/100")
            st.write(f"• Growth Potential: {growth_score}/100")
            st.write(f"• Value Attractiveness: {value_score}/100")
            st.write(f"• Risk Level: {100 - risk_score}/100")
        
        with col_rec3:
            st.write("**Key Factors:**")
            if val.intrinsic_value and price:
                mispricing = (val.intrinsic_value - price) / price * 100
                st.write(f"• Valuation: {mispricing:+.1f}% mispricing")
            if debt_metrics.debt_to_equity:
                st.write(f"• Debt Level: {debt_metrics.debt_to_equity:.2f} D/E")
            if cash_flow_metrics.free_cash_flow:
                fcf_cr = cash_flow_metrics.free_cash_flow / 10000000
                st.write(f"• Cash Flow: ₹{fcf_cr:,.0f} Cr")
            if investment_insights.investment_strategy:
                st.write(f"• Strategy: {investment_insights.investment_strategy}")
        
        # Data Quality Assessment
        st.write("**🔍 Data Quality Assessment:**")
        
        # Perform comprehensive data validation
        validation_results = validate_company_data(symbol, info)
        quality_metrics = validation_results['quality_metrics']
        
        col_quality1, col_quality2, col_quality3, col_quality4 = st.columns(4)
        
        with col_quality1:
            st.write("**📊 Completeness**")
            completeness = quality_metrics['completeness_score']
            if completeness >= 90:
                st.success(f"**{completeness:.0f}/100** - Excellent")
            elif completeness >= 75:
                st.info(f"**{completeness:.0f}/100** - Good")
            elif completeness >= 60:
                st.warning(f"**{completeness:.0f}/100** - Fair")
            else:
                st.error(f"**{completeness:.0f}/100** - Poor")
            st.caption("Data field availability")
        
        with col_quality2:
            st.write("**🕒 Freshness**")
            freshness = quality_metrics['freshness_score']
            if freshness >= 90:
                st.success(f"**{freshness:.0f}/100** - Excellent")
            elif freshness >= 75:
                st.info(f"**{freshness:.0f}/100** - Good")
            elif freshness >= 60:
                st.warning(f"**{freshness:.0f}/100** - Fair")
            else:
                st.error(f"**{freshness:.0f}/100** - Poor")
            st.caption("Data recency")
        
        with col_quality3:
            st.write("**✅ Consistency**")
            consistency = quality_metrics['consistency_score']
            if consistency >= 90:
                st.success(f"**{consistency:.0f}/100** - Excellent")
            elif consistency >= 75:
                st.info(f"**{consistency:.0f}/100** - Good")
            elif consistency >= 60:
                st.warning(f"**{consistency:.0f}/100** - Fair")
            else:
                st.error(f"**{consistency:.0f}/100** - Poor")
            st.caption("Logical consistency")
        
        with col_quality4:
            st.write("**🎯 Accuracy**")
            accuracy = quality_metrics['accuracy_score']
            if accuracy >= 90:
                st.success(f"**{accuracy:.0f}/100** - Excellent")
            elif accuracy >= 75:
                st.info(f"**{accuracy:.0f}/100** - Good")
            elif accuracy >= 60:
                st.warning(f"**{accuracy:.0f}/100** - Fair")
            else:
                st.error(f"**{accuracy:.0f}/100** - Poor")
            st.caption("Data reliability")
        
        # Overall Data Quality Score
        overall_score = quality_metrics['overall_score']
        st.write("**📈 Overall Data Quality Score:**")
        
        if overall_score >= 90:
            st.success(f"**{overall_score:.0f}/100** - Excellent Data Quality")
            st.write("✅ High confidence in analysis results")
        elif overall_score >= 80:
            st.info(f"**{overall_score:.0f}/100** - Good Data Quality")
            st.write("📊 Good confidence in analysis results")
        elif overall_score >= 70:
            st.warning(f"**{overall_score:.0f}/100** - Fair Data Quality")
            st.write("⚠️ Moderate confidence - consider additional verification")
        else:
            st.error(f"**{overall_score:.0f}/100** - Poor Data Quality")
            st.write("❌ Low confidence - verify with official sources")
        
        # Data Quality Warnings
        if quality_metrics['warnings']:
            st.write("**⚠️ Data Quality Warnings:**")
            for warning in quality_metrics['warnings']:
                st.warning(f"• {warning}")
        
        # Data Quality Recommendations
        if quality_metrics['recommendations']:
            st.write("**💡 Recommendations:**")
            for rec in quality_metrics['recommendations']:
                st.info(f"• {rec}")
        
        # Data Source Information
        st.write("**📊 Data Sources:**")
        col_source1, col_source2 = st.columns(2)
        
        with col_source1:
            st.write("**Current Sources:**")
            st.write("• **yfinance**: Primary data source")
            st.write("• **NSE/BSE**: Price data (when available)")
            st.write("• **Company Filings**: Limited access")
        
        with col_source2:
            st.write("**Recommended Sources:**")
            st.write("• **NSE Official API**: Real-time data")
            st.write("• **BSE Official API**: Comprehensive data")
            st.write("• **SEBI Filings**: Regulatory data")
            st.write("• **MoneyControl/Screener**: Professional data")
        
        # Data Validation Details
        with st.expander("🔧 Detailed Validation Results"):
            st.write("**Price Validation:**")
            price_val = validation_results['price_validation']
            st.write(f"• Current Price: ₹{price_val['value']:,.2f}" if price_val['value'] else "• Price: N/A")
            st.write(f"• Confidence: {price_val['confidence']*100:.1f}%")
            st.write(f"• Sources: {', '.join(price_val['sources'])}")
            if price_val['warnings']:
                for warning in price_val['warnings']:
                    st.write(f"• ⚠️ {warning}")
            
            st.write("**Metric Validations:**")
            for metric, result in validation_results['metric_validations'].items():
                st.write(f"• **{metric}**: {result['value']} (Confidence: {result['confidence']*100:.1f}%)")
                if result['warnings']:
                    for warning in result['warnings']:
                        st.write(f"  - ⚠️ {warning}")
        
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
    
    with tab4:
        st.subheader("📚 Plain Language Investment Guide")
        
        st.write("**Understanding Your Stock Analysis - In Simple Terms**")
        
        # Overall Summary
        st.write("**🎯 What This Analysis Tells You:**")
        if val.intrinsic_value and price:
            mispricing = (val.intrinsic_value - price) / price * 100
            if mispricing > 15:
                st.success("**This stock appears to be significantly undervalued** - meaning it's trading for less than what it's actually worth. This could be a good buying opportunity.")
            elif mispricing > 0:
                st.info("**This stock appears to be undervalued** - it's trading below its fair value, which could present a buying opportunity.")
            elif mispricing > -10:
                st.info("**This stock appears to be fairly valued** - it's trading close to what it's actually worth.")
            else:
                st.warning("**This stock appears to be overvalued** - it's trading above its fair value, which might not be a good time to buy.")
        
        # Valuation Explanation
        st.write("**💰 What is Intrinsic Value?**")
        st.write("Think of intrinsic value as the 'true worth' of a company, like the real value of a house regardless of what people are currently paying for it. We calculate this by looking at:")
        
        col_explain1, col_explain2 = st.columns(2)
        
        with col_explain1:
            st.write("**How We Calculate It:**")
            if val.method == "DCF":
                st.write("• **Cash Flow Method**: We look at how much cash the company generates and project it into the future")
                st.write("• **Growth Rate**: How fast we expect the company to grow")
                st.write("• **Risk Assessment**: How risky the investment is (higher risk = higher return needed)")
                st.write("• **Terminal Value**: What the company will be worth in the long run")
            elif val.method == "DDM":
                st.write("• **Dividend Method**: We look at how much the company pays in dividends")
                st.write("• **Dividend Growth**: How much dividends are expected to grow")
                st.write("• **Required Return**: What return investors expect")
            else:
                st.write("• **Earnings Method**: We look at company profits and compare to similar companies")
                st.write("• **Fair P/E Ratio**: What price-to-earnings ratio is reasonable")
        
        with col_explain2:
            st.write("**Why This Matters:**")
            st.write("• **Buy Low**: If the stock price is below intrinsic value, you might be getting a good deal")
            st.write("• **Avoid Overpaying**: If the price is above intrinsic value, you might be paying too much")
            st.write("• **Long-term Thinking**: Intrinsic value helps you think about the company's real worth, not just market sentiment")
            st.write("• **Risk Management**: Understanding value helps you make informed decisions")
        
        # Cash Flow Explanation
        st.write("**💰 Understanding Cash Flow:**")
        st.write("Cash flow is like your personal bank account - it shows how much money is actually coming in and going out.")
        
        if cash_flow_metrics.free_cash_flow:
            fcf_cr = cash_flow_metrics.free_cash_flow / 10000000
            if cash_flow_metrics.free_cash_flow > 0:
                st.success(f"**Good News**: The company generates ₹{fcf_cr:,.0f} crores in free cash flow. This means it has money left over after paying for operations and investments.")
            else:
                st.warning(f"**Concern**: The company has negative free cash flow of ₹{abs(fcf_cr):,.0f} crores. This means it's spending more cash than it's generating.")
        
        st.write("**What Free Cash Flow Means:**")
        st.write("• **Positive Cash Flow**: Company has money to pay dividends, buy back shares, or invest in growth")
        st.write("• **Negative Cash Flow**: Company might need to borrow money or issue new shares")
        st.write("• **Growing Cash Flow**: Company is becoming more profitable and efficient")
        st.write("• **Declining Cash Flow**: Company might be facing challenges")
        
        # Debt Explanation
        st.write("**🏦 Understanding Debt:**")
        st.write("Debt is like a loan - companies borrow money to grow, but too much debt can be risky.")
        
        if debt_metrics.debt_to_equity is not None:
            if debt_metrics.debt_to_equity < 0.3:
                st.success(f"**Low Debt**: Debt-to-equity ratio of {debt_metrics.debt_to_equity:.2f} means the company is conservative with borrowing. This is generally safer.")
            elif debt_metrics.debt_to_equity < 0.6:
                st.info(f"**Moderate Debt**: Debt-to-equity ratio of {debt_metrics.debt_to_equity:.2f} means the company uses debt reasonably. This is typically fine.")
            elif debt_metrics.debt_to_equity < 1.0:
                st.warning(f"**High Debt**: Debt-to-equity ratio of {debt_metrics.debt_to_equity:.2f} means the company has significant debt. This increases risk.")
            else:
                st.error(f"**Very High Debt**: Debt-to-equity ratio of {debt_metrics.debt_to_equity:.2f} means the company has very high debt levels. This is risky.")
        
        st.write("**What Debt Levels Mean:**")
        st.write("• **Low Debt**: Company is financially conservative, less risky but might miss growth opportunities")
        st.write("• **Moderate Debt**: Company uses debt wisely to grow while managing risk")
        st.write("• **High Debt**: Company is aggressive with borrowing, higher risk but potentially higher returns")
        st.write("• **Very High Debt**: Company is highly leveraged, very risky investment")
        
        # Investment Pattern Explanation
        st.write("**💼 Understanding Investment Patterns:**")
        st.write("This shows where the company is spending its money - like looking at your monthly budget.")
        
        if investment_insights.investment_strategy:
            strategy_explanation = {
                "Growth-focused": "The company is investing heavily in growth opportunities like new facilities, technology, or markets. This means lower dividends now but potentially higher returns later.",
                "Dividend-focused": "The company prioritizes paying dividends to shareholders. This provides steady income but might limit growth investments.",
                "Balanced": "The company maintains a good balance between growth investments and shareholder returns. This is often the most sustainable approach.",
                "Conservative": "The company takes a cautious approach to investments, focusing on stability over aggressive growth."
            }
            st.info(f"**Investment Strategy**: {strategy_explanation.get(investment_insights.investment_strategy, 'Strategy not clearly defined')}")
        
        st.write("**What Investment Patterns Tell You:**")
        st.write("• **Growth-focused**: Good for long-term investors who can wait for returns")
        st.write("• **Dividend-focused**: Good for investors who want regular income")
        st.write("• **Balanced**: Good for most investors seeking both growth and income")
        st.write("• **Conservative**: Good for risk-averse investors")
        
        # Risk Assessment
        st.write("**⚠️ Understanding Risk:**")
        
        # Overall risk assessment
        risk_factors = []
        if debt_insights.debt_level in ["High", "Very High"]:
            risk_factors.append("High debt levels")
        if cash_flow_insights.cash_flow_quality == "Poor":
            risk_factors.append("Poor cash generation")
        if investment_insights.capital_allocation_quality == "Poor":
            risk_factors.append("Poor investment decisions")
        
        if len(risk_factors) == 0:
            st.success("**Low Risk**: This company appears to have good financial health with manageable risks.")
        elif len(risk_factors) == 1:
            st.warning(f"**Medium Risk**: This company has one concern: {risk_factors[0]}. Monitor this closely.")
        else:
            st.error(f"**High Risk**: This company has multiple concerns: {', '.join(risk_factors)}. Consider carefully before investing.")
        
        # Investment Decision Guide
        st.write("**🎯 Making Your Investment Decision:**")
        
        col_decision1, col_decision2 = st.columns(2)
        
        with col_decision1:
            st.write("**When to Consider Buying:**")
            st.write("✅ Stock is undervalued (price < intrinsic value)")
            st.write("✅ Company generates positive cash flow")
            st.write("✅ Debt levels are manageable")
            st.write("✅ Investment strategy aligns with your goals")
            st.write("✅ Company has competitive advantages")
        
        with col_decision2:
            st.write("**When to Be Cautious:**")
            st.write("⚠️ Stock is overvalued (price > intrinsic value)")
            st.write("⚠️ Company has negative cash flow")
            st.write("⚠️ Debt levels are very high")
            st.write("⚠️ Investment strategy doesn't match your goals")
            st.write("⚠️ Company faces significant challenges")
        
        # Final Recommendation
        st.write("**💡 Final Thoughts:**")
        st.write("Remember, this analysis is a starting point. Always:")
        st.write("• **Do your own research** - this is just one perspective")
        st.write("• **Consider your goals** - what are you investing for?")
        st.write("• **Think long-term** - stock prices fluctuate daily, but value matters over time")
        st.write("• **Diversify** - don't put all your money in one stock")
        st.write("• **Invest what you can afford to lose** - stocks can go down")
        
        # Educational Resources
        st.write("**📚 Want to Learn More?**")
        st.write("• **Books**: 'The Intelligent Investor' by Benjamin Graham")
        st.write("• **Concepts**: Learn about P/E ratios, debt-to-equity, cash flow")
        st.write("• **Practice**: Use paper trading to practice without real money")
        st.write("• **Stay Updated**: Follow company news and quarterly reports")
        
        # Disclaimer
        st.write("**⚖️ Important Disclaimer:**")
        st.warning("This analysis is for educational purposes only and should not be considered as investment advice. Always consult with a qualified financial advisor before making investment decisions. Past performance does not guarantee future results.")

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
