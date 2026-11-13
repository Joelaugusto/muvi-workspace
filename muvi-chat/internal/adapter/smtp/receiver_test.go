package smtp

import (
	"context"
	"errors"
	"strings"
	"testing"

	protocol "github.com/emersion/go-smtp"

	"muvi/chat/internal/domain"
)

type emailQueue struct {
	items       []domain.Email
	unavailable bool
}

func (q *emailQueue) Publish(_ context.Context, email domain.Email) error {
	if q.unavailable {
		return errors.New("broker unavailable")
	}
	if err := email.Validate(); err != nil {
		return err
	}
	q.items = append(q.items, email)
	return nil
}

func TestReceiverRequiresAuthenticationAndBrokerConfirmation(t *testing.T) {
	q := &emailQueue{}
	r := Receiver{Queue: q, AllowedFrom: "accounts@muvi.test", Username: "keycloak", Password: "testing-credential"}
	s := &session{receiver: r}
	if err := s.Mail(r.AllowedFrom, nil); !errors.Is(err, protocol.ErrAuthRequired) {
		t.Fatalf("anonymous SMTP envelope accepted: %v", err)
	}
	auth, err := s.Auth("PLAIN")
	if err != nil {
		t.Fatal(err)
	}
	if _, _, err = auth.Next([]byte("\x00keycloak\x00incorrect")); !errors.Is(err, protocol.ErrAuthFailed) {
		t.Fatalf("invalid credentials accepted: %v", err)
	}
	auth, _ = s.Auth("PLAIN")
	if _, _, err = auth.Next([]byte("\x00keycloak\x00testing-credential")); err != nil {
		t.Fatal(err)
	}
	if err := s.Mail("other@example.test", nil); err == nil {
		t.Fatal("forged sender accepted")
	}
	if err := s.Mail(r.AllowedFrom, nil); err != nil {
		t.Fatal(err)
	}
	if err := s.Rcpt("new-user@example.test", nil); err != nil {
		t.Fatal(err)
	}
	if err := s.Rcpt("other-user@example.test", nil); err == nil {
		t.Fatal("second recipient accepted")
	}
	mime := "Subject: Confirm your address\r\n\r\nFollow the link."
	q.unavailable = true
	if err := s.Data(strings.NewReader(mime)); err == nil {
		t.Fatal("SMTP success without broker confirmation")
	}
	q.unavailable = false
	for range 2 {
		if err := s.Data(strings.NewReader(mime)); err != nil {
			t.Fatal(err)
		}
	}
	if len(q.items) != 2 || q.items[0].ID != q.items[1].ID || string(q.items[0].MIME) != mime {
		t.Fatal("SMTP relay did not preserve the email and its retry identity")
	}
}
