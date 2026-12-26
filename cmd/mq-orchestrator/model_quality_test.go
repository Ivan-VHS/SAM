package main

import (
	"context"
	"errors"
	"math"
	"testing"
	"time"
)

func TestModelEvaluationHarnessPassesGoldenAndRepeatabilityChecks(t *testing.T) {
	_, model := loadFixtureModel(t)
	report := EvaluateLocalModel(context.Background(), model, CPUInferenceBackend{}, []ModelEvaluationCase{{
		ID: "linear-two-input", Input: []float64{1, 2}, Expected: []float64{3.5, 1.0},
		AbsoluteTolerance: 1e-12, RelativeTolerance: 1e-12, MaximumLatency: time.Second,
	}})
	if report.Status != "passed" || report.Passed != 1 || report.Failed != 0 ||
		report.ArtifactSHA256 != model.Digest || report.Backend != "cpu" {
		t.Fatalf("golden evaluation did not pass with provenance: %+v", report)
	}
}

func TestModelEvaluationHarnessRejectsWrongGoldenOutputAndEmptyCorpus(t *testing.T) {
	_, model := loadFixtureModel(t)
	report := EvaluateLocalModel(context.Background(), model, CPUInferenceBackend{}, []ModelEvaluationCase{{
		ID: "incorrect", Input: []float64{1, 2}, Expected: []float64{0, 0},
		AbsoluteTolerance: 0, RelativeTolerance: 0, MaximumLatency: time.Second,
	}})
	if report.Status != "failed" || report.Failed != 1 {
		t.Fatalf("wrong golden output was accepted: %+v", report)
	}
	empty := EvaluateLocalModel(context.Background(), model, CPUInferenceBackend{}, nil)
	if empty.Status != "failed" {
		t.Fatal("empty evaluation corpus must not promote a model")
	}
}

func TestModelEvaluationHarnessRejectsAdversarialInputs(t *testing.T) {
	_, model := loadFixtureModel(t)
	report := EvaluateLocalModel(context.Background(), model, CPUInferenceBackend{}, []ModelEvaluationCase{
		{ID: "wrong-width", Input: []float64{1}, Expected: []float64{0, 0},
			AbsoluteTolerance: 0, RelativeTolerance: 0, MaximumLatency: time.Second},
		{ID: "non-finite", Input: []float64{math.NaN(), 1}, Expected: []float64{0, 0},
			AbsoluteTolerance: 0, RelativeTolerance: 0, MaximumLatency: time.Second},
	})
	if report.Status != "failed" || report.Failed != 2 {
		t.Fatalf("adversarial input cases were not rejected: %+v", report)
	}
}

type fixtureInferenceBackend struct {
	name string
	output []float64
	err error
	calls int
}
func (backend *fixtureInferenceBackend) Name() string { return backend.name }
func (backend *fixtureInferenceBackend) Ready(context.Context, *LocalModel) (bool, string) {
	return true, "fixture ready"
}
func (backend *fixtureInferenceBackend) Infer(_ context.Context, _ *LocalModel, _ []float64) ([]float64, error) {
	backend.calls++
	if backend.err != nil {
		return nil, backend.err
	}
	return append([]float64(nil), backend.output...), nil
}

func TestRecoveringInferenceBackendRetriesThenUsesFallback(t *testing.T) {
	_, model := loadFixtureModel(t)
	primary := &fixtureInferenceBackend{name: "fixture-gpu", err: errors.New("device lost")}
	fallback := &fixtureInferenceBackend{name: "cpu", output: []float64{3.5, 1.0}}
	backend, err := NewRecoveringInferenceBackend(primary, fallback, RecoveryPolicy{
		MaximumRetries: 1, FailureThreshold: 2, Cooldown: time.Second,
	})
	if err != nil {
		t.Fatal(err)
	}
	output, err := backend.Infer(context.Background(), model, []float64{1, 2})
	if err != nil {
		t.Fatal(err)
	}
	if len(output) != 2 || output[0] != 3.5 || output[1] != 1.0 ||
		primary.calls != 2 || fallback.calls != 1 {
		t.Fatalf("bounded retry/fallback failed: output=%v primary=%d fallback=%d",
			output, primary.calls, fallback.calls)
	}
}

func TestRecoveringInferenceBackendOpensCircuitAfterThreshold(t *testing.T) {
	_, model := loadFixtureModel(t)
	primary := &fixtureInferenceBackend{name: "unstable-gpu", err: errors.New("device removed")}
	fallback := &fixtureInferenceBackend{name: "cpu", output: []float64{3.5, 1.0}}
	backend, err := NewRecoveringInferenceBackend(primary, fallback, RecoveryPolicy{
		MaximumRetries: 0, FailureThreshold: 1, Cooldown: time.Minute,
	})
	if err != nil {
		t.Fatal(err)
	}
	for index := 0; index < 2; index++ {
		if _, err := backend.Infer(context.Background(), model, []float64{1, 2}); err != nil {
			t.Fatal(err)
		}
	}
	if primary.calls != 1 || fallback.calls != 2 {
		t.Fatalf("open circuit did not suppress repeated GPU calls: primary=%d fallback=%d",
			primary.calls, fallback.calls)
	}
}

func TestRecoveringInferenceBackendRejectsInvalidPrimaryOutput(t *testing.T) {
	_, model := loadFixtureModel(t)
	primary := &fixtureInferenceBackend{name: "bad-gpu", output: []float64{math.NaN(), 1}}
	fallback := &fixtureInferenceBackend{name: "cpu", output: []float64{3.5, 1.0}}
	backend, err := NewRecoveringInferenceBackend(primary, fallback, RecoveryPolicy{
		MaximumRetries: 0, FailureThreshold: 1, Cooldown: time.Second,
	})
	if err != nil {
		t.Fatal(err)
	}
	output, err := backend.Infer(context.Background(), model, []float64{1, 2})
	if err != nil {
		t.Fatal(err)
	}
	if output[0] != 3.5 || fallback.calls != 1 {
		t.Fatalf("invalid primary output was not rejected before fallback: %v", output)
	}
}
