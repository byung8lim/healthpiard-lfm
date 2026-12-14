FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -q default-mysql-client && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md requirements.txt ./
COPY app ./app
COPY db ./db
COPY scripts ./scripts
RUN pip install --no-cache-dir -r requirements.txt . uvicorn
EXPOSE 8000
