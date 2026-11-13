package application

import (
	"context"
	"time"

	"muvi/chat/internal/domain"
)

type MessageStore interface {
	Insert(context.Context, domain.Message) (bool, error)
}

type Archive struct {
	Store  MessageStore
	Signal func(domain.Message)
}

func (a Archive) Save(ctx context.Context, message domain.Message) error {
	if err := message.Validate(); err != nil {
		return err
	}
	inserted, err := a.Store.Insert(ctx, message)
	if err == nil && inserted && message.Kind == "conversation" && a.Signal != nil {
		a.Signal(message)
	}
	return err
}

type EmailQueue interface {
	Publish(context.Context, domain.Email) error
}

type EmailSender interface {
	Send(context.Context, domain.Email) error
}

type EmailReceipts interface {
	Delivered(context.Context, string) (bool, error)
	Record(context.Context, string) error
}

type EmailDelivery struct {
	Receipts EmailReceipts
	Sender   EmailSender
}

func (d EmailDelivery) Deliver(ctx context.Context, email domain.Email) error {
	if err := email.Validate(); err != nil {
		return err
	}
	if email.ExpiresAt != nil && !time.Now().Before(*email.ExpiresAt) {
		return nil
	}
	delivered, err := d.Receipts.Delivered(ctx, email.ID)
	if err != nil || delivered {
		return err
	}
	sendCtx := ctx
	if email.ExpiresAt != nil {
		var cancel context.CancelFunc
		sendCtx, cancel = context.WithDeadline(ctx, *email.ExpiresAt)
		defer cancel()
		if sendCtx.Err() != nil {
			return ctx.Err()
		}
	}
	if err := d.Sender.Send(sendCtx, email); err != nil {
		return err
	}
	return d.Receipts.Record(ctx, email.ID)
}
