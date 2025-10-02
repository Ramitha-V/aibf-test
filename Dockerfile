FROM python:3.11

# Install system dependencies, including build tools and supervisor
RUN apt-get update && apt-get install -y build-essential supervisor

# Set the working directory
WORKDIR /app

# Copy and install Python packages
COPY requirements.txt .
RUN python -m pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy the supervisor config file
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Copy the application code
COPY ./src /app/src
COPY ./static /app/static
COPY ./templates /app/templates

# Expose the port Gunicorn will run on
EXPOSE 8000

# The command to run supervisor, which will start both gunicorn and the worker
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/supervisord.conf"]