package main

import (
	"context"
	"errors"
	"log"
	"net"
	"net/http"
	"os/signal"
	"syscall"
	"time"

	smtpprotocol "github.com/emersion/go-smtp"
	"go.mongodb.org/mongo-driver/v2/mongo"
	"go.mongodb.org/mongo-driver/v2/mongo/options"

	"muvi/chat/internal/adapter/httpapi"
	"muvi/chat/internal/adapter/mongodb"
	"muvi/chat/internal/adapter/rabbitmq"
	"muvi/chat/internal/adapter/smtp"
	"muvi/chat/internal/application"
	"muvi/chat/internal/domain"
)

func main() {
	if err := run(); err != nil {
		log.Fatal(err)
	}
}

func run() error {
	cfg, err := loadSettings()
	if err != nil {
		return err
	}
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	db, err := mongo.Connect(options.Client().ApplyURI(cfg.mongoURI).SetServerSelectionTimeout(5 * time.Second))
	if err != nil {
		return errors.New("MongoDB configuration is invalid")
	}
	defer func() {
		ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
		defer cancel()
		_ = db.Disconnect(ctx)
	}()
	startup, cancel := context.WithTimeout(ctx, 15*time.Second)
	store, err := mongodb.New(startup, db.Database(cfg.database))
	cancel()
	if err != nil {
		return errors.New("MongoDB initialization failed")
	}

	queue := &rabbitmq.EmailQueue{URL: cfg.amqpURL, Name: cfg.queue}
	defer queue.Close()
	workerDone := make(chan struct{})
	go func() {
		defer close(workerDone)
		queue.Run(ctx, application.EmailDelivery{
			Receipts: store,
			Sender: smtp.Sender{Address: net.JoinHostPort(cfg.smtpHost, cfg.smtpPort), Host: cfg.smtpHost,
				Mode: cfg.smtpMode, Username: cfg.smtpUser, Password: cfg.smtpPassword},
		})
	}()
	defer func() { stop(); <-workerDone }()

	mux := http.NewServeMux()
	relay := httpapi.NewRelay(cfg.token)
	relay.Routes(mux)
	relay.Communications(mux, application.Archive{Store: store, Signal: relay.Signal}, queue)
	server := &http.Server{
		Addr: cfg.httpAddr, Handler: mux, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 10 * time.Second,
		IdleTimeout: 60 * time.Second, MaxHeaderBytes: 32 << 10,
	}
	failures := make(chan error, 2)
	go func() { failures <- server.ListenAndServe() }()
	defer server.Close()

	if cfg.smtpAddr != "" {
		receiver := smtpprotocol.NewServer(smtp.Receiver{Queue: queue, AllowedFrom: cfg.keycloakFrom, Username: cfg.keycloakUser, Password: cfg.keycloakPassword})
		receiver.Addr = cfg.smtpAddr
		receiver.Domain = "muvi-chat"
		receiver.ReadTimeout = 10 * time.Second
		receiver.WriteTimeout = 10 * time.Second
		receiver.MaxMessageBytes = domain.MaxEmailBytes
		receiver.MaxRecipients = 1
		receiver.AllowInsecureAuth = true // SMTP ingress is restricted to the private container network.
		go func() { failures <- receiver.ListenAndServe() }()
		defer receiver.Close()
	}
	select {
	case <-ctx.Done():
		return nil
	case err := <-failures:
		return err
	}
}
