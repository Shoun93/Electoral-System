# Supply chain pins that are still missing (D-15)

Status on 2026-12-26: **NOT RUN**. In the workspace where this was written the proxy refused `download.pytorch.org` and `registry-1.docker.io`, and there was no Docker daemon. No hash and no digest was read, and none is filled in. Do not take the hash of the PyPI file `torch 2.16.0`: it is another build.

Run the commands on Linux x86-64 with Python 3.11 (the image commands need Docker with buildx).

## Pins

| Item | Used in | Command to read it | Where the value goes | How to check it |
|---|---|---|---|---|
| SHA-256 of `torch==2.16.0+cpu` | `.github/workflows/phase1-tests.yml` (two install steps), `Dockerfile` | `python -m pip download torch==2.16.0+cpu --no-deps --python-version 3.11 --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu -d /tmp/t && python -m pip hash /tmp/t/*.whl` | A lock file of its own, `modules/ballot-validation-ai/requirements-torch.lock`: `torch==2.16.0+cpu --hash=sha256:<value>` | Install with `pip install --no-cache-dir --require-hashes --no-deps -r requirements-torch.lock --index-url https://download.pytorch.org/whl/cpu`, then `pip check` and the unit tests |
| Digest of `python:3.11-slim` | `Dockerfile`, both `FROM` lines | `docker buildx imagetools inspect python:3.11-slim` | `FROM python:3.11-slim@sha256:<value>` | `docker build -t ballot-ai .` |
| Digest of `golang:1.21-alpine` | `modules/blockchain-ledger/chaincode/ballot/Dockerfile`, build stage | `docker buildx imagetools inspect golang:1.21-alpine` | `FROM golang:1.21-alpine@sha256:<value> AS build` | `docker build modules/blockchain-ledger/chaincode/ballot` |
| Digest of `alpine:3.19` | the same file, final stage | `docker buildx imagetools inspect alpine:3.19` | `FROM alpine:3.19@sha256:<value>` | the same build |

Use the value of the line `Digest:` at the top of the output (the index), not the digest of one platform.

When torch moves to a lock file, `tests/test_supply_chain.py` changes with it (the exception `TORCH_INSTALL`, the lock check and the list of files that a stage copies), and the `Dockerfile` must copy the new file in its first stage.

The root `Dockerfile` was never built. After the pins: `docker build -t ballot-ai .`, then `docker run --rm ballot-ai python -c "import cv2, torch, sklearn"` and `docker run --rm ballot-ai ls -ldn /electoral-local /electoral-local/results /electoral-local/processed /electoral-local/secrets` (expected: `drwx------`, 10001 10001).

## Go 1.21

**Checked (2026-12-26):** with Go 1.24.7, in a temporary copy of the repository with `go 1.24` in `go.mod` and in the local modfile, `go vet ./...` and `go test -count=1 ./...` of the chaincode passed (`ballot`, `ballot/merkle`). The modfile replaces some modules with local copies, so this is not a run with the committed `go.sum`.

**Not changed:** `go.mod` and the chaincode image stay on 1.21. The CI, the image and a Fabric network could not be tested together. According to <https://endoflife.date/go> (read 2026-12-26; `go.dev` was not reachable), Go 1.21 ended on 2024-08-13 and Go 1.24 ended on 2026-02-10; 1.26 and 1.27 were supported. So a move to 1.24 would not reach a supported release.

Steps for a later change:

1. Choose a supported Go release and check which Go version the Fabric peer and `fabric-contract-api-go` in use support (not verified here).
2. In one pull request: `go` line of `go.mod` (and `go.sum` if `go mod tidy` changes it), the `golang:` image of the chaincode `Dockerfile` with its digest. The CI takes its Go version from `go.mod`.
3. Run `gofmt -l .`, `go vet ./...`, `go test -count=1 ./...` without a local modfile, then `docker build` of the chaincode.
4. Install, approve, commit and invoke the chaincode on a Fabric test network.
