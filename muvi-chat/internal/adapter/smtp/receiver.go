package smtp

import (
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"io"
	"time"

	"github.com/emersion/go-sasl"
	protocol "github.com/emersion/go-smtp"

	"muvi/chat/internal/application"
	"muvi/chat/internal/domain"
)

type Receiver struct {
	Queue              application.EmailQueue
	AllowedFrom        string
	Username, Password string
}

func (r Receiver) NewSession(_ *protocol.Conn) (protocol.Session, error) {
	return &session{receiver: r}, nil
}

type session struct {
	receiver      Receiver
	from, to      string
	authenticated bool
}

func (s *session) Reset()        { s.from, s.to = "", "" }
func (s *session) Logout() error { return nil }
func (s *session) AuthMechanisms() []string {
	return []string{sasl.Plain}
}

func (s *session) Auth(mechanism string) (sasl.Server, error) {
	if mechanism != sasl.Plain {
		return nil, protocol.ErrAuthUnknownMechanism
	}
	return sasl.NewPlainServer(func(identity, username, password string) error {
		actual := sha256.Sum256([]byte(username + "\x00" + password))
		expected := sha256.Sum256([]byte(s.receiver.Username + "\x00" + s.receiver.Password))
		if (identity != "" && identity != username) || subtle.ConstantTimeCompare(actual[:], expected[:]) != 1 {
			return protocol.ErrAuthFailed
		}
		s.authenticated = true
		return nil
	}), nil
}

func (s *session) Mail(from string, _ *protocol.MailOptions) error {
	if !s.authenticated {
		return protocol.ErrAuthRequired
	}
	if from != s.receiver.AllowedFrom {
		return &protocol.SMTPError{Code: 550, Message: "Sender not allowed"}
	}
	s.from, s.to = from, ""
	return nil
}
func (s *session) Rcpt(to string, _ *protocol.RcptOptions) error {
	if s.to != "" || !domain.ValidAddress(to) {
		return &protocol.SMTPError{Code: 550, Message: "Expected one valid recipient"}
	}
	s.to = to
	return nil
}
func (s *session) Data(r io.Reader) error {
	body, err := io.ReadAll(io.LimitReader(r, domain.MaxEmailBytes+1))
	if err != nil {
		return err
	}
	if len(body) > domain.MaxEmailBytes {
		return &protocol.SMTPError{Code: 552, Message: "Email too large"}
	}
	sum := sha256.New()
	sum.Write([]byte(s.from + "\x00" + s.to + "\x00"))
	sum.Write(body)
	job := domain.Email{ID: hex.EncodeToString(sum.Sum(nil)), From: s.from, To: s.to, MIME: body}
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Second)
	defer cancel()
	if err := s.receiver.Queue.Publish(ctx, job); err != nil {
		return &protocol.SMTPError{Code: 451, Message: "Email queue temporarily unavailable"}
	}
	return nil
}
