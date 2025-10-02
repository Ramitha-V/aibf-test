import yfinance as yf
import pandas as pd
import numpy as np
from ta import add_all_ta_features
from ta.utils import dropna

def fetch_data(ticker, start_date, end_date):
    """Fetches historical stock data from Yahoo Finance."""
    df = yf.download(ticker, start=start_date, end=end_date, auto_adjust=True, progress=False)
    if df.empty:
        raise ValueError("No data fetched for this ticker/date range. Check the ticker symbol.")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns = [col.lower() for col in df.columns]
    return df

def get_triple_barrier_labels(close_prices: pd.Series, look_forward_period: int, profit_take_pct: float, stop_loss_pct: float):
    """Implements the Triple-Barrier Method for labeling financial data."""
    labels = pd.Series(np.nan, index=close_prices.index)
    for i in range(len(close_prices) - look_forward_period):
        entry_price = close_prices.iloc[i]
        upper_barrier = entry_price * (1 + profit_take_pct)
        lower_barrier = entry_price * (1 - stop_loss_pct)
        future_prices = close_prices.iloc[i+1 : i+1+look_forward_period]
        profit_hit_time = future_prices[future_prices >= upper_barrier].first_valid_index()
        stop_hit_time = future_prices[future_prices <= lower_barrier].first_valid_index()
        if profit_hit_time is not None and (stop_hit_time is None or profit_hit_time < stop_hit_time):
            labels.iloc[i] = 1
        else:
            labels.iloc[i] = 0
    return labels

def add_features_and_labels(df):
    """
    Adds a comprehensive set of technical indicators using the 'ta' library
    and then adds the triple-barrier target label.
    """
    # Add all technical analysis features automatically
    df = add_all_ta_features(
        df, open="open", high="high", low="low", close="close", volume="volume", fillna=True
    )
    # Add time-based features
    df['day_of_week'] = df.index.dayofweek
    df['month_of_year'] = df.index.month
    # Add the target labels
    df['target'] = get_triple_barrier_labels(df['close'], look_forward_period=10, profit_take_pct=0.03, stop_loss_pct=0.03)
    # Clean up any remaining NaN rows and format for backtesting.py
    df.dropna(inplace=True)
    df.columns = [col.capitalize() for col in df.columns]
    return df