package main

import "testing"

func TestBisectBatchFindsFirstFailingPrefixBoundary(t *testing.T) {
	batch := []PR{{ID: "1"}, {ID: "2"}, {ID: "3"}, {ID: "4"}}
	got, _, err := BisectBatch(batch, func(items []PR) bool {
		for _, item := range items {
			if item.ID == "3" { return false }
		}
		return true
	})
	if err != nil || got == nil || got.ID != "3" {
		t.Fatalf("expected PR 3, got %+v, err=%v", got, err)
	}
}

func TestBisectBatchReturnsNilWhenBatchPasses(t *testing.T) {
	batch := []PR{{ID: "1"}, {ID: "2"}}
	got, steps, err := BisectBatch(batch, func([]PR) bool { return true })
	if err != nil || got != nil || steps != 1 {
		t.Fatalf("expected clean batch, got %+v, steps=%d, err=%v", got, steps, err)
	}
}

func TestBisectBatchRejectsNilOracle(t *testing.T) {
	if _, _, err := BisectBatch(nil, nil); err == nil {
		t.Fatal("expected nil oracle error")
	}
}
