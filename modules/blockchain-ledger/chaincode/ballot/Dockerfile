# Base image digests (golang, alpine) are missing (open point): no registry was reachable to read them.
# TODO: read them with: docker buildx imagetools inspect golang:1.21-alpine
#       and: docker buildx imagetools inspect alpine:3.19
# Go 1.21: check a newer Go with the Fabric modules and CI first, before this image or go.mod changes.
FROM golang:1.21-alpine AS build
WORKDIR /src
COPY . .
RUN go build -o /cc .

FROM alpine:3.19
COPY --from=build /cc /cc
USER 10001:10001
CMD ["/cc"]
