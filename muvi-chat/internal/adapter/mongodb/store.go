package mongodb

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"time"

	"go.mongodb.org/mongo-driver/v2/bson"
	"go.mongodb.org/mongo-driver/v2/mongo"
	"go.mongodb.org/mongo-driver/v2/mongo/options"

	"muvi/chat/internal/domain"
)

type Store struct {
	messages *mongo.Collection
	receipts *mongo.Collection
}

func New(ctx context.Context, db *mongo.Database) (*Store, error) {
	s := &Store{db.Collection("messages"), db.Collection("email_receipts")}
	_, err := s.messages.Indexes().CreateOne(ctx, mongo.IndexModel{
		Keys: bson.D{{Key: "kind", Value: 1}, {Key: "threadId", Value: 1}, {Key: "createdAt", Value: -1}},
	})
	if err != nil {
		return nil, err
	}
	_, err = s.receipts.Indexes().CreateOne(ctx, mongo.IndexModel{
		Keys:    bson.D{{Key: "deliveredAt", Value: 1}},
		Options: options.Index().SetExpireAfterSeconds(30 * 24 * 60 * 60),
	})
	return s, err
}

func (s *Store) Insert(ctx context.Context, m domain.Message) (bool, error) {
	m.CreatedAt = m.CreatedAt.UTC()
	data, err := json.Marshal(m)
	if err != nil {
		return false, err
	}
	hash := sha256.Sum256(data)
	_, err = s.messages.InsertOne(ctx, bson.M{
		"_id": m.ID, "kind": m.Kind, "threadId": m.ThreadID,
		"buyerId": m.BuyerID, "sellerId": m.SellerID, "actorId": m.ActorID,
		"text": m.Text, "fileUrl": m.FileURL, "revision": m.Revision,
		"createdAt": m.CreatedAt, "createdAtExact": m.CreatedAt.Format(time.RFC3339Nano),
		"fingerprint": hash[:],
	})
	if !mongo.IsDuplicateKeyError(err) {
		return err == nil, err
	}
	err = s.messages.FindOne(ctx, bson.M{"_id": m.ID, "fingerprint": hash[:]}).Err()
	if errors.Is(err, mongo.ErrNoDocuments) {
		return false, domain.ErrConflict
	}
	return false, err
}

func (s *Store) Delivered(ctx context.Context, id string) (bool, error) {
	err := s.receipts.FindOne(ctx, bson.M{"_id": id}).Err()
	if errors.Is(err, mongo.ErrNoDocuments) {
		return false, nil
	}
	return err == nil, err
}

func (s *Store) Record(ctx context.Context, id string) error {
	_, err := s.receipts.InsertOne(ctx, bson.M{"_id": id, "deliveredAt": time.Now()})
	if mongo.IsDuplicateKeyError(err) {
		return nil
	}
	return err
}
