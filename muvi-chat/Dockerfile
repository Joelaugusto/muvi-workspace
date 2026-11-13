FROM golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY *.go ./
COPY internal ./internal
RUN CGO_ENABLED=0 go build -trimpath -o /chat .

FROM scratch
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/
COPY --from=build /chat /chat
USER 65532:65532
ENV MUVI_CHAT_ADDR=:8091
EXPOSE 8091 2525
ENTRYPOINT ["/chat"]
