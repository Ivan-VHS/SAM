package main

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"time"
)

const (
	localModelSchema       = "sam.local-model.v1"
	localModelFormat       = "sam.dense.f64.v1"
	maxLocalModelLayers    = 32
	maxLocalModelWidth     = 4096
	maxLocalModelParameters = 4_194_304
	defaultModelArtifactBytes int64 = 64 << 20
)

var (
	localModelIDPattern = regexp.MustCompile(`^[a-z][a-z0-9._-]{0,127}$`)
	localModelVersionPattern = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}$`)
	localModelDigestPattern = regexp.MustCompile(`^[a-fA-F0-9]{64}$`)
)

type LocalDenseLayerManifest struct {
	Input      int    `json:"input"`
	Output     int    `json:"output"`
	Activation string `json:"activation"`
}

type LocalModelManifest struct {
	Schema             string                     `json:"schema"`
	ModelID            string                     `json:"model_id"`
	Version            string                     `json:"version"`
	Task               string                     `json:"task"`
	Format             string                     `json:"format"`
	WeightsFile        string                     `json:"weights_file"`
	WeightsSHA256      string                     `json:"weights_sha256"`
	Layers             []LocalDenseLayerManifest  `json:"layers"`
	MaximumMemoryBytes int64                      `json:"maximum_memory_bytes"`
	License            string                     `json:"license"`
	DatasetProvenance  string                     `json:"dataset_provenance"`
	RightsReference    string                     `json:"rights_reference"`
}

type localDenseLayer struct {
	input      int
	output     int
	activation string
	weights    []float64
	biases     []float64
}

type LocalModel struct {
	Manifest LocalModelManifest
	ManifestSHA256 string
	Digest   string
	layers   []localDenseLayer
}

type ModelRegistry struct {
	root                 string
	maximumArtifactBytes int64
	trustedManifestDigests map[string]struct{}
	mu                   sync.RWMutex
	models               map[string]*LocalModel
}

func NewModelRegistry(root string, maximumArtifactBytes int64, trustedManifestDigests ...string) (*ModelRegistry, error) {
	if strings.TrimSpace(root) == "" {
		return nil, errors.New("model registry root is required")
	}
	if maximumArtifactBytes <= 0 || maximumArtifactBytes > defaultModelArtifactBytes {
		maximumArtifactBytes = defaultModelArtifactBytes
	}
	if len(trustedManifestDigests) == 0 || len(trustedManifestDigests) > 256 {
		return nil, errors.New("model registry requires 1..256 out-of-band manifest SHA-256 pins")
	}
	trusted := make(map[string]struct{}, len(trustedManifestDigests))
	for _, digest := range trustedManifestDigests {
		if !localModelDigestPattern.MatchString(digest) {
			return nil, errors.New("trusted manifest pin is not a SHA-256 digest")
		}
		trusted[strings.ToLower(digest)] = struct{}{}
	}
	absolute, err := filepath.Abs(root)
	if err != nil {
		return nil, fmt.Errorf("resolve model registry root: %w", err)
	}
	info, err := os.Lstat(absolute)
	if err != nil {
		return nil, fmt.Errorf("inspect model registry root: %w", err)
	}
	if info.Mode()&os.ModeSymlink != 0 || !info.IsDir() {
		return nil, errors.New("model registry root must be a real directory, not a symlink")
	}
	resolved, err := filepath.EvalSymlinks(absolute)
	if err != nil || filepath.Clean(resolved) != filepath.Clean(absolute) {
		return nil, errors.New("model registry root must not resolve through a symlink")
	}
	return &ModelRegistry{
		root: absolute, maximumArtifactBytes: maximumArtifactBytes,
		trustedManifestDigests: trusted, models: make(map[string]*LocalModel),
	}, nil
}

func (registry *ModelRegistry) safeRegularFile(relative string) (string, os.FileInfo, error) {
	if registry == nil || relative == "" || filepath.IsAbs(relative) ||
		strings.Contains(relative, "\\") || strings.ContainsRune(relative, 0) {
		return "", nil, errors.New("model artifact path must be a non-empty relative path")
	}
	clean := filepath.Clean(relative)
	if clean == "." || clean == ".." || strings.HasPrefix(clean, ".."+string(os.PathSeparator)) {
		return "", nil, errors.New("model artifact path escapes the registry")
	}
	current := registry.root
	parts := strings.Split(clean, string(os.PathSeparator))
	for index, part := range parts {
		if part == "" || part == "." || part == ".." {
			return "", nil, errors.New("model artifact path contains an invalid component")
		}
		current = filepath.Join(current, part)
		info, err := os.Lstat(current)
		if err != nil {
			return "", nil, fmt.Errorf("inspect model path component: %w", err)
		}
		if info.Mode()&os.ModeSymlink != 0 {
			return "", nil, errors.New("model artifact path must not traverse symlinks or reparse points")
		}
		if index < len(parts)-1 && !info.IsDir() {
			return "", nil, errors.New("model artifact parent component is not a directory")
		}
		if index == len(parts)-1 && !info.Mode().IsRegular() {
			return "", nil, errors.New("model artifact must be a regular file")
		}
	}
	relativeToRoot, err := filepath.Rel(registry.root, current)
	if err != nil || relativeToRoot == ".." || strings.HasPrefix(relativeToRoot, ".."+string(os.PathSeparator)) {
		return "", nil, errors.New("model artifact resolves outside the registry")
	}
	info, err := os.Stat(current)
	if err != nil {
		return "", nil, err
	}
	return current, info, nil
}

func validateLocalManifest(manifest LocalModelManifest, artifactSize int64, maximumArtifactBytes int64) (int, error) {
	if manifest.Schema != localModelSchema || manifest.Format != localModelFormat {
		return 0, errors.New("unsupported local model schema or artifact format")
	}
	if !localModelIDPattern.MatchString(manifest.ModelID) ||
		!localModelVersionPattern.MatchString(manifest.Version) {
		return 0, errors.New("model identity or version is invalid")
	}
	switch manifest.Task {
	case "dense_inference", "embedding", "reranking", "classification":
	default:
		return 0, errors.New("unsupported local model task")
	}
	if !localModelDigestPattern.MatchString(manifest.WeightsSHA256) {
		return 0, errors.New("model weights SHA-256 digest is required")
	}
	if strings.TrimSpace(manifest.License) == "" || len(manifest.License) > 256 ||
		strings.TrimSpace(manifest.DatasetProvenance) == "" || len(manifest.DatasetProvenance) > 2048 ||
		strings.TrimSpace(manifest.RightsReference) == "" || len(manifest.RightsReference) > 512 {
		return 0, errors.New("model license, dataset provenance and rights reference are mandatory")
	}
	if manifest.MaximumMemoryBytes < 1 || manifest.MaximumMemoryBytes > 512<<20 ||
		manifest.MaximumMemoryBytes > maximumArtifactBytes*4 {
		return 0, errors.New("model memory budget is outside the supported registry limits")
	}
	if len(manifest.Layers) == 0 || len(manifest.Layers) > maxLocalModelLayers {
		return 0, errors.New("model layer count is outside 1..32")
	}
	parameters := 0
	previous := 0
	for index, layer := range manifest.Layers {
		if layer.Input < 1 || layer.Input > maxLocalModelWidth ||
			layer.Output < 1 || layer.Output > maxLocalModelWidth {
			return 0, fmt.Errorf("layer %d dimensions are outside the supported range", index)
		}
		if index > 0 && layer.Input != previous {
			return 0, fmt.Errorf("layer %d input does not match the previous layer output", index)
		}
		switch layer.Activation {
		case "linear", "relu", "tanh", "sigmoid":
		default:
			return 0, fmt.Errorf("layer %d activation is unsupported", index)
		}
		if layer.Input > (maxLocalModelParameters-parameters-layer.Output)/layer.Output {
			return 0, errors.New("model parameter count overflows its hard limit")
		}
		parameters += layer.Input*layer.Output + layer.Output
		previous = layer.Output
	}
	expectedBytes := int64(parameters) * 8
	if expectedBytes != artifactSize || expectedBytes > maximumArtifactBytes {
		return 0, fmt.Errorf("weights artifact size mismatch: got %d bytes, expected %d", artifactSize, expectedBytes)
	}
	if manifest.MaximumMemoryBytes < expectedBytes {
		return 0, errors.New("model memory budget is smaller than its verified weights")
	}
	return parameters, nil
}

// Load validates the manifest, rejects linked paths, verifies the artifact
// digest, checks dimensions and finite weights, then publishes an immutable model.
func (registry *ModelRegistry) Load(manifestPath string) (*LocalModel, error) {
	if registry == nil {
		return nil, errors.New("model registry is nil")
	}
	fullManifest, manifestInfo, err := registry.safeRegularFile(manifestPath)
	if err != nil {
		return nil, fmt.Errorf("model manifest: %w", err)
	}
	if manifestInfo.Size() <= 0 || manifestInfo.Size() > 1<<20 {
		return nil, errors.New("model manifest size is outside the 1 MiB limit")
	}
	rawManifest, err := os.ReadFile(fullManifest)
	if err != nil {
		return nil, fmt.Errorf("read model manifest: %w", err)
	}
	manifestDigestBytes := sha256.Sum256(rawManifest)
	manifestDigest := hex.EncodeToString(manifestDigestBytes[:])
	if _, trusted := registry.trustedManifestDigests[manifestDigest]; !trusted {
		return nil, errors.New("model manifest SHA-256 is not pinned by the trusted registry configuration")
	}
	decoder := json.NewDecoder(strings.NewReader(string(rawManifest)))
	decoder.DisallowUnknownFields()
	var manifest LocalModelManifest
	if err := decoder.Decode(&manifest); err != nil {
		return nil, fmt.Errorf("decode model manifest: %w", err)
	}
	if err := decoder.Decode(&struct{}{}); err != io.EOF {
		return nil, errors.New("model manifest contains trailing JSON data")
	}

	weightsPath, weightsInfo, err := registry.safeRegularFile(manifest.WeightsFile)
	if err != nil {
		return nil, fmt.Errorf("model weights: %w", err)
	}
	if weightsInfo.Size() <= 0 || weightsInfo.Size() > registry.maximumArtifactBytes {
		return nil, errors.New("model weights exceed the configured artifact limit")
	}
	if _, err := validateLocalManifest(manifest, weightsInfo.Size(), registry.maximumArtifactBytes); err != nil {
		return nil, err
	}
	weightsFile, err := os.Open(weightsPath)
	if err != nil {
		return nil, fmt.Errorf("open model weights: %w", err)
	}
	defer weightsFile.Close()
	hash := sha256.New()
	rawWeights, err := io.ReadAll(io.TeeReader(io.LimitReader(weightsFile, registry.maximumArtifactBytes+1), hash))
	if err != nil {
		return nil, fmt.Errorf("read model weights: %w", err)
	}
	if int64(len(rawWeights)) != weightsInfo.Size() {
		return nil, errors.New("model weights changed while being read")
	}
	digest := hex.EncodeToString(hash.Sum(nil))
	if !strings.EqualFold(digest, manifest.WeightsSHA256) {
		return nil, errors.New("model weights SHA-256 does not match the manifest")
	}

	model := &LocalModel{Manifest: manifest, ManifestSHA256: manifestDigest, Digest: digest}
	cursor := 0
	model.layers = make([]localDenseLayer, 0, len(manifest.Layers))
	for index, layer := range manifest.Layers {
		weightCount := layer.Input * layer.Output
		weights := make([]float64, weightCount)
		biases := make([]float64, layer.Output)
		for item := range weights {
			value := math.Float64frombits(binary.LittleEndian.Uint64(rawWeights[cursor : cursor+8]))
			cursor += 8
			if math.IsNaN(value) || math.IsInf(value, 0) {
				return nil, fmt.Errorf("layer %d contains a non-finite weight", index)
			}
			weights[item] = value
		}
		for item := range biases {
			value := math.Float64frombits(binary.LittleEndian.Uint64(rawWeights[cursor : cursor+8]))
			cursor += 8
			if math.IsNaN(value) || math.IsInf(value, 0) {
				return nil, fmt.Errorf("layer %d contains a non-finite bias", index)
			}
			biases[item] = value
		}
		model.layers = append(model.layers, localDenseLayer{
			input: layer.Input, output: layer.Output, activation: layer.Activation,
			weights: weights, biases: biases,
		})
	}
	if cursor != len(rawWeights) {
		return nil, errors.New("model weights contain unclaimed trailing values")
	}

	registry.mu.Lock()
	key := manifest.ModelID + "@" + manifest.Version
	if previous, exists := registry.models[key]; exists {
		registry.mu.Unlock()
		if previous.Digest != model.Digest {
			return nil, errors.New("an immutable model ID/version is already registered with a different artifact digest")
		}
		return previous, nil
	}
	registry.models[key] = model
	registry.mu.Unlock()
	return model, nil
}

func (registry *ModelRegistry) Get(modelID, version string) (*LocalModel, bool) {
	if registry == nil {
		return nil, false
	}
	registry.mu.RLock()
	defer registry.mu.RUnlock()
	model, ok := registry.models[modelID+"@"+version]
	return model, ok
}

func (registry *ModelRegistry) List() []LocalModelManifest {
	if registry == nil {
		return nil
	}
	registry.mu.RLock()
	defer registry.mu.RUnlock()
	items := make([]LocalModelManifest, 0, len(registry.models))
	for _, model := range registry.models {
		items = append(items, model.Manifest)
	}
	return items
}

type InferenceBackend interface {
	Name() string
	Ready(context.Context, *LocalModel) (bool, string)
	Infer(context.Context, *LocalModel, []float64) ([]float64, error)
}

type CPUInferenceBackend struct{}

func (CPUInferenceBackend) Name() string { return "cpu" }

func (CPUInferenceBackend) Ready(ctx context.Context, _ *LocalModel) (bool, string) {
	if ctx == nil {
		return false, "context is required"
	}
	return ctx.Err() == nil, "CPU backend is available"
}

func activateLocal(value float64, activation string) float64 {
	switch activation {
	case "linear":
		return value
	case "relu":
		if value > 0 {
			return value
		}
		return 0
	case "tanh":
		return math.Tanh(value)
	case "sigmoid":
		if value >= 0 {
			e := math.Exp(-value)
			return 1 / (1 + e)
		}
		e := math.Exp(value)
		return e / (1 + e)
	default:
		return math.NaN()
	}
}

func (CPUInferenceBackend) Infer(ctx context.Context, model *LocalModel, input []float64) ([]float64, error) {
	if ctx == nil || model == nil || len(model.layers) == 0 {
		return nil, errors.New("CPU inference requires a context and a loaded model")
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	first := model.layers[0]
	if len(input) != first.input {
		return nil, fmt.Errorf("model input width mismatch: got %d, want %d", len(input), first.input)
	}
	for _, value := range input {
		if math.IsNaN(value) || math.IsInf(value, 0) {
			return nil, errors.New("model input contains a non-finite value")
		}
	}
	source := append([]float64(nil), input...)
	for layerIndex, layer := range model.layers {
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		destination := make([]float64, layer.output)
		for neuron := 0; neuron < layer.output; neuron++ {
			if neuron&31 == 0 {
				if err := ctx.Err(); err != nil {
					return nil, err
				}
			}
			sum := layer.biases[neuron]
			offset := neuron * layer.input
			for item := 0; item < layer.input; item++ {
				sum += layer.weights[offset+item] * source[item]
			}
			if math.IsNaN(sum) || math.IsInf(sum, 0) {
				return nil, fmt.Errorf("layer %d produced a non-finite accumulation", layerIndex)
			}
			value := activateLocal(sum, layer.activation)
			if math.IsNaN(value) || math.IsInf(value, 0) {
				return nil, fmt.Errorf("layer %d produced a non-finite activation", layerIndex)
			}
			destination[neuron] = value
		}
		source = destination
	}
	return append([]float64(nil), source...), nil
}

// GPUInferenceBackend is the accelerator adapter boundary. A backend may be
// installed only by a host that verified the driver, device and compute ABI.
// The runtime falls back to CPU when the adapter reports unavailable.
type GPUInferenceBackend interface {
	InferenceBackend
	DeviceID() string
}

type LocalInferenceResult struct {
	ModelID      string
	ModelVersion string
	ManifestSHA256 string
	ArtifactSHA256 string
	Backend      string
	DeviceReason string
	Output       []float64
	Duration     time.Duration
}

type LocalInferenceRuntime struct {
	Registry   *ModelRegistry
	CPU        InferenceBackend
	GPU        GPUInferenceBackend
	AllowCPUFallback bool
}

func (runtime *LocalInferenceRuntime) Infer(ctx context.Context, modelID, version string, input []float64, deadline time.Duration) (LocalInferenceResult, error) {
	if runtime == nil || runtime.Registry == nil {
		return LocalInferenceResult{}, errors.New("local inference runtime is not configured")
	}
	if ctx == nil {
		return LocalInferenceResult{}, errors.New("inference context is required")
	}
	if deadline <= 0 || deadline > 10*time.Minute {
		return LocalInferenceResult{}, errors.New("inference deadline must be in 1ns..10m")
	}
	model, ok := runtime.Registry.Get(modelID, version)
	if !ok {
		return LocalInferenceResult{}, errors.New("model version is not present in the verified registry")
	}
	callCtx, cancel := context.WithTimeout(ctx, deadline)
	defer cancel()
	started := time.Now()

	validateOutput := func(output []float64) error {
		if len(model.layers) == 0 || len(output) != model.layers[len(model.layers)-1].output {
			return errors.New("inference backend returned an output with the wrong shape")
		}
		for _, value := range output {
			if math.IsNaN(value) || math.IsInf(value, 0) {
				return errors.New("inference backend returned a non-finite output")
			}
		}
		return nil
	}
	if runtime.GPU != nil {
		ready, reason := runtime.GPU.Ready(callCtx, model)
		if ready {
			output, err := runtime.GPU.Infer(callCtx, model, input)
			if err == nil {
				err = validateOutput(output)
			}
			if err == nil {
				return LocalInferenceResult{
					ModelID: modelID, ModelVersion: version, ManifestSHA256: model.ManifestSHA256, ArtifactSHA256: model.Digest,
					Backend: runtime.GPU.Name(), DeviceReason: runtime.GPU.DeviceID(),
					Output: append([]float64(nil), output...), Duration: time.Since(started),
				}, nil
			}
			if !runtime.AllowCPUFallback {
				return LocalInferenceResult{}, fmt.Errorf("GPU inference failed validation or execution: %w", err)
			}
			reason = "GPU inference failed; CPU fallback selected: " + err.Error()
		}
		if reason == "" {
			reason = "GPU adapter is not available"
		}
		if !runtime.AllowCPUFallback {
			return LocalInferenceResult{}, fmt.Errorf("GPU backend unavailable and CPU fallback is disabled: %s", reason)
		}
		cpu := runtime.CPU
		if cpu == nil {
			cpu = CPUInferenceBackend{}
		}
		output, err := cpu.Infer(callCtx, model, input)
		if err != nil {
			return LocalInferenceResult{}, fmt.Errorf("CPU fallback failed: %w", err)
		}
		if err := validateOutput(output); err != nil {
			return LocalInferenceResult{}, fmt.Errorf("CPU fallback returned invalid output: %w", err)
		}
		return LocalInferenceResult{
			ModelID: modelID, ModelVersion: version, ManifestSHA256: model.ManifestSHA256, ArtifactSHA256: model.Digest,
			Backend: cpu.Name(), DeviceReason: reason + "; CPU fallback selected",
			Output: append([]float64(nil), output...), Duration: time.Since(started),
		}, nil
	}

	cpu := runtime.CPU
	if cpu == nil {
		cpu = CPUInferenceBackend{}
	}
	output, err := cpu.Infer(callCtx, model, input)
	if err != nil {
		return LocalInferenceResult{}, err
	}
	return LocalInferenceResult{
		ModelID: modelID, ModelVersion: version, ManifestSHA256: model.ManifestSHA256, ArtifactSHA256: model.Digest,
		Backend: cpu.Name(), DeviceReason: "CPU backend selected", Output: output,
		Duration: time.Since(started),
	}, nil
}
