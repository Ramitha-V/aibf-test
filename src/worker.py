import os
import json
import time
from azure.storage.queue import QueueClient
from azure.storage.blob import BlobServiceClient
from data_handler import fetch_data, add_features_and_labels
from model_trainer import train_model, get_signals
from backtest_engine import run_backtest
from visualizations import generate_results_plot

connect_str = os.getenv('AZURE_STORAGE_CONNECTION_STRING')
queue_name = "jobs"
blob_container_name = "results"

def process_queue_message():
    print("Worker starting... looking for jobs.")
    queue_client = QueueClient.from_connection_string(connect_str, queue_name)
    blob_service_client = BlobServiceClient.from_connection_string(connect_str)

    while True:
        try:
            messages = queue_client.receive_messages(messages_per_page=1, visibility_timeout=30*60)
            for message in messages:
                job_data = json.loads(message.content)
                job_id = job_data['job_id']
                ticker = job_data['ticker']
                print(f"Processing job {job_id} for {ticker}")

                try:
                    raw_df = fetch_data(ticker, job_data['start_date'], job_data['end_date'])
                    prepared_df = add_features_and_labels(raw_df.copy())
                    model = train_model(prepared_df.copy())
                    df_with_signals = get_signals(model, prepared_df.copy())
                    stats, bt = run_backtest(df_with_signals.copy())

                    plot_html = generate_results_plot(stats, df_with_signals, ticker)
                    metrics_dict = {
                        'Ticker': ticker,
                        'Total Return (%)': f"{stats.get('Return [%]', 0):.2f}",
                        'Buy & Hold Return (%)': f"{stats.get('Buy & Hold Return [%]', 0):.2f}",
                        'Sharpe Ratio': f"{stats.get('Sharpe Ratio', 0):.2f}",
                        'Max Drawdown (%)': f"{stats.get('Max. Drawdown [%]', 0):.2f}",
                        'Win Rate (%)': f"{stats.get('Win Rate [%]', 0):.2f}",
                        'Total Trades': f"{stats.get('# Trades', 0)}",
                        'Final Equity ($)': f"${stats.get('Equity Final [$]', 0):,.2f}",
                        'Best Trade (%)': f"{stats.get('Best Trade [%]', 0):.2f}",
                        'Worst Trade (%)': f"{stats.get('Worst Trade [%]', 0):.2f}",
                        'Profit Factor': f"{stats.get('Profit Factor', 0):.2f}",
                    }
                    if not df_with_signals.empty:
                        last_signal = df_with_signals['Signal'].iloc[-1]
                        if last_signal == 1:
                            metrics_dict['final_signal_text'], metrics_dict['final_signal_class'] = 'BUY', 'success'
                        elif last_signal == -1:
                            metrics_dict['final_signal_text'], metrics_dict['final_signal_class'] = 'SELL', 'danger'
                        else:
                            metrics_dict['final_signal_text'], metrics_dict['final_signal_class'] = 'HOLD', 'secondary'
                except Exception as e:
                    print(f"ERROR processing job {job_id}: {e}")
                    plot_html = f"<h1>An error occurred during backtesting for job {job_id}.</h1><p>{e}</p>"
                    metrics_dict = {"error": str(e), "Ticker": ticker}

                # Save results to Blob Storage
                blob_client_plot = blob_service_client.get_blob_client(container=blob_container_name, blob=f"{job_id}_plot.html")
                blob_client_plot.upload_blob(plot_html, overwrite=True)
                blob_client_metrics = blob_service_client.get_blob_client(container=blob_container_name, blob=f"{job_id}_metrics.json")
                blob_client_metrics.upload_blob(json.dumps(metrics_dict), overwrite=True)
                
                queue_client.delete_message(message)
                print(f"Job {job_id} finished.")

            print("No new jobs. Waiting...")
            time.sleep(10)
        except Exception as e:
            print(f"Worker loop error: {e}")
            time.sleep(30)

if __name__ == '__main__':
    process_queue_message()