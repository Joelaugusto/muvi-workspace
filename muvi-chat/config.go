package main

import (
	"errors"
	"net"
	"net/url"
	"os"

	"muvi/chat/internal/domain"
)

type settings struct {
	token, httpAddr, smtpAddr, mongoURI, database                        string
	amqpURL, queue, smtpHost, smtpPort, smtpMode                         string
	smtpUser, smtpPassword, keycloakFrom, keycloakUser, keycloakPassword string
}

func environment(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}

func loadSettings() (settings, error) {
	c := settings{
		token: os.Getenv("MUVI_CHAT_RELAY_TOKEN"), httpAddr: environment("MUVI_CHAT_ADDR", "127.0.0.1:8091"),
		smtpAddr: os.Getenv("MUVI_CHAT_SMTP_ADDR"), mongoURI: os.Getenv("MUVI_CHAT_MONGODB_URI"),
		database: environment("MUVI_CHAT_MONGODB_DATABASE", "muvi_chat"),
		amqpURL:  os.Getenv("MUVI_CHAT_AMQP_URL"), queue: environment("MUVI_CHAT_EMAIL_QUEUE", "muvi.email"),
		smtpHost: os.Getenv("MUVI_CHAT_SMTP_HOST"), smtpPort: environment("MUVI_CHAT_SMTP_PORT", "587"),
		smtpMode: environment("MUVI_CHAT_SMTP_MODE", "starttls"),
		smtpUser: os.Getenv("MUVI_CHAT_SMTP_USERNAME"), smtpPassword: os.Getenv("MUVI_CHAT_SMTP_PASSWORD"),
		keycloakFrom:     os.Getenv("MUVI_CHAT_KEYCLOAK_FROM"),
		keycloakUser:     os.Getenv("MUVI_CHAT_KEYCLOAK_SMTP_USER"),
		keycloakPassword: os.Getenv("MUVI_CHAT_KEYCLOAK_SMTP_PASSWORD"),
	}
	if len(c.token) < 24 {
		return c, errors.New("MUVI_CHAT_RELAY_TOKEN requires at least 24 characters")
	}
	if c.mongoURI == "" || c.amqpURL == "" || c.smtpHost == "" {
		return c, errors.New("configure MUVI_CHAT_MONGODB_URI, MUVI_CHAT_AMQP_URL and MUVI_CHAT_SMTP_HOST")
	}
	for _, address := range []string{c.httpAddr, net.JoinHostPort(c.smtpHost, c.smtpPort)} {
		if _, _, err := net.SplitHostPort(address); err != nil {
			return c, errors.New("invalid chat address")
		}
	}
	if c.smtpAddr != "" && (!domain.ValidAddress(c.keycloakFrom) || c.keycloakUser == "" || len(c.keycloakPassword) < 16) {
		return c, errors.New("SMTP ingress requires a sender, username and password")
	}
	if c.smtpMode != "starttls" && c.smtpMode != "tls" && c.smtpMode != "plain" {
		return c, errors.New("MUVI_CHAT_SMTP_MODE must be starttls, tls or plain")
	}
	if (c.smtpUser == "") != (c.smtpPassword == "") || (c.smtpMode == "plain" && c.smtpUser != "") {
		return c, errors.New("SMTP authentication requires credentials and TLS")
	}
	if os.Getenv("MUVI_CHAT_ENV") == "production" {
		broker, err := url.Parse(c.amqpURL)
		if c.smtpMode == "plain" || err != nil || broker.Scheme != "amqps" {
			return c, errors.New("production requires encrypted SMTP and AMQP")
		}
	}
	return c, nil
}
