package application

import (
	"context"
	"errors"
	"testing"
	"time"

	"muvi/chat/internal/domain"
)

type memoryMessages map[string]domain.Message

func (s memoryMessages) Insert(_ context.Context, m domain.Message) (bool, error) {
	if previous, ok := s[m.ID]; ok {
		if previous != m {
			return false, domain.ErrConflict
		}
		return false, nil
	}
	s[m.ID] = m
	return true, nil
}

func TestArchiveDeduplicatesMessagesAndSignalsOnlyConversations(t *testing.T) {
	store := memoryMessages{}
	signals := 0
	archive := Archive{Store: store, Signal: func(domain.Message) { signals++ }}
	message := domain.Message{
		ID: "00000000-0000-0000-0000-000000000001", Kind: "conversation",
		ThreadID: "00000000-0000-0000-0000-000000000002",
		BuyerID:  "00000000-0000-0000-0000-000000000003",
		SellerID: "00000000-0000-0000-0000-000000000004",
		ActorID:  "00000000-0000-0000-0000-000000000003", Text: "Disponível",
		Revision: 1, CreatedAt: time.Now().UTC(),
	}
	for range 2 {
		if err := archive.Save(t.Context(), message); err != nil {
			t.Fatal(err)
		}
	}
	message.Text = "Outro texto"
	if err := archive.Save(t.Context(), message); !errors.Is(err, domain.ErrConflict) {
		t.Fatalf("expected conflict, got %v", err)
	}
	if len(store) != 1 || signals != 1 {
		t.Fatalf("stored=%d signals=%d", len(store), signals)
	}
}

type mailProbe struct {
	sent  map[string]bool
	calls int
	fail  bool
}

func (m *mailProbe) Delivered(_ context.Context, id string) (bool, error) { return m.sent[id], nil }
func (m *mailProbe) Record(_ context.Context, id string) error            { m.sent[id] = true; return nil }
func (m *mailProbe) Send(_ context.Context, _ domain.Email) error {
	m.calls++
	if m.fail {
		return errors.New("smtp unavailable")
	}
	return nil
}

func TestEmailOnlyRecordsAfterSMTPAndIgnoresRedelivery(t *testing.T) {
	probe := &mailProbe{sent: map[string]bool{}, fail: true}
	worker := EmailDelivery{Receipts: probe, Sender: probe}
	job := domain.Email{ID: "notice-1", From: "muvi@example.test", To: "person@example.test", MIME: []byte("Subject: Muvi\r\n\r\nAbra a aplicação.")}
	if err := worker.Deliver(t.Context(), job); err == nil || probe.sent[job.ID] {
		t.Fatal("temporary SMTP error was acknowledged")
	}
	probe.fail = false
	for range 2 {
		if err := worker.Deliver(t.Context(), job); err != nil {
			t.Fatal(err)
		}
	}
	if probe.calls != 2 || !probe.sent[job.ID] {
		t.Fatalf("unexpected delivery: %+v", probe)
	}
}

func TestEmailDeliveryDiscardsExpiredVerification(t *testing.T) {
	probe := &mailProbe{sent: map[string]bool{}}
	worker := EmailDelivery{Receipts: probe, Sender: probe}
	expired := time.Now().Add(-time.Minute)
	job := domain.Email{ID: "verification-1", From: "muvi@example.test", To: "person@example.test",
		MIME: []byte("Subject: Muvi\r\n\r\nCódigo expirado."), ExpiresAt: &expired}
	if err := worker.Deliver(t.Context(), job); err != nil {
		t.Fatal(err)
	}
	if probe.calls != 0 || probe.sent[job.ID] {
		t.Fatal("expired verification was sent or recorded as delivered")
	}
}
