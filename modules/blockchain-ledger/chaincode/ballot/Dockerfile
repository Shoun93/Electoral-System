# Base image digests (golang, alpine) are missing (open point): no registry was reachable to read them.
FROM golang:1.21-alpine AS build
WORKDIR /src
COPY . .
RUN go build -o /cc .

FROM alpine:3.19
COPY --from=build /cc /cc
USER 10001:10001
CMD ["/cc"]
