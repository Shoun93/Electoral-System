# Dependency review, 2026-12-24 (WP-06A)

Status: Independently reviewed on 2026-12-24 (PASS WITH CORRECTIONS); corrections applied. It closes no finding.

Findings addressed: A-020, A-021, D-004, D-005, D-006. A-AC-16 is not complete while the open points below remain.

## Method

- Versions: the `pip freeze` of the CI run on `main` at `1dcb435` (Python 3.11, Linux x86-64), 24 packages and torch.
- For each one, `https://pypi.org/pypi/<name>/<version>/json` was read on 2026-12-24 and its field `vulnerabilities` was listed. For torch the PyPI release `2.16.0` was read, because PyPI has no `+cpu` builds.
- Limits: the result is only what PyPI reports on that date. It does not cover native libraries bundled inside the wheels (for example in OpenCV), the CPU build of torch as a separate file, or system packages of the container images.

## Python packages

| Package | Version | Vulnerabilities reported by PyPI |
|---|---|---|
| cffi | 2.1.1 | none |
| cloudpickle | 3.1.3 | none |
| cryptography | 51.0.1 | none |
| filelock | 4.6.1 | none |
| fsspec | 2026.9.0 | none |
| Jinja2 | 3.1.6 | none |
| joblib | 1.6.0 | none |
| MarkupSafe | 3.0.3 | none |
| mpmath | 1.3.0 | none |
| narwhals | 2.31.0 | none |
| networkx | 3.6.1 | none |
| numpy | 2.4.6 | none |
| opencv-python-headless | 5.1.0.95 | none |
| pandas | 3.1.2 | none |
| pillow | 13.0.0 | GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940), no fixed version listed |
| pycparser | 3.12 | none |
| python-dateutil | 4.0.0 | none |
| PyYAML | 6.0.5 | none |
| scikit-learn | 1.9.1 | none |
| scipy | 1.17.1 | none |
| sympy | 1.14.0 | none |
| threadpoolctl | 3.8.0 | none |
| torch | 2.16.0+cpu | none |
| typing_extensions | 4.16.0 | none |
| tzdata | 2026.6 | none |

### Pillow, GHSA-rr9w-vmjp-9cg9

