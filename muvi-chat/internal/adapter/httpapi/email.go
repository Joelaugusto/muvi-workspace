package httpapi

import (
	"bytes"
	"encoding/base64"
	"fmt"
	"mime"
	"strings"
	"time"

	"muvi/chat/internal/domain"
)

type EmailCommand struct {
	ID        string     `json:"id"`
	From      string     `json:"from"`
	To        string     `json:"to"`
	Subject   string     `json:"subject"`
	Text      string     `json:"text"`
	ExpiresAt *time.Time `json:"expiresAt,omitempty"`
}

func (c EmailCommand) email() (domain.Email, error) {
	if !domain.ValidAddress(c.From) || !domain.ValidAddress(c.To) ||
		strings.TrimSpace(c.Subject) == "" || len(c.Subject) > 160 ||
		strings.ContainsAny(c.Subject, "\r\n\x00") || strings.TrimSpace(c.Text) == "" ||
		len(c.Text) > 8192 {
		return domain.Email{}, domain.ErrInvalid
	}
	// Validate the ID before interpolating it into a MIME header.
	email := domain.Email{ID: c.ID, From: c.From, To: c.To, MIME: []byte(c.Text), ExpiresAt: c.ExpiresAt}
	if err := email.Validate(); err != nil {
		return domain.Email{}, err
	}
	var body bytes.Buffer
	fmt.Fprintf(&body, "From: %s\r\nTo: %s\r\nSubject: %s\r\nDate: %s\r\nMessage-ID: <%s@muvi-notifications>\r\n",
		c.From, c.To, mime.QEncoding.Encode("UTF-8", c.Subject), time.Now().UTC().Format(time.RFC1123Z), c.ID)
	body.WriteString("MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n")
	encoded := base64.StdEncoding.EncodeToString([]byte(c.Text))
	for len(encoded) > 76 {
		body.WriteString(encoded[:76] + "\r\n")
		encoded = encoded[76:]
	}
	body.WriteString(encoded + "\r\n")
	email.MIME = body.Bytes()
	return email, nil
}
