import streamlit as st
import yfinance as yf
import datetime
import pandas as pd

# Page Configuration
st.set_page_config(
    page_title="Stock Market Data Explorer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium UI Styling using Custom CSS
st.markdown("""
<style>
    .main {
        background-color: #f8f9fa;
    }
    .stMetric {
        background-color: #ffffff;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        border: 1px solid #f1f3f5;
    }
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border: 1px solid #e9ecef;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    }
</style>
""", unsafe_allow_html=True)

# App Title & Description
st.title("📈 Stock Market Data Explorer APP")
st.markdown("##### Fetch, analyze, and download historical stock market OHLC data powered by Yahoo Finance.")

# Sidebar Configuration
st.sidebar.header("⚙️ Configuration")

ticker = st.sidebar.text_input(
    "Stock Ticker Symbol",
    value="AAPL",
    help="Enter a valid Yahoo Finance ticker symbol (e.g., AAPL, MSFT, GOOG, TSLA, BTC-USD)"
).upper().strip()

timeframe = st.sidebar.selectbox(
    "Timeframe",
    options=["Daily", "Weekly", "Monthly"],
    index=0,
    help="Select the data interval"
)

# Date Pickers
today = datetime.date.today()
one_year_ago = today - datetime.timedelta(days=365)

# Wrap date pickers in container
start_date = st.sidebar.date_input("Start Date", value=one_year_ago)
end_date = st.sidebar.date_input("End Date", value=today)

# Map timeframe to yfinance interval
interval_map = {
    "Daily": "1d",
    "Weekly": "1wk",
    "Monthly": "1mo"
}
interval = interval_map[timeframe]

# Validation
if start_date > end_date:
    st.sidebar.error("Error: Start Date must be before or equal to End Date.")
elif not ticker:
    st.sidebar.warning("Please enter a stock ticker symbol.")
else:
    with st.spinner(f"Fetching data for {ticker}..."):
        try:
            # Fetch data using Ticker history
            ticker_obj = yf.Ticker(ticker)
            
            # Retrieve historical market data
            df = ticker_obj.history(start=start_date, end=end_date, interval=interval)
            
            if df.empty:
                st.error(f"No data found for ticker '{ticker}' in the specified date range. Please verify the symbol or try a different date range.")
            else:
                # Reset index to make 'Date' a column
                df = df.reset_index()
                
                # Check column structure (yfinance sometimes returns DatetimeIndex, make it date string)
                if 'Date' in df.columns:
                    df['Date'] = df['Date'].dt.date
                elif 'Datetime' in df.columns:
                    df['Date'] = df['Datetime'].dt.date
                    df = df.drop(columns=['Datetime'])
                
                # Filter/Rearrange columns to standard OHLCV
                ohlc_cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
                # Keep only available columns
                cols_to_keep = [col for col in ohlc_cols if col in df.columns]
                df_clean = df[cols_to_keep].copy()
                
                # Get company metadata safely
                try:
                    info = ticker_obj.info
                    company_name = info.get('longName', ticker)
                    currency = info.get('currency', 'USD')
                except Exception:
                    company_name = ticker
                    currency = 'USD'
                
                st.markdown(f"### {company_name} ({ticker}) — {timeframe} Data")
                
                # Key Metrics Row
                m1, m2, m3, m4 = st.columns(4)
                
                # Calculate metric values
                latest_close = df_clean['Close'].iloc[-1]
                first_close = df_clean['Close'].iloc[0]
                pct_change = ((latest_close - first_close) / first_close) * 100
                high_period = df_clean['High'].max()
                low_period = df_clean['Low'].min()
                total_volume = df_clean['Volume'].sum()
                
                with m1:
                    st.metric(
                        label="Latest Close",
                        value=f"{latest_close:.2f} {currency}",
                        delta=f"{pct_change:+.2f}% (Period Change)"
                    )
                with m2:
                    st.metric(
                        label="Period High",
                        value=f"{high_period:.2f} {currency}"
                    )
                with m3:
                    st.metric(
                        label="Period Low",
                        value=f"{low_period:.2f} {currency}"
                    )
                with m4:
                    st.metric(
                        label="Total Volume Traded",
                        value=f"{total_volume:,.0f}"
                    )
                
                # Close Price Trend Chart
                st.markdown("#### 📈 Close Price Trend")
                chart_df = df_clean.set_index('Date')[['Close']]
                st.line_chart(chart_df, use_container_width=True)
                
                # Tabs for Data View and Download
                tab_table, tab_download = st.tabs(["📊 Data Table", "📥 Export & Download"])
                
                with tab_table:
                    st.markdown("#### Historical OHLC Data Preview")
                    st.dataframe(df_clean, width="stretch", hide_index=True)
                
                with tab_download:
                    st.markdown("#### Export to CSV")
                    csv_data = df_clean.to_csv(index=False).encode('utf-8')
                    
                    st.info("Download the clean OHLC data as a standard CSV format file.")
                    
                    st.download_button(
                        label=f"Download {ticker} {timeframe} CSV",
                        data=csv_data,
                        file_name=f"{ticker}_{timeframe}_{start_date}_to_{end_date}.csv",
                        mime="text/csv",
                        width="stretch"
                    )
        except Exception as e:
            st.error(f"An unexpected error occurred: {str(e)}")
            st.info("Tip: Double-check that the stock symbol is correct and standard (e.g. AAPL, MSFT, TSLA, BTC-USD).")
