package domain

import (
	"errors"
	"net/mail"
	"regexp"
	"strings"
	"time"
	"unicode/utf8"
)

var (
	ErrInvalid  = errors.New("invalid communication")
	ErrConflict = errors.New("message ID already in use")
	uuid        = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
	messageID   = regexp.MustCompile(`^[A-Za-z0-9_-]{1,100}$`)
)

func IsUUID(value string) bool { return uuid.MatchString(value) }

type Message struct {
	ID        string    `json:"id"`
	Kind      string    `json:"kind"`
	ThreadID  string    `json:"threadId"`
	BuyerID   string    `json:"buyerId"`
	SellerID  string    `json:"sellerId"`
	ActorID   string    `json:"actorId"`
	Text      string    `json:"text"`
	FileURL   string    `json:"fileUrl"`
	Revision  int64     `json:"revision"`
	CreatedAt time.Time `json:"createdAt"`
}

func (m Message) Validate() error {
	attachment := m.FileURL == "" || (strings.HasPrefix(m.FileURL, "/api/files/") &&
		IsUUID(strings.TrimPrefix(m.FileURL, "/api/files/")))
	if !IsUUID(m.ID) || !IsUUID(m.ThreadID) || !IsUUID(m.BuyerID) || !IsUUID(m.SellerID) ||
		!IsUUID(m.ActorID) || m.CreatedAt.IsZero() || !attachment ||
		strings.TrimSpace(m.Text) == "" || utf8.RuneCountInString(m.Text) > 2000 {
		return ErrInvalid
	}
	if (m.Kind == "conversation" && m.Revision > 0) || (m.Kind == "order" && m.Revision == 0) {
		return nil
	}
	return ErrInvalid
}

const MaxEmailBytes = 512 << 10

// Email contains an SMTP envelope and the original MIME message.
type Email struct {
	ID        string     `json:"id"`
	From      string     `json:"from"`
	To        string     `json:"to"`
	MIME      []byte     `json:"mime"`
	ExpiresAt *time.Time `json:"expiresAt,omitempty"`
}

func ValidAddress(address string) bool {
	parsed, err := mail.ParseAddress(address)
	return err == nil && parsed.Address == address && len(address) <= 254
}

func (e Email) Validate() error {
	if !messageID.MatchString(e.ID) || !ValidAddress(e.From) || !ValidAddress(e.To) ||
		len(e.MIME) == 0 || len(e.MIME) > MaxEmailBytes {
		return ErrInvalid
	}
	return nil
}
