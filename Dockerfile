# Build từ thư mục gốc repo: docker build -t ballot-ai .
# Base image digest is missing (open point): no registry was reachable to read it.
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app/modules/ballot-validation-ai
COPY dataset /app/dataset
COPY modules/ballot-validation-ai/ ./
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements.lock
# The hash of torch is missing: an open point, see requirements.lock.
RUN pip install --no-cache-dir --no-deps torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
RUN pip check
USER 10001:10001
CMD ["python", "main.py"]