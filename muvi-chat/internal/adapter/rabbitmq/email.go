package rabbitmq

import (
	"context"
	"encoding/json"
	"errors"
	"log"
	"sync"
	"time"

	amqp "github.com/rabbitmq/amqp091-go"

	"muvi/chat/internal/application"
	"muvi/chat/internal/domain"
)

// One active consumer serializes SMTP receipts even when there are multiple replicas.
type EmailQueue struct {
	URL, Name string
	mu        sync.Mutex
	conn      *amqp.Connection
	channel   *amqp.Channel
	returned  <-chan amqp.Return
}

func (q *EmailQueue) connect() (*amqp.Connection, *amqp.Channel, error) {
	conn, err := amqp.DialConfig(q.URL, amqp.Config{
		Heartbeat: 10 * time.Second, Dial: amqp.DefaultDial(3 * time.Second),
	})
	if err != nil {
		return nil, nil, err
	}
	ch, err := conn.Channel()
	if err != nil {
		conn.Close()
		return nil, nil, err
	}
	if _, err = ch.QueueDeclare(q.Name+".failed", true, false, false, false, nil); err == nil {
		_, err = ch.QueueDeclare(q.Name, true, false, false, false, amqp.Table{
			"x-queue-type": "quorum", "x-single-active-consumer": true,
			"x-delivery-limit": int32(8), "x-dead-letter-exchange": "",
			"x-dead-letter-routing-key": q.Name + ".failed",
			"x-dead-letter-strategy":    "at-least-once", "x-overflow": "reject-publish",
		})
	}
	if err != nil {
		conn.Close()
		return nil, nil, err
	}
	return conn, ch, nil
}

func (q *EmailQueue) resetPublisher() {
	if q.conn != nil {
		_ = q.conn.CloseDeadline(time.Now().Add(time.Second))
	}
	q.conn, q.channel, q.returned = nil, nil, nil
}

func (q *EmailQueue) Close() {
	q.mu.Lock()
	defer q.mu.Unlock()
	q.resetPublisher()
}

func (q *EmailQueue) Publish(ctx context.Context, email domain.Email) error {
	if err := email.Validate(); err != nil {
		return err
	}
	body, err := json.Marshal(email)
	if err != nil {
		return err
	}
	q.mu.Lock()
	defer q.mu.Unlock()
	if err := ctx.Err(); err != nil {
		return err
	}
	if q.channel == nil || q.channel.IsClosed() {
		q.resetPublisher()
		q.conn, q.channel, err = q.connect()
		if err != nil {
			return errors.New("email broker unavailable")
		}
		q.returned = q.channel.NotifyReturn(make(chan amqp.Return, 1))
		if err = q.channel.Confirm(false); err != nil {
			q.resetPublisher()
			return errors.New("email confirms unavailable")
		}
	}
	// The default exchange routes to the queue declared on this connection.
	confirmation, err := q.channel.PublishWithDeferredConfirmWithContext(ctx, "", q.Name, true, false, amqp.Publishing{
		ContentType: "application/json", DeliveryMode: amqp.Persistent, MessageId: email.ID, Body: body,
	})
	if err == nil && confirmation != nil {
		if accepted, _ := confirmation.WaitContext(ctx); accepted {
			select {
			case <-q.returned:
				q.resetPublisher()
				return errors.New("email queue did not accept routing")
			default:
				return nil
			}
		}
	}
	q.resetPublisher()
	return errors.New("email publish was not confirmed")
}

func (q *EmailQueue) Run(ctx context.Context, delivery application.EmailDelivery) {
	for ctx.Err() == nil {
		if err := q.consume(ctx, delivery); err != nil && ctx.Err() == nil {
			log.Print("email worker disconnected; retrying")
		}
		select {
		case <-ctx.Done():
		case <-time.After(2 * time.Second):
		}
	}
}

func (q *EmailQueue) consume(ctx context.Context, delivery application.EmailDelivery) error {
	conn, ch, err := q.connect()
	if err != nil {
		return err
	}
	defer conn.CloseDeadline(time.Now().Add(time.Second))
	if err := ch.Qos(1, 0, false); err != nil {
		return err
	}
	items, err := ch.ConsumeWithContext(ctx, q.Name, "", false, false, false, false, nil)
	if err != nil {
		return err
	}
	for item := range items {
		var email domain.Email
		if json.Unmarshal(item.Body, &email) != nil || email.Validate() != nil || email.ID != item.MessageId {
			if err := item.Reject(false); err != nil {
				return err
			}
			continue
		}
		attempt, cancel := context.WithTimeout(ctx, 25*time.Second)
		err := delivery.Deliver(attempt, email)
		cancel()
		if err == nil {
			if err := item.Ack(false); err != nil {
				return err
			}
			continue
		}
		log.Print("email delivery failed; broker will retry")
		var count int64
		switch n := item.Headers["x-delivery-count"].(type) {
		case int64:
			count = n
		case int32:
			count = int64(n)
		}
		delay := time.Second << min(max(count, 0), 5)
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(delay):
		}
		if err := item.Nack(false, true); err != nil {
			return err
		}
	}
	return errors.New("email subscription closed")
}
