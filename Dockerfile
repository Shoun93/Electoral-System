# Build từ thư mục gốc repo: docker build -t ballot-ai .
# Base image digest is missing (open point): no registry was reachable to read it.
# TODO: read it with: docker buildx imagetools inspect python:3.11-slim
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app/modules/ballot-validation-ai
COPY dataset /app/dataset
COPY modules/ballot-validation-ai/ ./
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements.lock
# The hash of torch is missing: an open point, see requirements.lock.
# TODO(A-020, D-15): read it on Linux x86-64 with the command below, see the dependency review.
# python -m pip download torch==2.16.0+cpu --no-deps --python-version 3.11 --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu -d /tmp/t && python -m pip hash /tmp/t/*.whl
RUN pip install --no-cache-dir --no-deps torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
RUN pip check
USER 10001:10001
CMD ["python", "main.py"]