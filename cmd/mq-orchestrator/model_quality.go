package main

import (
	"context"
	"errors"
	"fmt"
	"math"
	"sync"
	"time"
)

const (
	maxModelGoldenCases = 10_000
	maxModelQualityLatency = 10 * time.Minute
)

type ModelEvaluationCase struct {
	ID string
	Input []float64
	Expected []float64
	AbsoluteTolerance float64
	RelativeTolerance float64
	MaximumLatency time.Duration
}

type ModelEvaluationFinding struct {
	CaseID string
	Status string
	Message string
	Duration time.Duration
	MaximumAbsoluteError float64
}

type ModelQualityReport struct {
	Schema string
	ModelID string
	ModelVersion string
	ArtifactSHA256 string
	Backend string
	Status string
	StartedAt time.Time
	CompletedAt time.Time
	CaseCount int
	Passed int
	Failed int
	Findings []ModelEvaluationFinding
}

func outputWithinTolerance(actual, expected []float64, absoluteTolerance, relativeTolerance float64) (bool, float64) {
	if len(actual) != len(expected) || len(actual) == 0 {
		return false, math.Inf(1)
	}
	var maximumError float64
	for index, value := range actual {
		target := expected[index]
		if math.IsNaN(value) || math.IsInf(value, 0) ||
			math.IsNaN(target) || math.IsInf(target, 0) {
			return false, math.Inf(1)
		}
		errorValue := math.Abs(value - target)
		if errorValue > maximumError {
			maximumError = errorValue
		}
		allowed := absoluteTolerance + relativeTolerance*math.Abs(target)
		if errorValue > allowed {
			return false, maximumError
		}
	}
	return true, maximumError
}

// EvaluateLocalModel runs a pinned local model against a deterministic golden
// corpus. It deliberately does not promote a model when no cases are supplied.
func EvaluateLocalModel(ctx context.Context, model *LocalModel, backend InferenceBackend,
	cases []ModelEvaluationCase) ModelQualityReport {
	started := time.Now().UTC()
	report := ModelQualityReport{
		Schema: "sam.model-quality-report.v1", Status: "failed",
		StartedAt: started, Findings: make([]ModelEvaluationFinding, 0, len(cases)+3),
	}
	if model == nil || backend == nil || ctx == nil {
		report.Findings = append(report.Findings, ModelEvaluationFinding{
			CaseID: "runtime", Status: "failed", Message: "model, backend and context are required",
		})
		report.CompletedAt = time.Now().UTC()
		return report
	}
	report.ModelID = model.Manifest.ModelID
	report.ModelVersion = model.Manifest.Version
	report.ArtifactSHA256 = model.Digest
	report.Backend = backend.Name()
	if len(cases) == 0 || len(cases) > maxModelGoldenCases {
		report.Findings = append(report.Findings, ModelEvaluationFinding{
			CaseID: "golden-corpus", Status: "failed", Message: "golden case count is outside 1..10000",
		})
		report.CompletedAt = time.Now().UTC()
		return report
	}
	report.CaseCount = len(cases)
	for _, item := range cases {
		finding := ModelEvaluationFinding{CaseID: item.ID, Status: "failed"}
		if item.ID == "" || len(item.Input) == 0 || len(item.Input) > maxLocalModelWidth ||
			len(item.Expected) == 0 || len(item.Expected) > maxLocalModelWidth ||
			math.IsNaN(item.AbsoluteTolerance) || math.IsInf(item.AbsoluteTolerance, 0) ||
			math.IsNaN(item.RelativeTolerance) || math.IsInf(item.RelativeTolerance, 0) ||
			item.AbsoluteTolerance < 0 || item.RelativeTolerance < 0 ||
			item.MaximumLatency <= 0 || item.MaximumLatency > maxModelQualityLatency {
			finding.Message = "case metadata or numeric tolerances are invalid"
			report.Failed++
			report.Findings = append(report.Findings, finding)
			continue
		}
		start := time.Now()
		caseCtx, cancel := context.WithTimeout(ctx, item.MaximumLatency)
		actual, err := backend.Infer(caseCtx, model, item.Input)
		if err != nil {
			cancel()
			finding.Duration = time.Since(start)
			finding.Message = "inference failed: " + err.Error()
			report.Failed++
			report.Findings = append(report.Findings, finding)
			continue
		}
		passed, errorValue := outputWithinTolerance(actual, item.Expected,
			item.AbsoluteTolerance, item.RelativeTolerance)
		finding.MaximumAbsoluteError = errorValue
		if !passed {
			cancel()
			finding.Duration = time.Since(start)
			finding.Message = "output differs from the golden vector or contains non-finite values"
			report.Failed++
			report.Findings = append(report.Findings, finding)
			continue
		}
		// Repeat within the same bounded case context to expose non-deterministic
		// CPU/reference paths without allowing the second pass to bypass latency.
		repeated, err := backend.Infer(caseCtx, model, item.Input)
		cancel()
		finding.Duration = time.Since(start)
		if err != nil {
			finding.Message = "repeat inference failed or exceeded the case deadline: " + err.Error()
			report.Failed++
			report.Findings = append(report.Findings, finding)
			continue
		}
		if finding.Duration > item.MaximumLatency {
			finding.Message = "combined inference and repeat inference exceeded the case latency budget"
			report.Failed++
			report.Findings = append(report.Findings, finding)
			continue
		}
		repeatOK, _ := outputWithinTolerance(repeated, actual,
			item.AbsoluteTolerance, item.RelativeTolerance)
		if !repeatOK {
			finding.Message = "repeated inference is not reproducible within tolerance"
			report.Failed++
			report.Findings = append(report.Findings, finding)
			continue
		}
		finding.Status = "passed"
		finding.Message = "golden output, finite-value and repeatability checks passed"
		report.Passed++
		report.Findings = append(report.Findings, finding)
	}
	report.Status = "passed"
	if report.Failed != 0 || report.Passed != report.CaseCount {
		report.Status = "failed"
	}
	report.CompletedAt = time.Now().UTC()
	return report
}

