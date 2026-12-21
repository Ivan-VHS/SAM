package main

import (
	"errors"
	"time"
)

// RetryPolicy describes deterministic exponential backoff for transient queue
// operations. It deliberately omits jitter so schedulers and tests can reproduce
// exact deadlines; a concurrent worker may add bounded jitter at dispatch time.
type RetryPolicy struct {
	BaseDelay   time.Duration
	MaxDelay    time.Duration
	MaxAttempts int
}

type RetryDecision struct {
	Attempt int
	Retry   bool
	Delay   time.Duration
}

// Decide returns the delay before attempt N. attempt is one-based. A positive
// serverRetryAfter is treated as a minimum and may exceed MaxDelay, because
// retrying earlier would violate the remote service's explicit reset window.
func (policy RetryPolicy) Decide(attempt int, serverRetryAfter time.Duration) (RetryDecision, error) {
	if policy.BaseDelay <= 0 || policy.MaxDelay < policy.BaseDelay {
		return RetryDecision{}, errors.New("retry base and maximum delays must be positive and ordered")
	}
	if policy.MaxAttempts < 1 || policy.MaxAttempts > 100 {
		return RetryDecision{}, errors.New("retry maximum attempts must be between 1 and 100")
	}
	if attempt < 1 {
		return RetryDecision{}, errors.New("retry attempt must be one-based")
	}
	if serverRetryAfter < 0 {
		return RetryDecision{}, errors.New("server retry-after cannot be negative")
	}
	if attempt > policy.MaxAttempts {
		return RetryDecision{Attempt: attempt, Retry: false}, nil
	}

	delay := policy.BaseDelay
	for step := 1; step < attempt && delay < policy.MaxDelay; step++ {
		if delay > policy.MaxDelay/2 {
			delay = policy.MaxDelay
		} else {
			delay *= 2
		}
	}
	if serverRetryAfter > delay {
		delay = serverRetryAfter
	}
	return RetryDecision{Attempt: attempt, Retry: true, Delay: delay}, nil
}
