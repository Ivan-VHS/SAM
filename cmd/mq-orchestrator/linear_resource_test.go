package main

import (
	"errors"
	"testing"
)

func TestResourceOwnerMoveInvalidatesPreviousOwner(t *testing.T) {
	registry := NewResourceRegistry()
	owner, err := registry.NewOwner(KindMemory, 41, "read", "write", "move", "release")
	if err != nil { t.Fatal(err) }
	moved, err := owner.Move()
	if err != nil { t.Fatal(err) }
	if _, err := owner.Read(); !errors.Is(err, ErrStaleOwner) { t.Fatalf("old owner should be stale, got %v", err) }
	value, err := moved.Read()
	if err != nil || value != 41 { t.Fatalf("moved value = %v, err = %v", value, err) }
}

func TestResourceBorrowRulesAndLifetime(t *testing.T) {
	registry := NewResourceRegistry()
	owner, err := registry.NewOwner(KindMemory, 3, "read", "write", "move", "release")
	if err != nil { t.Fatal(err) }
	first, err := owner.Borrow(BorrowShared)
	if err != nil { t.Fatal(err) }
	second, err := owner.Borrow(BorrowShared)
	if err != nil { t.Fatal(err) }
	if _, err := owner.Move(); !errors.Is(err, ErrBorrowConflict) { t.Fatalf("move should conflict: %v", err) }
	if err := owner.Release(); !errors.Is(err, ErrBorrowConflict) { t.Fatalf("release should conflict: %v", err) }
	if _, err := owner.Borrow(BorrowExclusive); !errors.Is(err, ErrBorrowConflict) { t.Fatalf("exclusive borrow should conflict: %v", err) }
	if err := first.Close(); err != nil { t.Fatal(err) }
	if err := second.Close(); err != nil { t.Fatal(err) }
	exclusive, err := owner.Borrow(BorrowExclusive)
	if err != nil { t.Fatal(err) }
	if _, err := owner.Read(); !errors.Is(err, ErrBorrowConflict) { t.Fatalf("owner read should conflict: %v", err) }
	if err := exclusive.Write(8); err != nil { t.Fatal(err) }
	value, err := exclusive.Read()
	if err != nil || value != 8 { t.Fatalf("lease read = %v, err = %v", value, err) }
	if err := exclusive.Close(); err != nil { t.Fatal(err) }
	if _, err := exclusive.Read(); !errors.Is(err, ErrStaleLease) { t.Fatalf("closed lease should be stale: %v", err) }
}

func TestHostCapabilityBatchDoesNotConsumePartialQuota(t *testing.T) {
	authority := NewHostCapabilityAuthority()
	context := CapabilityRequest{
		Principal: "sam", Resource: "storage/log", ObjectID: "log-1",
		Generation: 4, RangeStart: 0, RangeEnd: 256, ExpiresAt: 100, Quota: 1,
	}
	read := context
	read.Operation = EffectFilesystemRead
	readToken, err := authority.Issue(read)
	if err != nil { t.Fatal(err) }
	write := context
	write.Operation = EffectFilesystemWrite
	requests := []CapabilityRequest{read, write}
	if err := authority.AuthorizeBatch(requests, map[EffectOperation]CapabilityToken{
		EffectFilesystemRead: readToken,
	}, 10); !errors.Is(err, ErrMissingGrant) {
		t.Fatalf("missing second grant should reject whole batch, got %v", err)
	}
	// The first token's quota must remain untouched after failed batch admission.
	if err := authority.Authorize(readToken, read, 10); err != nil {
		t.Fatalf("first grant quota was consumed by failed batch: %v", err)
	}
	if err := authority.Authorize(readToken, read, 10); !errors.Is(err, ErrQuota) {
		t.Fatalf("single-use token must now be exhausted, got %v", err)
	}
}

func TestDynamicCallRequiresGrantBeforeMove(t *testing.T) {
	registry := NewResourceRegistry()
	owner, err := registry.NewOwner(KindMemory, 77, "read", "move", "release")
	if err != nil { t.Fatal(err) }
	calls := NewDynamicCallRegistry()
	err = calls.Register("storage.consume", DynamicCallContract{
		Signature: "v1(move:Memory)->int",
		Parameters: []DynamicParameter{{
			Ownership: DynamicMove,
			Validate: func(value any) bool { _, ok := value.(*ResourceOwner); return ok },
		}},
		Effects: []EffectOperation{EffectFilesystemRead},
		ValidateResult: func(value any) bool { _, ok := value.(int); return ok },
		Implementation: func(values []any) (any, error) {
			return values[0].(*ResourceOwner).Read()
		},
	})
	if err != nil { t.Fatal(err) }
	context := DynamicContext{
		Principal: "reaper", Resource: "storage/log", ObjectID: "file-9",
		Generation: 2, RangeStart: 0, RangeEnd: 64, Now: 5,
	}
	authority := NewHostCapabilityAuthority()
	if _, err := calls.Dispatch("storage.consume", "v1(move:Memory)->int", []any{owner},
		authority, map[EffectOperation]CapabilityToken{}, context); !errors.Is(err, ErrMissingGrant) {
		t.Fatalf("call without authority should fail: %v", err)
	}
	if _, err := owner.Read(); err != nil { t.Fatalf("failed admission must not consume owner: %v", err) }
	grant := CapabilityRequest{
		Principal: context.Principal, Resource: context.Resource, ObjectID: context.ObjectID,
		Generation: context.Generation, Operation: EffectFilesystemRead,
		RangeStart: 0, RangeEnd: 64, ExpiresAt: 50, Quota: 1,
	}
	token, err := authority.Issue(grant)
	if err != nil { t.Fatal(err) }
	result, err := calls.Dispatch("storage.consume", "v1(move:Memory)->int", []any{owner},
		authority, map[EffectOperation]CapabilityToken{EffectFilesystemRead: token}, context)
	if err != nil || result != 77 { t.Fatalf("authorized dispatch result=%v err=%v", result, err) }
	if _, err := owner.Read(); !errors.Is(err, ErrStaleOwner) { t.Fatalf("successful move must invalidate prior owner: %v", err) }
}

func TestDynamicCallRejectsUnknownSymbolAndSignature(t *testing.T) {
	registry := NewDynamicCallRegistry()
	err := registry.Register("math.twice", DynamicCallContract{
		Signature: "v1(int)->int",
		Parameters: []DynamicParameter{{Ownership: DynamicValue, Validate: func(value any) bool { _, ok := value.(int); return ok }}},
		ValidateResult: func(value any) bool { _, ok := value.(int); return ok },
		Implementation: func(values []any) (any, error) { return values[0].(int)*2, nil },
	})
	if err != nil { t.Fatal(err) }
	authority := NewHostCapabilityAuthority()
	context := DynamicContext{Principal:"sam",Resource:"math",ObjectID:"1",Generation:1,RangeStart:0,RangeEnd:1,Now:1}
	if _, err := registry.Dispatch("math.missing","v1(int)->int",[]any{2},authority,nil,context); !errors.Is(err,ErrDynamicCall) {
		t.Fatalf("unknown dynamic symbol should fail: %v",err)
	}
	if _, err := registry.Dispatch("math.twice","wrong",[]any{2},authority,nil,context); !errors.Is(err,ErrDynamicCall) {
		t.Fatalf("signature mismatch should fail: %v",err)
	}
}
