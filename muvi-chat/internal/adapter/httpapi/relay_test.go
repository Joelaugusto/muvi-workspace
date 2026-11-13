package httpapi

import (
	"context"
	"crypto/sha256"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

type streamRecorder struct {
	*httptest.ResponseRecorder
	flushed chan struct{}
}

func (*streamRecorder) SetWriteDeadline(time.Time) error { return nil }

func (w *streamRecorder) Flush() {
	w.ResponseRecorder.Flush()
	w.flushed <- struct{}{}
}

func TestStreamDeliversUpdateAndReleasesSubscription(t *testing.T) {
	const auth = "Bearer internal-test-secret"
	const participant = "00000000-0000-0000-0000-000000000001"
	const conversation = "00000000-0000-0000-0000-000000000002"
	r := Relay{
		token:     sha256.Sum256([]byte(auth)),
		listeners: make(map[chan string]map[string]bool),
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	req := httptest.NewRequestWithContext(ctx, http.MethodGet, "/stream?participant="+participant, nil)
	req.Header.Set("Authorization", auth)
	w := &streamRecorder{httptest.NewRecorder(), make(chan struct{}, 2)}
	done := make(chan struct{})
	handler := http.NewServeMux()
	r.Routes(handler)
	go func() {
		handler.ServeHTTP(w, req)
		close(done)
	}()
	waitForFlush := func() {
		select {
		case <-w.flushed:
		case <-ctx.Done():
			t.Fatal("event stream did not flush")
		}
	}
	waitForFlush()
	body := `{"conversationId":"` + conversation + `","participants":["` + participant +
		`","00000000-0000-0000-0000-000000000003"]}`
	post := httptest.NewRequest(http.MethodPost, "/events", strings.NewReader(body))
	post.Header.Set("Authorization", auth)
	handler.ServeHTTP(httptest.NewRecorder(), post)
	waitForFlush()
	cancel()
	<-done
	if w.Header().Get("Content-Type") != "text/event-stream" ||
		!strings.Contains(w.Body.String(), "data: "+conversation+"\n\n") {
		t.Fatalf("unexpected stream: %s", w.Body.String())
	}
	if len(r.listeners) != 0 {
		t.Fatal("closed stream retained a subscription")
	}
}

func TestPublishOnlyToConversationParticipants(t *testing.T) {
	const (
		auth     = "Bearer internal-test-secret"
		buyer    = "00000000-0000-0000-0000-000000000001"
		seller   = "00000000-0000-0000-0000-000000000002"
		stranger = "00000000-0000-0000-0000-000000000003"
		id       = "00000000-0000-0000-0000-000000000004"
	)
	buyerEvents, sellerEvents, strangerEvents := make(chan string, 2), make(chan string, 2), make(chan string, 2)
	r := Relay{
		token: sha256.Sum256([]byte(auth)),
		listeners: map[chan string]map[string]bool{
			buyerEvents:    {buyer: true},
			sellerEvents:   {seller: true, buyer: true},
			strangerEvents: {stranger: true},
		},
	}
	handler := http.NewServeMux()
	r.Routes(handler)
	publish := func(token string) int {
		body := `{"conversationId":"` + id + `","participants":["` + buyer + `","` + seller + `"]}`
		req := httptest.NewRequest(http.MethodPost, "/events", strings.NewReader(body))
		req.Header.Set("Authorization", token)
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, req)
		return w.Code
	}
	if status := publish("Bearer invalid"); status != http.StatusUnauthorized {
		t.Fatalf("unauthorized publish: %d", status)
	}
	if len(buyerEvents)+len(sellerEvents)+len(strangerEvents) != 0 {
		t.Fatal("unauthorized publication delivered an event")
	}
	if status := publish(auth); status != http.StatusNoContent {
		t.Fatalf("publish: %d", status)
	}
	for _, events := range []chan string{buyerEvents, sellerEvents} {
		if len(events) != 1 || <-events != id {
			t.Fatal("each participant must receive exactly one event")
		}
	}
	if len(strangerEvents) != 0 {
		t.Fatal("unrelated participant received an event")
	}
}
