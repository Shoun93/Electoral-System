# Build từ thư mục gốc repo: docker build -t ballot-ai .
# Only for x86-64: requirements-torch.lock has no aarch64 hash, so on arm64 the torch install is expected to fail.
# This image was never built: no Docker daemon and no registry was reachable when it was written.
# Base images are pinned by the digest of the multi-platform index (read on 2026-12-27). A pinned digest gets no
# security updates of the base image by itself: renew it deliberately, see docs/audit/supply_chain_pins_pending.md.
FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d AS build
WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
COPY modules/ballot-validation-ai/requirements.lock modules/ballot-validation-ai/requirements-torch.lock ./
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements.lock
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements-torch.lock --index-url https://download.pytorch.org/whl/cpu
RUN pip check

FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d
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
