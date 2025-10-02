import plotly.graph_objects as go
from plotly.subplots import make_subplots

def generate_results_plot(stats, df_with_signals, ticker):
    """Generates the two-panel results plot."""
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.1,
        subplot_titles=(f'Portfolio Equity Curve for {ticker}', 'Price Chart with Trade Signals'),
        row_heights=[0.4, 0.6]
    )

    # Plot 1: Equity Curve
    equity_curve = stats['_equity_curve']
    fig.add_trace(go.Scatter(
        x=equity_curve.index, y=equity_curve['Equity'], name='Equity',
        line=dict(color='cyan', width=2), fill='tozeroy'
    ), row=1, col=1)

    # Plot 2: Price and Trade Signals
    trades = stats['_trades']
    fig.add_trace(go.Scatter(
        x=df_with_signals.index, y=df_with_signals['Close'], name='Close Price',
        line=dict(color='skyblue', width=1)
    ), row=2, col=1)
    
    if not trades.empty:
        buy_signals = trades[trades['Size'] > 0]
        fig.add_trace(go.Scatter(
            x=buy_signals['EntryTime'], y=buy_signals['EntryPrice'], mode='markers', name='Buy Signal',
            marker=dict(color='#00FE35', size=10, symbol='triangle-up', line=dict(width=1, color='DarkSlateGrey'))
        ), row=2, col=1)
        
        sell_signals = trades[trades['Size'] < 0]
        fig.add_trace(go.Scatter(
            x=sell_signals['ExitTime'], y=sell_signals['ExitPrice'], mode='markers', name='Sell Signal',
            marker=dict(color='#FF006A', size=10, symbol='triangle-down', line=dict(width=1, color='DarkSlateGrey'))
        ), row=2, col=1)

    # Update layout and styling
    fig.update_layout(
        title_text=f'Backtest Performance for {ticker}', title_x=0.5,
        height=800, template='plotly_dark',
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    fig.update_yaxes(title_text="Portfolio Value ($)", row=1, col=1)
    fig.update_yaxes(title_text="Stock Price ($)", row=2, col=1)
    
    return fig.to_html(full_html=False, include_plotlyjs='cdn')