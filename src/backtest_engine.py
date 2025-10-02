from backtesting import Backtest, Strategy

def format_df_for_backtesting(df):
    """Prepares the DataFrame for the backtesting library."""
    df_formatted = df.copy()
    if 'Signal' in df_formatted.columns:
        df_formatted.rename(columns={'Signal': 'signal'}, inplace=True)
    return df_formatted

def run_backtest(df_with_signals):
    """Runs the backtest simulation using the generated signals."""
    df_bt = format_df_for_backtesting(df_with_signals)

    class AIStrategy(Strategy):
        def init(self):
            # The signal series contains 1 (Buy), -1 (Sell), or 0 (Hold)
            self.signal = self.I(lambda x: x, self.data.signal)

        def next(self):
            current_signal = self.signal[-1]
            # If signal is Buy and we don't have a position, then buy.
            if current_signal == 1 and not self.position:
                self.buy()
            # If signal is Sell and we have a position, then sell.
            elif current_signal == -1 and self.position:
                self.position.close()

    # Run the backtest
    bt = Backtest(df_bt, AIStrategy, cash=100000, commission=.002)
    stats = bt.run()
    return stats, bt