type RecoveryPolicy struct {
	MaximumRetries int
	FailureThreshold int
	Cooldown time.Duration
}

type RecoveringInferenceBackend struct {
	Primary InferenceBackend
	Fallback InferenceBackend
	Policy RecoveryPolicy
	mu sync.Mutex
	consecutiveFailures int
	openUntil time.Time
}

func NewRecoveringInferenceBackend(primary, fallback InferenceBackend,
	policy RecoveryPolicy) (*RecoveringInferenceBackend, error) {
	if primary == nil || fallback == nil || primary.Name() == fallback.Name() {
		return nil, errors.New("recovery requires distinct primary and fallback backends")
	}
	if policy.MaximumRetries < 0 || policy.MaximumRetries > 2 ||
		policy.FailureThreshold < 1 || policy.FailureThreshold > 10 ||
		policy.Cooldown < 100*time.Millisecond || policy.Cooldown > 5*time.Minute {
		return nil, errors.New("recovery policy is outside its bounded limits")
	}
	return &RecoveringInferenceBackend{Primary: primary, Fallback: fallback, Policy: policy}, nil
}

func (backend *RecoveringInferenceBackend) Name() string {
	if backend == nil || backend.Primary == nil || backend.Fallback == nil {
		return "unconfigured"
	}
	return backend.Primary.Name() + "+fallback:" + backend.Fallback.Name()
}

func (backend *RecoveringInferenceBackend) Ready(ctx context.Context, model *LocalModel) (bool, string) {
	if backend == nil || backend.Primary == nil || backend.Fallback == nil {
		return false, "recovery backend is not configured"
	}
	backend.mu.Lock()
	open := time.Now().Before(backend.openUntil)
	backend.mu.Unlock()
	if open {
		return backend.Fallback.Ready(ctx, model)
	}
	ready, reason := backend.Primary.Ready(ctx, model)
	if ready {
		return true, backend.Primary.Name() + " ready"
	}
	fallbackReady, fallbackReason := backend.Fallback.Ready(ctx, model)
	return fallbackReady, "primary unavailable: " + reason + "; fallback: " + fallbackReason
}

func (backend *RecoveringInferenceBackend) notePrimaryFailure() {
	backend.mu.Lock()
	defer backend.mu.Unlock()
	backend.consecutiveFailures++
	if backend.consecutiveFailures >= backend.Policy.FailureThreshold {
		backend.openUntil = time.Now().Add(backend.Policy.Cooldown)
		backend.consecutiveFailures = 0
	}
}

func (backend *RecoveringInferenceBackend) notePrimarySuccess() {
	backend.mu.Lock()
	backend.consecutiveFailures = 0
	backend.openUntil = time.Time{}
	backend.mu.Unlock()
}

func validateInferenceBackendOutput(model *LocalModel, output []float64) error {
	if model == nil || len(model.layers) == 0 ||
		len(output) != model.layers[len(model.layers)-1].output {
		return errors.New("backend returned an output with an invalid shape")
	}
	for _, value := range output {
		if math.IsNaN(value) || math.IsInf(value, 0) {
			return errors.New("backend returned a non-finite output")
		}
	}
	return nil
}

func (backend *RecoveringInferenceBackend) Infer(ctx context.Context, model *LocalModel, input []float64) ([]float64, error) {
	if backend == nil || backend.Primary == nil || backend.Fallback == nil || ctx == nil {
		return nil, errors.New("recovery backend is not configured")
	}
	backend.mu.Lock()
	open := time.Now().Before(backend.openUntil)
	backend.mu.Unlock()
	if open {
		return backend.runFallback(ctx, model, input, "primary circuit breaker is open")
	}
	var primaryErr error
	for attempt := 0; attempt <= backend.Policy.MaximumRetries; attempt++ {
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		output, err := backend.Primary.Infer(ctx, model, input)
		if err == nil {
			err = validateInferenceBackendOutput(model, output)
		}
		if err == nil {
			backend.notePrimarySuccess()
			return append([]float64(nil), output...), nil
		}
		primaryErr = err
		backend.notePrimaryFailure()
	}
	return backend.runFallback(ctx, model, input, "primary backend failed: "+primaryErr.Error())
}

func (backend *RecoveringInferenceBackend) runFallback(ctx context.Context, model *LocalModel,
	input []float64, reason string) ([]float64, error) {
	output, err := backend.Fallback.Infer(ctx, model, input)
	if err != nil {
		return nil, fmt.Errorf("%s; fallback %s failed: %w", reason, backend.Fallback.Name(), err)
	}
	if err := validateInferenceBackendOutput(model, output); err != nil {
		return nil, fmt.Errorf("%s; fallback output is invalid: %w", reason, err)
	}
	return append([]float64(nil), output...), nil
}
