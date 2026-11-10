package main

import (
	"crypto/sha256"
	"crypto/subtle"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"regexp"
	"sync"
	"time"
)

var uuid = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

type update struct {
	ConversationID string   `json:"conversationId"`
	Participants   []string `json:"participants"`
}

type relay struct {
	token     [32]byte
	mu        sync.Mutex
	listeners map[chan string]map[string]bool
}

func (r *relay) routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusNoContent)
	})
	mux.HandleFunc("GET /stream", r.authorize(r.stream))
	mux.HandleFunc("POST /events", r.authorize(r.publish))
	return mux
}

func (r *relay) authorize(next http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, req *http.Request) {
		digest := sha256.Sum256([]byte(req.Header.Get("Authorization")))
		if subtle.ConstantTimeCompare(digest[:], r.token[:]) != 1 {
			w.WriteHeader(http.StatusUnauthorized)
			return
		}
		next(w, req)
	}
}

func (r *relay) publish(w http.ResponseWriter, req *http.Request) {
	var event update
	if err := json.NewDecoder(http.MaxBytesReader(w, req.Body, 1024)).Decode(&event); err != nil ||
		!uuid.MatchString(event.ConversationID) || len(event.Participants) != 2 ||
		!uuid.MatchString(event.Participants[0]) || !uuid.MatchString(event.Participants[1]) {
		w.WriteHeader(http.StatusBadRequest)
		return
	}
	r.mu.Lock()
	for listener, participants := range r.listeners {
		if participants[event.Participants[0]] || participants[event.Participants[1]] {
			select {
			case listener <- event.ConversationID:
			default: // The next refresh reconciles slow clients with the persisted history.
			}
		}
	}
	r.mu.Unlock()
	w.WriteHeader(http.StatusNoContent)
}

func (r *relay) stream(w http.ResponseWriter, req *http.Request) {
	ids := req.URL.Query()["participant"]
	participants := make(map[string]bool, len(ids))
	if len(ids) == 0 {
		w.WriteHeader(http.StatusBadRequest)
		return
	}
	for _, id := range ids {
		if !uuid.MatchString(id) {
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

func main() {
	token := os.Getenv("MUVI_CHAT_RELAY_TOKEN")
	if len(token) < 24 {
		log.Fatal("MUVI_CHAT_RELAY_TOKEN must have at least 24 characters")
	}
	addr := os.Getenv("MUVI_CHAT_ADDR")
	if addr == "" {
		addr = "127.0.0.1:8091"
	}
	r := relay{
		token:     sha256.Sum256([]byte("Bearer " + token)),
		listeners: make(map[chan string]map[string]bool),
	}
	server := &http.Server{
		Addr: addr, Handler: r.routes(),
		ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 10 * time.Second,
		IdleTimeout: 60 * time.Second, MaxHeaderBytes: 32 << 10,
	}
	log.Fatal(server.ListenAndServe())
}
