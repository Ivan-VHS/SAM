package main

import (
	"testing"
	"time"
)

func TestRetryPolicyUsesCappedExponentialBackoff(t *testing.T) {
	policy := RetryPolicy{
		BaseDelay: 100 * time.Millisecond,
		MaxDelay:  300 * time.Millisecond,
		MaxAttempts: 4,
	}
	want := []time.Duration{
		100 * time.Millisecond,
		200 * time.Millisecond,
		300 * time.Millisecond,
		300 * time.Millisecond,
	}
	for attempt, expected := range want {
		got, err := policy.Decide(attempt+1, 0)
		if err != nil {
			t.Fatal(err)
		}
		if !got.Retry || got.Delay != expected {
			t.Fatalf("attempt %d: got %+v, want delay %s", attempt+1, got, expected)
		}
	}
}

func TestRetryPolicyHonorsLongerServerRetryAfter(t *testing.T) {
	policy := RetryPolicy{BaseDelay: time.Second, MaxDelay: 4 * time.Second, MaxAttempts: 3}
	got, err := policy.Decide(2, 15*time.Second)
	if err != nil {
		t.Fatal(err)
	}
	if !got.Retry || got.Delay != 15*time.Second {
		t.Fatalf("server reset window must be respected, got %+v", got)
	}
}

func TestRetryPolicyStopsAfterAttemptBudget(t *testing.T) {
	policy := RetryPolicy{BaseDelay: time.Second, MaxDelay: 2 * time.Second, MaxAttempts: 2}
	got, err := policy.Decide(3, 0)
	if err != nil {
		t.Fatal(err)
	}
	if got.Retry || got.Delay != 0 {
		t.Fatalf("exhausted policy must not retry, got %+v", got)
	}
}

func TestRetryPolicyRejectsInvalidInputs(t *testing.T) {
	cases := []struct {
		name string
		policy RetryPolicy
		attempt int
		retryAfter time.Duration
	}{
		{"zero base", RetryPolicy{MaxDelay: time.Second, MaxAttempts: 1}, 1, 0},
		{"reversed bounds", RetryPolicy{BaseDelay: 2*time.Second, MaxDelay: time.Second, MaxAttempts: 1}, 1, 0},
		{"zero attempts", RetryPolicy{BaseDelay: time.Second, MaxDelay: time.Second}, 1, 0},
		{"zero attempt index", RetryPolicy{BaseDelay: time.Second, MaxDelay: time.Second, MaxAttempts: 1}, 0, 0},
		{"negative retry-after", RetryPolicy{BaseDelay: time.Second, MaxDelay: time.Second, MaxAttempts: 1}, 1, -time.Second},
	}
	for _, item := range cases {
		t.Run(item.name, func(t *testing.T) {
			if _, err := item.policy.Decide(item.attempt, item.retryAfter); err == nil {
				t.Fatal("expected validation error")
			}
		})
	}
}
