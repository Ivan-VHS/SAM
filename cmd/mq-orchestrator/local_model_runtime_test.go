package main

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"math"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
	"time"
)

func writeLocalModelFixture(t *testing.T, root string, weights []float64) LocalModelManifest {
	t.Helper()
	modelDir := filepath.Join(root, "demo")
	if err := os.MkdirAll(modelDir, 0o700); err != nil {
		t.Fatal(err)
	}
	artifact := make([]byte, len(weights)*8)
	for index, value := range weights {
		binary.LittleEndian.PutUint64(artifact[index*8:], math.Float64bits(value))
	}
	digest := sha256.Sum256(artifact)
	if err := os.WriteFile(filepath.Join(modelDir, "weights.bin"), artifact, 0o600); err != nil {
		t.Fatal(err)
	}
	manifest := LocalModelManifest{
		Schema: localModelSchema, ModelID: "demo.linear", Version: "1.0.0",
		Task: "embedding", Format: localModelFormat,
		WeightsFile: "demo/weights.bin", WeightsSHA256: hex.EncodeToString(digest[:]),
		Layers: []LocalDenseLayerManifest{
			{Input: 2, Output: 2, Activation: "linear"},
		},
		MaximumMemoryBytes: 1 << 20,
		License: "MIT",
		DatasetProvenance: "fixture dataset generated for deterministic runtime tests",
		RightsReference: "rights:fixture:approved",
	}
	encoded, err := json.Marshal(manifest)
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(modelDir, "model.json"), encoded, 0o600); err != nil {
		t.Fatal(err)
	}
	return manifest
}

func pinnedRegistry(t *testing.T, root string) *ModelRegistry {
	t.Helper()
	manifestBytes, err := os.ReadFile(filepath.Join(root, "demo", "model.json"))
	if err != nil {
		t.Fatal(err)
	}
	digest := sha256.Sum256(manifestBytes)
	registry, err := NewModelRegistry(root, defaultModelArtifactBytes, hex.EncodeToString(digest[:]))
	if err != nil {
		t.Fatal(err)
	}
	return registry
}

func loadFixtureModel(t *testing.T) (*ModelRegistry, *LocalModel) {
	t.Helper()
	root := t.TempDir()
	writeLocalModelFixture(t, root, []float64{
		1, 1, 2, -1, // row-major weights
		0.5, 1, // biases
	})
	registry := pinnedRegistry(t, root)
	model, err := registry.Load("demo/model.json")
	if err != nil {
		t.Fatal(err)
	}
	return registry, model
}

func TestLocalModelRegistryVerifiesAndLoadsDenseWeights(t *testing.T) {
	registry, model := loadFixtureModel(t)
	if model.Manifest.ModelID != "demo.linear" || model.Manifest.Version != "1.0.0" {
		t.Fatalf("unexpected model identity: %+v", model.Manifest)
	}
	if len(model.layers) != 1 || len(registry.List()) != 1 {
		t.Fatalf("model registry did not publish the verified model")
	}
	if _, ok := registry.Get("demo.linear", "1.0.0"); !ok {
		t.Fatal("loaded model version is not discoverable")
	}
}

func TestLocalCPUInferenceProducesExpectedResult(t *testing.T) {
	registry, _ := loadFixtureModel(t)
	runtime := &LocalInferenceRuntime{Registry: registry}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()

	result, err := runtime.Infer(ctx, "demo.linear", "1.0.0", []float64{1, 2}, time.Second)
	if err != nil {
		t.Fatal(err)
	}
	if result.Backend != "cpu" || result.ArtifactSHA256 == "" {
		t.Fatalf("unexpected inference provenance: %+v", result)
	}
	if len(result.Output) != 2 || math.Abs(result.Output[0]-3.5) > 1e-12 ||
		math.Abs(result.Output[1]-1.0) > 1e-12 {
		t.Fatalf("unexpected dense inference output: %v", result.Output)
	}
}

