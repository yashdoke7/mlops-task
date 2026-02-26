FROM python:3.9-slim

WORKDIR /app

# Copy deps first — leverages Docker layer cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source and data
COPY run.py       .
COPY src/         ./src/
COPY config.yaml  .
COPY data.csv     .

# No hardcoded paths — all passed as CLI args
CMD ["python", "run.py",      "--input",    "data.csv",      "--config",   "config.yaml",      "--output",   "metrics.json",      "--log-file", "run.log"]
