FROM golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod main.go ./
RUN CGO_ENABLED=0 go build -trimpath -o /chat .

FROM scratch
COPY --from=build /chat /chat
USER 65532:65532
ENV MUVI_CHAT_ADDR=:8091
EXPOSE 8091
ENTRYPOINT ["/chat"]
