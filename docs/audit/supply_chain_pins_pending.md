# Supply chain pins (D-15)

Status on 2026-12-27: the torch hashes and the three base image digests **are pinned**. `docker build` is **NOT RUN**, the Go vulnerability check is **NOT RUN** and Go 1.21 is out of support, so A-AC-16 stays **INCOMPLETE**. (The file name is kept because other documents link to it.)

## Pins

Read on 2026-12-27. Each torch wheel was downloaded and hashed; the result equals the hash on the index page. Each image digest is that of the multi-platform index on `registry-1.docker.io` and equals the SHA-256 of the manifest body.

| Item | SHA-256 | Used in |
|---|---|---|
| `torch-2.16.0+cpu`, cp311, `manylinux_2_28_x86_64` | `b6f70dde4aad8e4f92eddc17631408b6498ae9b0305829fa52fa7a17d0758a4c` | `modules/ballot-validation-ai/requirements-torch.lock` (CI and root `Dockerfile`) |
| `torch-2.16.0+cpu`, cp311, `win_amd64` | `c4cfa1127380c6e59b2c8afdd699f80d6c7007c9187aab2fcaa9a8f5cc9d3b8a` | the same file (CI on Windows) |
| `python:3.11-slim` | `460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d` | `Dockerfile`, both `FROM` lines |
| `golang:1.21-alpine` | `2414035b086e3c42b99654c8b26e6f5b1b1598080d65fd03c7f499552ff4dc94` | chaincode `Dockerfile`, build stage |
| `alpine:3.19` | `6baf43584bcb78f2e5847d1de515f23499913ac9f12bdf834811a3145eb11ca1` | chaincode `Dockerfile`, final stage |

Limits: no hash for other platforms or Python versions. The GPU install line in `README.md` (`pip install torch==2.16.0`) pins the version only, without a hash. `tests/test_supply_chain.py` checks the form of the pins, not that the values are the right ones.

## Renewal

A pinned digest no longer receives security updates of the base image by itself: the tag moves, the digest does not. Renew deliberately, for example at each release and after a security notice for a base image.

- **Image:** `docker buildx imagetools inspect <image>`; take the `Digest:` line at the top (the index, not one platform). Change the `FROM` lines, then run `docker build`.
- **torch:** change the version in `requirements-torch.lock`, download both wheels from `https://download.pytorch.org/whl/cpu`, hash them with `sha256sum`, compare with the `#sha256=` values of the index page, and change `tests/test_supply_chain.py` with it.

## Not run

The root `Dockerfile` and the chaincode `Dockerfile` were never built. To do: `docker build -t ballot-ai .`, then `docker run --rm ballot-ai python -c "import cv2, torch, sklearn"` and `docker run --rm ballot-ai ls -ldn /electoral-local /electoral-local/results /electoral-local/processed /electoral-local/secrets` (expected: `drwx------`, 10001 10001); and `docker build modules/blockchain-ledger/chaincode/ballot`.

## Go 1.21

**Checked (2026-12-26):** with Go 1.24.7, in a temporary copy of the repository with `go 1.24` in `go.mod` and in the local modfile, `go vet ./...` and `go test -count=1 ./...` of the chaincode passed (`ballot`, `ballot/merkle`). The modfile replaces some modules with local copies, so this is not a run with the committed `go.sum`.

**Not changed:** `go.mod` and the chaincode image stay on 1.21. The CI, the image and a Fabric network could not be tested together. According to <https://endoflife.date/go> (read 2026-12-26; `go.dev` was not reachable), Go 1.21 ended on 2024-08-13 and Go 1.24 ended on 2026-02-10; 1.26 and 1.27 were supported. So a move to 1.24 would not reach a supported release.

Steps for a later change:

1. Choose a supported Go release and check which Go version the Fabric peer and `fabric-contract-api-go` in use support (not verified here).
2. In one pull request: `go` line of `go.mod` (and `go.sum` if `go mod tidy` changes it), the `golang:` image of the chaincode `Dockerfile` with its digest. The CI takes its Go version from `go.mod`.
3. Run `gofmt -l .`, `go vet ./...`, `go test -count=1 ./...` without a local modfile, then `docker build` of the chaincode.
4. Install, approve, commit and invoke the chaincode on a Fabric test network.
