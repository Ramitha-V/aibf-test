import os
import uuid
import json
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from azure.storage.queue import QueueClient
from azure.storage.blob import BlobServiceClient

# --- Configuration ---
connect_str = os.getenv('AZURE_STORAGE_CONNECTION_STRING')
queue_name = "jobs"
blob_container_name = "results"

app = FastAPI(title="AI Trading Backtester")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# --- Endpoints ---

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Serves the main input form."""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/run", response_class=RedirectResponse)
async def run_backtest_submit(ticker: str = Form(...), start_date: str = Form(...), end_date: str = Form(...)):
    """Receives the form, creates a job, and redirects to the processing page."""
    job_id = str(uuid.uuid4())
    job_data = {
        "ticker": ticker,
        "start_date": start_date,
        "end_date": end_date,
        "job_id": job_id
    }
    
    # Send the job to the Azure Queue
    queue_client = QueueClient.from_connection_string(connect_str, queue_name)
    queue_client.send_message(json.dumps(job_data))
    
    # Redirect the user to the processing page
    return RedirectResponse(url=f"/processing/{job_id}", status_code=303)

@app.get("/processing/{job_id}", response_class=HTMLResponse)
async def get_processing_page(request: Request, job_id: str):
    """Shows a page that waits for the job to complete."""
    return templates.TemplateResponse("processing.html", {"request": request, "job_id": job_id})

@app.get("/status/{job_id}", response_class=Response)
async def get_job_status(job_id: str):
    """API endpoint for the front-end to poll for job completion."""
    blob_service_client = BlobServiceClient.from_connection_string(connect_str)
    blob_client = blob_service_client.get_blob_client(container=blob_container_name, blob=f"{job_id}_metrics.json")
    
    if blob_client.exists():
        return Response(content=json.dumps({"status": "complete"}), media_type="application/json")
    else:
        return Response(content=json.dumps({"status": "processing"}), media_type="application/json")

@app.get("/results/{job_id}", response_class=HTMLResponse)
async def get_results_page(request: Request, job_id: str):
    """Displays the final results fetched from blob storage."""
    blob_service_client = BlobServiceClient.from_connection_string(connect_str)
    
    # Fetch metrics
    blob_client_metrics = blob_service_client.get_blob_client(container=blob_container_name, blob=f"{job_id}_metrics.json")
    metrics_data = json.loads(blob_client_metrics.download_blob().readall())
    
    # Fetch plot
    blob_client_plot = blob_service_client.get_blob_client(container=blob_container_name, blob=f"{job_id}_plot.html")
    plot_html = blob_client_plot.download_blob().readall().decode("utf-8")

    # Fetch ticker from metrics data
    ticker_name = metrics_data.get("Ticker", "Backtest")

    context = {
        "request": request,
        "ticker": ticker_name, 
        "metrics": metrics_data,
        "plot_html": plot_html
    }
    return templates.TemplateResponse("results.html", context)