package httpapi

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"time"

	"muvi/chat/internal/application"
	"muvi/chat/internal/domain"
)

func (r *Relay) Communications(mux *http.ServeMux, archive application.Archive, queue application.EmailQueue) {
	mux.HandleFunc("POST /messages", r.authorize(func(w http.ResponseWriter, req *http.Request) {
		handle(w, req, 32<<10, http.StatusNoContent, archive.Save)
	}))
	mux.HandleFunc("POST /emails", r.authorize(func(w http.ResponseWriter, req *http.Request) {
		handle(w, req, 24<<10, http.StatusAccepted, func(ctx context.Context, command EmailCommand) error {
			email, err := command.email()
			if err != nil {
				return err
			}
			return queue.Publish(ctx, email)
		})
	}))
}

func handle[T any](w http.ResponseWriter, req *http.Request, limit int64, status int, execute func(context.Context, T) error) {
	var value T
	decoder := json.NewDecoder(http.MaxBytesReader(w, req.Body, limit))
	decoder.DisallowUnknownFields()
	if decoder.Decode(&value) != nil || decoder.Decode(new(any)) != io.EOF {
		w.WriteHeader(http.StatusBadRequest)
		return
	}
	ctx, cancel := context.WithTimeout(req.Context(), 6*time.Second)
	defer cancel()
	switch err := execute(ctx, value); {
	case errors.Is(err, domain.ErrInvalid):
		w.WriteHeader(http.StatusBadRequest)
	case errors.Is(err, domain.ErrConflict):
		w.WriteHeader(http.StatusConflict)
	case err != nil:
		w.WriteHeader(http.StatusServiceUnavailable)
	default:
		w.WriteHeader(status)
	}
}
