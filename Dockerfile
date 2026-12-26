# Build từ thư mục gốc repo: docker build -t ballot-ai .
# This image was never built: no Docker daemon and no registry was reachable when it was written.
# Base image digest is missing (open point), for both FROM lines.
# TODO(D-15): see docs/audit/supply_chain_pins_pending.md.
FROM python:3.11-slim AS build
WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
COPY modules/ballot-validation-ai/requirements.lock ./
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements.lock
# The hash of torch is missing: an open point, see requirements.lock.
# TODO(A-020, D-15): see docs/audit/supply_chain_pins_pending.md.
RUN pip install --no-cache-dir --no-deps torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
RUN pip check

FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /opt/venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
WORKDIR /app/modules/ballot-validation-ai
COPY dataset /app/dataset
COPY modules/ballot-validation-ai/main.py modules/ballot-validation-ai/predict.py ./
COPY modules/ballot-validation-ai/src ./src
COPY modules/ballot-validation-ai/configs ./configs
# config.yaml ghi ra ../../../electoral-local; thư mục được mount vào sẽ thay thư mục tạo sẵn này.
RUN install -d -o 10001 -g 10001 -m 0700 /electoral-local /electoral-local/results /electoral-local/processed /electoral-local/secrets
USER 10001:10001
CMD ["python", "main.py"]
