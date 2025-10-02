import streamlit as st
import pandas as pd
from datetime import date, timedelta

from data_handler import fetch_data, add_features_and_labels
from model_trainer import train_model, get_signals
from backtest_engine import run_backtest
from visualizations import generate_results_plot

st.set_page_config(
    page_title="AI Trading Backtester",
    page_icon="📈",
    layout="wide"
)

st.title("📈 AI-Powered Trading Strategy Backtester")
st.write(
    "This app performs a historical backtest of an AI-driven trading strategy. "
    "Enter a stock ticker and a date range to see how the strategy would have performed."
)

with st.form("backtest_form"):
    st.subheader("Backtest Parameters")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        ticker = st.text_input("Stock Ticker", value="MSFT", help="Enter a ticker symbol from Yahoo Finance (e.g., AAPL, RELIANCE.NS)")
    with col2:
        start_date = st.date_input("Start Date", value=date.today() - timedelta(days=3*365))
    with col3:
        end_date = st.date_input("End Date", value=date.today())

    submitted = st.form_submit_button("🚀 Run Backtest", use_container_width=True)


if submitted:
    if not ticker:
        st.error("Please enter a stock ticker.")
    elif start_date >= end_date:
        st.error("Error: Start date must be before end date.")
    else:
        try:
            with st.spinner(f"Running backtest for {ticker}... This may take a few minutes for long date ranges."):
                raw_df = fetch_data(ticker, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
                prepared_df = add_features_and_labels(raw_df.copy())
                model = train_model(prepared_df.copy())
                df_with_signals = get_signals(model, prepared_df.copy())
                stats, bt = run_backtest(df_with_signals.copy())
                
                fig = generate_results_plot(stats, df_with_signals, ticker)

                final_signal_value = df_with_signals['Signal'].iloc[-1]
                if final_signal_value == 1:
                    signal_text, signal_color = "BUY", "#28a745"
                elif final_signal_value == -1:
                    signal_text, signal_color = "SELL", "#dc3545"
                else:
                    signal_text, signal_color = "HOLD", "#6c757d"

            st.success("Backtest complete!")

            title_col, signal_col = st.columns([3, 1], vertical_alignment="center")
            with title_col:
                st.subheader("Performance Metrics")
            with signal_col:
                st.markdown(f"""
                <div style="text-align: right;">
                    <span style="background-color: {signal_color}; color: white; padding: 8px 18px; border-radius: 15px; font-weight: bold; font-size: 1.1em;">
                        {signal_text}
                    </span>
                </div>
                """, unsafe_allow_html=True)

            m_col1, m_col2, m_col3, m_col4 = st.columns(4)
            m_col1.metric("Total Return (%)", f"{stats.get('Return [%]', 0):.2f}")
            m_col2.metric("Buy & Hold Return (%)", f"{stats.get('Buy & Hold Return [%]', 0):.2f}")
            m_col3.metric("Sharpe Ratio", f"{stats.get('Sharpe Ratio', 0):.2f}")
            m_col4.metric("Max Drawdown (%)", f"{stats.get('Max. Drawdown [%]', 0):.2f}")

            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

            with st.expander("Show Detailed Stats DataFrame"):
                stats_df = stats.to_frame(name='Value')
                
                # This new formatter function checks the data type before applying a format
                def smart_formatter(val):
                    if isinstance(val, (int, float)):
                        return f"{val:,.2f}"
                    # For Timedelta, datetime, or strings, just return them as they are
                    return val

                # This function colors negative numbers red
                def color_negative_red(val):
                    if isinstance(val, (int, float)) and val < 0:
                        return 'color: #dc3545'
                    return ''

                # Apply the new formatter and the color style
                styled_df = stats_df.style.format(smart_formatter).applymap(color_negative_red)
                
                st.dataframe(styled_df, use_container_width=True)

        except Exception as e:
            st.error(f"An error occurred: {e}")