- Effect: an integer overflow in the divide and modulo operators of `PIL.ImageMath` can crash the process, when such an operation with operand `-1` runs on a crafted 32-bit image.
- Fixed version: the PyPI record lists none. The [Debian security tracker](https://security-tracker.debian.org/tracker/CVE-2026-137940) says Pillow before 13.1.0 is affected. PyPI had no 13.1.0 on 2026-12-24 (newest release: 13.0.0), so no upgrade was possible.
- Use in this repository: a search of the tracked files finds no `ImageMath`. The affected operation is therefore not called by this code.
- Open: upgrade when a fixed release exists.

## Go modules

The vulnerability check of the Go modules is **NOT RUN**: the advisory database (`vuln.go.dev`) was not reachable (HTTP 403 from the network policy). No statement about vulnerabilities in these modules is made.

Modules of `modules/blockchain-ledger/chaincode/ballot/go.mod`:

| Module | Version | Use |
|---|---|---|
| github.com/hyperledger/fabric-contract-api-go/v2 | v2.2.0 | direct |
| github.com/go-openapi/jsonpointer | v0.21.0 | indirect |
| github.com/go-openapi/jsonreference | v0.21.0 | indirect |
| github.com/go-openapi/spec | v0.21.0 | indirect |
| github.com/go-openapi/swag | v0.23.0 | indirect |
| github.com/hyperledger/fabric-chaincode-go/v2 | v2.0.0 | indirect |
| github.com/hyperledger/fabric-protos-go-apiv2 | v0.3.4 | indirect |
| github.com/josharian/intern | v1.0.0 | indirect |
| github.com/mailru/easyjson | v0.7.7 | indirect |
| github.com/xeipuuv/gojsonpointer | v0.0.0-20190905194746-02993c407bfb | indirect |
| github.com/xeipuuv/gojsonreference | v0.0.0-20180127040603-bd5ef7bd5415 | indirect |
| github.com/xeipuuv/gojsonschema | v1.2.0 | indirect |
| golang.org/x/net | v0.28.0 | indirect |
| golang.org/x/sys | v0.24.0 | indirect |
| golang.org/x/text | v0.17.0 | indirect |
| google.golang.org/genproto/googleapis/rpc | v0.0.0-20240814211410-ddb44dafa142 | indirect |
| google.golang.org/grpc | v1.67.0 | indirect |
| google.golang.org/protobuf | v1.36.1 | indirect |
| gopkg.in/yaml.v3 | v3.0.1 | indirect |

**Go toolchain:** the CI installs exactly Go 1.21.0, the version in `go.mod` (the chaincode job log of 2026-12-23 says `go version go1.21.0`), so it lacks the later fixes of the 1.21 line. The chaincode Dockerfile (`golang:1.21-alpine`) takes the newest 1.21 image. The line itself no longer receives fixes: under the [Go release policy](https://go.dev/doc/devel/release#policy) a release line is supported only until two newer major releases exist. The page was not reachable in this session; the statement rests on the policy as known before. `go.mod` and `go.sum` are outside this work package.

## Open points

1. **torch hash is missing.** torch is installed at an exact version from the PyTorch CPU index, without a hash, because the index could not be reached to read it. The version is fixed, but the content of the file is not proven. Code from that file would run beside the ballot data and the salt key. This must be closed before any real data is used.
2. **Three base image digests are missing:** `python:3.11-slim`, `golang:1.21-alpine`, `alpine:3.19`. No registry was reachable.
3. **Go advisories:** NOT RUN (see above).
4. **Go toolchain:** the CI uses 1.21.0, and the 1.21 line no longer receives fixes (see above).
5. **Pillow GHSA-rr9w-vmjp-9cg9** (see above).
6. **Not locked:** the Python 3.11 patch version; pip; setuptools, which is a real dependency of torch (`setuptools>=77.0.3`) and comes from the CI runner or the base image; the apt package `fonts-dejavu-core`; and the runner label `ubuntu-latest`. `requirements.txt` still has lower limits only; a local installation that uses it is not locked.
7. **Not run:** no image was built or started, and the new workflow has not run yet.
8. **Container user:** the images now run as user 10001. Results, cache, run models and the processed dataset go to `/electoral-local` (`configs/config.yaml`), not to folders in the image. User 10001 cannot create that folder, so a folder must be mounted there, and it must be writable by that user. The folders `results` and `processed` and the secrets folder (`BALLOT_SECRETS_DIR`) must belong to that user with mode 0700. The `docker run` command in the README does not ensure this. Today `main.py` stops at the approval gate before it writes. This must be solved before an approved run in a container.
9. **Chaincode image built from its own folder:** the root `.dockerignore` does not protect it. `COPY . .` would copy a key from that folder into the build stage.

## 2026-12-26 (H-10)

This section closes no finding. A-020 stays open (D-15). The install commands did not change.

- **torch hash (open point 1):** still missing, because `download.pytorch.org` is refused in this workspace. Read it on Linux x86-64:

  `python -m pip download torch==2.16.0+cpu --no-deps --python-version 3.11 --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu -d /tmp/t && python -m pip hash /tmp/t/*.whl`

  The value goes into a lock file as `torch==2.16.0+cpu --hash=sha256:<value>`. The workflow (two install steps) and the root `Dockerfile` must then install torch from that file with `--require-hashes`, `--no-deps` and the same `--index-url`, so that the check covers torch. `tests/test_supply_chain.py` (the exception `TORCH_INSTALL` and the lock check) changes with it. A file of its own avoids a second index for the packages of `requirements.lock`.
- **Base image digests (open point 2):** still missing. Read each with `docker buildx imagetools inspect <image>` for `python:3.11-slim`, `golang:1.21-alpine` and `alpine:3.19`.
- **Go toolchain (open point 4):** unchanged. A new Go version needs a check with the Fabric modules and CI first; `go.mod` did not change.
- **Chaincode image (open point 9):** `modules/blockchain-ledger/chaincode/ballot/.dockerignore` now keeps keys, certificates, `.env`, wallets, `organizations`, MSP material, archives and `.git` out of the build context. A test checks the patterns only; no image was built. A secret under another file name is not excluded.

## 2026-12-27 (W5)

This section closes no finding by itself; A-AC-16 stays INCOMPLETE. The statements above keep their date.

- **Open points 1 and 2:** the SHA-256 hashes of `torch==2.16.0+cpu` (Linux x86-64 and Windows x86-64, Python 3.11) are in `requirements-torch.lock`, and every `FROM` of both Dockerfiles names a digest. Values and renewal: [`supply_chain_pins_pending.md`](supply_chain_pins_pending.md). A pinned digest no longer receives base image security updates by itself.
- **Still open:** `docker build` NOT RUN; Go vulnerability check NOT RUN; Go 1.21 is out of support.
