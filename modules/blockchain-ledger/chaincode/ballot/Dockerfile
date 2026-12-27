# Base images are pinned by the digest of the multi-platform index (read on 2026-12-27). A pinned digest gets no
# security updates of the base image by itself: renew it deliberately, see docs/audit/supply_chain_pins_pending.md.
# Go 1.21: check a newer Go with the Fabric modules and CI first, before this image or go.mod changes (same document).
FROM golang:1.21-alpine@sha256:2414035b086e3c42b99654c8b26e6f5b1b1598080d65fd03c7f499552ff4dc94 AS build
WORKDIR /src
COPY . .
RUN go build -o /cc .

FROM alpine:3.19@sha256:6baf43584bcb78f2e5847d1de515f23499913ac9f12bdf834811a3145eb11ca1
COPY --from=build /cc /cc
USER 10001:10001
CMD ["/cc"]
