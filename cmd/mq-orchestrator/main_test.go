package main

import (
	"strings"
	"testing"
)

func TestBisectBatchV10(t *testing.T) {
	batch := []PR{
		{Repo: "Ivan-VHS/DAK", ID: "PR-1", Title: "feat(a): ok"},
		{Repo: "Ivan-VHS/Dak", ID: "PR-2", Title: "fix(b): fail"},
	}
	culprit, _ := BisectBatch(batch, func(sub []PR) bool {
		for _, p := range sub {
			if strings.Contains(p.ID, "PR-2") {
				return false
			}
		}
		return true
	})
	if culprit == nil || culprit.ID != "PR-2" {
		t.Fatalf("expected PR-2, got %+v", culprit)
	}
}