func TestLocalModelRegistryRejectsDigestMismatch(t *testing.T) {
	root := t.TempDir()
	manifest := writeLocalModelFixture(t, root, []float64{1, 0, 0, 1, 0, 0})
	manifest.WeightsSHA256 = strings.Repeat("0", 64)
	encoded, _ := json.Marshal(manifest)
	if err := os.WriteFile(filepath.Join(root, "demo", "model.json"), encoded, 0o600); err != nil {
		t.Fatal(err)
	}
	registry := pinnedRegistry(t, root)
	if _, err := registry.Load("demo/model.json"); err == nil {
		t.Fatal("artifact with a mismatched digest was loaded")
	}
	if len(registry.List()) != 0 {
		t.Fatal("failed model load changed the live registry")
	}
}

func TestLocalModelRegistryRejectsSymlinkedWeights(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("symlink creation may require elevated Windows privileges")
	}
	root := t.TempDir()
	external := filepath.Join(t.TempDir(), "external.bin")
	if err := os.WriteFile(external, make([]byte, 48), 0o600); err != nil {
		t.Fatal(err)
	}
	modelDir := filepath.Join(root, "demo")
	if err := os.MkdirAll(modelDir, 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.Symlink(external, filepath.Join(modelDir, "weights.bin")); err != nil {
		t.Fatal(err)
	}
	manifest := LocalModelManifest{
		Schema: localModelSchema, ModelID: "demo.linear", Version: "1.0.0",
		Task: "dense_inference", Format: localModelFormat,
		WeightsFile: "demo/weights.bin", WeightsSHA256: hex.EncodeToString(make([]byte, 32)),
		Layers: []LocalDenseLayerManifest{{Input: 2, Output: 2, Activation: "linear"}},
		MaximumMemoryBytes: 1 << 20, License: "MIT",
		DatasetProvenance: "fixture", RightsReference: "rights:fixture",
	}
	encoded, _ := json.Marshal(manifest)
	if err := os.WriteFile(filepath.Join(modelDir, "model.json"), encoded, 0o600); err != nil {
		t.Fatal(err)
	}
	registry := pinnedRegistry(t, root)
	if _, err := registry.Load("demo/model.json"); err == nil {
		t.Fatal("registry followed a symlinked model weight file")
	}
}

func TestLocalModelRegistryRejectsManifestTraversalAndUnknownFields(t *testing.T) {
	root := t.TempDir()
	registry, err := NewModelRegistry(root, defaultModelArtifactBytes, strings.Repeat("0", 64))
	if err != nil {
		t.Fatal(err)
	}
	if _, err := registry.Load("../model.json"); err == nil {
		t.Fatal("manifest traversal was accepted")
	}
	manifest := writeLocalModelFixture(t, root, []float64{1, 0, 0, 1, 0, 0})
	manifestBytes, _ := json.Marshal(manifest)
	var document map[string]any
	if err := json.Unmarshal(manifestBytes, &document); err != nil {
		t.Fatal(err)
	}
	document["unexpected"] = true
	encoded, _ := json.Marshal(document)
	if err := os.WriteFile(filepath.Join(root, "demo", "model.json"), encoded, 0o600); err != nil {
		t.Fatal(err)
	}
	registry = pinnedRegistry(t, root)
	if _, err := registry.Load("demo/model.json"); err == nil {
		t.Fatal("unknown manifest fields were accepted")
	}
}

func TestLocalModelRegistryRejectsNonFiniteWeights(t *testing.T) {
	root := t.TempDir()
	manifest := writeLocalModelFixture(t, root, []float64{1, 0, 0, math.NaN(), 0, 0})
	artifact, err := os.ReadFile(filepath.Join(root, "demo", "weights.bin"))
	if err != nil {
		t.Fatal(err)
	}
	digest := sha256.Sum256(artifact)
	manifest.WeightsSHA256 = hex.EncodeToString(digest[:])
	encoded, _ := json.Marshal(manifest)
	if err := os.WriteFile(filepath.Join(root, "demo", "model.json"), encoded, 0o600); err != nil {
		t.Fatal(err)
	}
	registry := pinnedRegistry(t, root)
	if _, err := registry.Load("demo/model.json"); err == nil {
		t.Fatal("model with a NaN weight was loaded")
	}
}

