# Base image digests (golang, alpine) are missing (open point): no registry was reachable to read them.
# TODO(D-15): see docs/audit/supply_chain_pins_pending.md.
# Go 1.21: check a newer Go with the Fabric modules and CI first, before this image or go.mod changes (same document).
FROM golang:1.21-alpine AS build
WORKDIR /src
COPY . .
RUN go build -o /cc .

FROM alpine:3.19
COPY --from=build /cc /cc
USER 10001:10001
CMD ["/cc"]
