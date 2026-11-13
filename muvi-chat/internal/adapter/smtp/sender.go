package smtp

import (
	"context"
	"crypto/tls"
	"net"
	"time"

	"github.com/emersion/go-sasl"
	protocol "github.com/emersion/go-smtp"

	"muvi/chat/internal/domain"
)

type Sender struct {
	Address, Host, Mode, Username, Password string
}

func (s Sender) Send(ctx context.Context, job domain.Email) error {
	conn, err := (&net.Dialer{Timeout: 5 * time.Second}).DialContext(ctx, "tcp", s.Address)
	if err != nil {
		return err
	}
	defer conn.Close()
	stop := context.AfterFunc(ctx, func() { conn.Close() })
	defer stop()

	config := &tls.Config{ServerName: s.Host, MinVersion: tls.VersionTLS12}
	var client *protocol.Client
	switch s.Mode {
	case "tls":
		secure := tls.Client(conn, config)
		if err := secure.HandshakeContext(ctx); err != nil {
			return err
		}
		client = protocol.NewClient(secure)
	case "starttls":
		client, err = protocol.NewClientStartTLS(conn, config)
		if err != nil {
			return err
		}
	default:
		client = protocol.NewClient(conn)
	}
	defer client.Close()
	client.CommandTimeout = 8 * time.Second
	client.SubmissionTimeout = 10 * time.Second
	if s.Username != "" {
		if err := client.Auth(sasl.NewPlainClient("", s.Username, s.Password)); err != nil {
			return err
		}
	}
	if err := client.Mail(job.From, nil); err != nil {
		return err
	}
	if err := client.Rcpt(job.To, nil); err != nil {
		return err
	}
	data, err := client.Data()
	if err != nil {
		return err
	}
	if _, err := data.Write(job.MIME); err != nil {
		return err
	}
	return data.Close()
}