type unavailableGPU struct {
	ready bool
	err   error
}

func (backend unavailableGPU) Name() string { return "test-gpu" }
func (backend unavailableGPU) DeviceID() string { return "test-device" }
func (backend unavailableGPU) Ready(context.Context, *LocalModel) (bool, string) {
	return backend.ready, "test GPU is not available"
}
func (backend unavailableGPU) Infer(context.Context, *LocalModel, []float64) ([]float64, error) {
	if backend.err != nil {
		return nil, backend.err
	}
	return nil, errors.New("GPU execution should not be called in this test")
}

func TestLocalInferenceUsesGPUAdapterWhenReady(t *testing.T) {
	registry, _ := loadFixtureModel(t)
	runtime := &LocalInferenceRuntime{
		Registry: registry,
		GPU: readyFixtureGPU{},
	}
	result, err := runtime.Infer(context.Background(), "demo.linear", "1.0.0", []float64{1, 2}, time.Second)
	if err != nil {
		t.Fatal(err)
	}
	if result.Backend != "fixture-gpu" || result.DeviceReason != "fixture-device" {
		t.Fatalf("GPU adapter was not selected: %+v", result)
	}
}

type readyFixtureGPU struct{}

func (readyFixtureGPU) Name() string { return "fixture-gpu" }
func (readyFixtureGPU) DeviceID() string { return "fixture-device" }
func (readyFixtureGPU) Ready(context.Context, *LocalModel) (bool, string) { return true, "ready" }
func (readyFixtureGPU) Infer(_ context.Context, _ *LocalModel, input []float64) ([]float64, error) {
	return []float64{input[0] + input[1], input[0] - input[1]}, nil
}

func TestLocalInferenceFallsBackToCPUWhenGPUUnavailable(t *testing.T) {
	registry, _ := loadFixtureModel(t)
	runtime := &LocalInferenceRuntime{Registry: registry, GPU: unavailableGPU{}, AllowCPUFallback: true}
	result, err := runtime.Infer(context.Background(), "demo.linear", "1.0.0", []float64{1, 2}, time.Second)
	if err != nil {
		t.Fatal(err)
	}
	if result.Backend != "cpu" || result.DeviceReason != "test GPU is not available" {
		t.Fatalf("CPU fallback provenance is missing: %+v", result)
	}
}

func TestLocalCPUInferenceRejectsInvalidInputsAndCancelledRequests(t *testing.T) {
	registry, _ := loadFixtureModel(t)
	runtime := &LocalInferenceRuntime{Registry: registry}
	if _, err := runtime.Infer(context.Background(), "missing", "1.0.0", []float64{1, 2}, time.Second); err == nil {
		t.Fatal("unknown model was executed")
	}
	if _, err := runtime.Infer(context.Background(), "demo.linear", "1.0.0", []float64{math.NaN(), 2}, time.Second); err == nil {
		t.Fatal("NaN input was accepted")
	}
	if _, err := runtime.Infer(context.Background(), "demo.linear", "1.0.0", []float64{1}, time.Second); err == nil {
		t.Fatal("wrong input width was accepted")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := runtime.Infer(ctx, "demo.linear", "1.0.0", []float64{1, 2}, time.Second); err == nil {
		t.Fatal("cancelled inference was allowed to complete")
	}
	if _, err := runtime.Infer(context.Background(), "demo.linear", "1.0.0", []float64{1, 2}, 0); err == nil {
		t.Fatal("zero inference deadline was accepted")
	}
}


func TestLocalModelRegistryRejectsUnpinnedManifest(t *testing.T) {
	root := t.TempDir()
	writeLocalModelFixture(t, root, []float64{1, 0, 0, 1, 0, 0})
	registry, err := NewModelRegistry(root, defaultModelArtifactBytes, strings.Repeat("0", 64))
	if err != nil {
		t.Fatal(err)
	}
	if _, err := registry.Load("demo/model.json"); err == nil {
		t.Fatal("manifest not pinned by the trusted registry configuration was loaded")
	}
	if len(registry.List()) != 0 {
		t.Fatal("untrusted manifest changed the live registry")
	}
}
