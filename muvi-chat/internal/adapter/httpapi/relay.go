package httpapi

import (
	"crypto/sha256"
	"crypto/subtle"
	"encoding/json"
	"fmt"
	"net/http"
	"sync"
	"time"

	"muvi/chat/internal/domain"
)

type update struct {
	ConversationID string   `json:"conversationId"`
	Participants   []string `json:"participants"`
}

type Relay struct {
	token     [32]byte
	mu        sync.Mutex
	listeners map[chan string]map[string]bool
}

func NewRelay(token string) *Relay {
	return &Relay{token: sha256.Sum256([]byte("Bearer " + token)), listeners: make(map[chan string]map[string]bool)}
}

func (r *Relay) Routes(mux *http.ServeMux) {
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusNoContent)
	})
	mux.HandleFunc("GET /stream", r.authorize(r.stream))
	mux.HandleFunc("POST /events", r.authorize(r.publish))
}

func (r *Relay) authorize(next http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, req *http.Request) {
		digest := sha256.Sum256([]byte(req.Header.Get("Authorization")))
		if subtle.ConstantTimeCompare(digest[:], r.token[:]) != 1 {
			w.WriteHeader(http.StatusUnauthorized)
			return
		}
		next(w, req)
	}
}

func (r *Relay) publish(w http.ResponseWriter, req *http.Request) {
	var event update
	if err := json.NewDecoder(http.MaxBytesReader(w, req.Body, 1024)).Decode(&event); err != nil ||
		!domain.IsUUID(event.ConversationID) || len(event.Participants) != 2 ||
		!domain.IsUUID(event.Participants[0]) || !domain.IsUUID(event.Participants[1]) {
		w.WriteHeader(http.StatusBadRequest)
		return
	}
	r.notify(event.ConversationID, event.Participants[0], event.Participants[1])
	w.WriteHeader(http.StatusNoContent)
}

func (r *Relay) Signal(message domain.Message) {
	r.notify(message.ThreadID, message.BuyerID, message.SellerID)
}

func (r *Relay) notify(id, buyer, seller string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	for listener, participants := range r.listeners {
		if participants[buyer] || participants[seller] {
			select {
			case listener <- id:
			default: // The next refresh reconciles slow clients with the persisted history.
			}
		}
	}
}

func (r *Relay) stream(w http.ResponseWriter, req *http.Request) {
	ids := req.URL.Query()["participant"]
	participants := make(map[string]bool, len(ids))
	if len(ids) == 0 {
		w.WriteHeader(http.StatusBadRequest)
		return
	}
	for _, id := range ids {
		if !domain.IsUUID(id) {
			w.WriteHeader(http.StatusBadRequest)
			return
		}
		participants[id] = true
	}
	listener := make(chan string, 16)
	r.mu.Lock()
	if len(r.listeners) >= 1024 {
		r.mu.Unlock()
		w.WriteHeader(http.StatusServiceUnavailable)
		return
	}
	r.listeners[listener] = participants
	r.mu.Unlock()
	defer func() {
		r.mu.Lock()
		delete(r.listeners, listener)
		r.mu.Unlock()
	}()

	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-store, no-transform")
	w.Header().Set("X-Accel-Buffering", "no")
	controller := http.NewResponseController(w)
	write := func(line string) bool {
		if controller.SetWriteDeadline(time.Now().Add(5*time.Second)) != nil {
			return false
		}
		_, err := fmt.Fprint(w, line)
		return err == nil && controller.Flush() == nil
	}
	if !write("retry: 3000\n: connected\n\n") {
		return
	}
	heartbeat := time.NewTicker(15 * time.Second)
	defer heartbeat.Stop()
	// Each reconnect checks current membership and session through the API.
	expiry := time.NewTimer(time.Minute)
	defer expiry.Stop()
	for {
		select {
		case <-req.Context().Done():
			return
		case <-expiry.C:
			return
		case <-heartbeat.C:
			if !write(": heartbeat\n\n") {
				return
			}
		case id := <-listener:
			if !write("data: " + id + "\n\n") {
				return
			}
		}
	}
}
