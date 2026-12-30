package main

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"errors"
	"os"
	"strings"
	"testing"
)

type fixtureNeuroArtifactResolver struct {
	assets map[string][]byte
	mimeTypes map[string]string
	calls int
	err error
}

func (resolver *fixtureNeuroArtifactResolver) ReadLocalImage(_ context.Context, ref string, maximum int64) ([]byte, string, error) {
	resolver.calls++
	if resolver.err != nil {
		return nil, "", resolver.err
	}
	data, ok := resolver.assets[ref]
	if !ok {
		return nil, "", errors.New("asset not found")
	}
	if int64(len(data)) > maximum {
		return nil, "", errors.New("asset exceeds resolver budget")
	}
	return append([]byte(nil), data...), resolver.mimeTypes[ref], nil
}

type fixtureNeuroRemoteApproval struct {
	approved bool
	calls int
}

func (approval *fixtureNeuroRemoteApproval) VerifyRemoteMediaTransfer(_ context.Context, requestID, providerID, approvalRef string) error {
	approval.calls++
	if !approval.approved || requestID == "" || providerID == "" || approvalRef != "media:approved" {
		return errors.New("remote media transfer was not approved")
	}
	return nil
}

func fixturePNG() []byte {
	encoded := "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j5L8AAAAASUVORK5CYII="
	data, err := base64.StdEncoding.DecodeString(encoded)
	if err != nil {
		panic(err)
	}
	return data
}

func fixtureImageRequest(data []byte) NeuroCompletionRequest {
	digest := sha256.Sum256(data)
	request := runtimeRequest()
	request.Route.Task = "vision"
	request.Route.Modalities = []string{"text", "image"}
	request.Route.RequestedTools = nil
	request.Route.ArtifactRefs = []string{"local://assets/fixture.png"}
	request.Route.RemoteTransferApproval = "media:approved"
	request.Tools = nil
	request.Messages[0].Content = "Describe this image."
	request.Messages[0].Images = []NeuroImageReference{{
		AssetRef: "local://assets/fixture.png",
		SHA256: hex.EncodeToString(digest[:]),
		MIMEType: "image/png",
	}}
	return request
}

func fixtureRemoteVisionProvider() NeuroProvider {
	provider := runtimeProvider("openai_responses", "remote")
	provider.Modalities = []string{"text", "image", "code"}
	provider.Capabilities = append(provider.Capabilities, "vision")
	return provider
}

func fixtureLocalVisionProvider() NeuroProvider {
	provider := runtimeProvider("ollama", "local")
	provider.Modalities = []string{"text", "image", "code"}
	provider.Capabilities = append(provider.Capabilities, "vision")
	return provider
}

func TestNeuroImageResolverVerifiesLocalReferenceDigestMIMEAndSignature(t *testing.T) {
	data := fixturePNG()
	digest := sha256.Sum256(data)
	request := fixtureImageRequest(data)
	resolver := &fixtureNeuroArtifactResolver{
		assets: map[string][]byte{"local://assets/fixture.png": data},
		mimeTypes: map[string]string{"local://assets/fixture.png": "image/png"},
	}
	resolved, err := resolveNeuroImageReferences(context.Background(), request, resolver)
	if err != nil {
		t.Fatal(err)
	}
	image := resolved.Messages[0].resolvedImages[0]
	if image.MIMEType != "image/png" || !strings.HasPrefix(image.DataURL, "data:image/png;base64,") ||
		image.Base64Data != base64.StdEncoding.EncodeToString(data) {
		t.Fatalf("resolved image has invalid wire representation: %+v", image)
	}
	if resolved.Messages[0].Images[0].SHA256 != hex.EncodeToString(digest[:]) {
		t.Fatal("original image provenance was not retained")
	}
}

func TestNeuroImageResolverRejectsRemotePathsBadDigestsAndMIMEConfusion(t *testing.T) {
	data := fixturePNG()
	resolver := &fixtureNeuroArtifactResolver{
		assets: map[string][]byte{"local://assets/fixture.png": data},
		mimeTypes: map[string]string{"local://assets/fixture.png": "image/png"},
	}
	request := fixtureImageRequest(data)
	request.Messages[0].Images[0].AssetRef = "https://example.com/image.png"
	if _, err := resolveNeuroImageReferences(context.Background(), request, resolver); err == nil {
		t.Fatal("remote URL was accepted as a local image asset")
	}

	request = fixtureImageRequest(data)
	request.Messages[0].Images[0].SHA256 = strings.Repeat("0", 64)
	if _, err := resolveNeuroImageReferences(context.Background(), request, resolver); err == nil {
		t.Fatal("image digest mismatch was accepted")
	}

	request = fixtureImageRequest(data)
	request.Messages[0].Images[0].MIMEType = "image/jpeg"
	if _, err := resolveNeuroImageReferences(context.Background(), request, resolver); err == nil {
		t.Fatal("MIME mismatch or file signature confusion was accepted")
	}
}

func TestNeuroRemoteVisionIsDisabledByStrictOfflineProfile(t *testing.T) {
	data := fixturePNG()
	provider := fixtureRemoteVisionProvider()
	resolver := &fixtureNeuroArtifactResolver{
		assets: map[string][]byte{"local://assets/fixture.png": data},
		mimeTypes: map[string]string{"local://assets/fixture.png": "image/png"},
	}
	approval := &fixtureNeuroRemoteApproval{approved: true}
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		ArtifactResolver: resolver,
		RemoteMediaApprovalVerifier: approval,
	}
	_, err := runtime.Complete(context.Background(), fixtureImageRequest(data))
	if err == nil || !strings.Contains(err.Error(), "text chat, reasoning, coding and summarization only") {
		t.Fatalf("remote vision was not explicitly disabled: %v", err)
	}
	if resolver.calls != 0 || approval.calls != 0 {
		t.Fatalf("offline runtime attempted image resolution or remote media approval: resolver=%d approval=%d", resolver.calls, approval.calls)
	}
}
func TestNeuroVisionPayloadAdaptersEncodeImageBlocks(t *testing.T) {
	image := NeuroResolvedImage{
		MIMEType: "image/png", Base64Data: "cG5n",
		DataURL: "data:image/png;base64,cG5n",
	}
	message := NeuroChatMessage{Role: "user", Content: "Describe.", resolvedImages: []NeuroResolvedImage{image}}
	responses, ok := neuroResponsesContent(message).([]map[string]any)
	if !ok || len(responses) != 2 || responses[1]["type"] != "input_image" {
		t.Fatalf("Responses image adapter encoding failed: %#v", neuroResponsesContent(message))
	}
	openAI, ok := neuroOpenAIChatContent(message).([]map[string]any)
	if !ok || len(openAI) != 2 || openAI[1]["type"] != "image_url" {
		t.Fatalf("OpenAI-compatible image adapter encoding failed: %#v", neuroOpenAIChatContent(message))
	}
	anthropic, ok := neuroAnthropicContent(message).([]map[string]any)
	if !ok || len(anthropic) != 2 || anthropic[1]["type"] != "image" {
		t.Fatalf("Anthropic image adapter encoding failed: %#v", neuroAnthropicContent(message))
	}
	gemini := neuroGeminiContent(message)
	if len(gemini) != 2 || gemini[1]["type"] != "image" || gemini[1]["data"] != "cG5n" {
		t.Fatalf("Gemini image adapter encoding failed: %#v", gemini)
	}
}


func TestDirectoryNeuroArtifactResolverReadsOnlyBoundedLocalImages(t *testing.T) {
	root := t.TempDir()
	assetDirectory := root + "/assets"
	if err := os.Mkdir(assetDirectory, 0o700); err != nil {
		t.Fatal(err)
	}
	data := fixturePNG()
	if err := os.WriteFile(assetDirectory+"/fixture.png", data, 0o600); err != nil {
		t.Fatal(err)
	}
	resolver, err := NewDirectoryNeuroArtifactResolver(root)
	if err != nil {
		t.Fatal(err)
	}
	loaded, mediaType, err := resolver.ReadLocalImage(context.Background(), "local://assets/fixture.png", maxNeuroImageBytes)
	if err != nil {
		t.Fatal(err)
	}
	if mediaType != "image/png" || string(loaded) != string(data) {
		t.Fatalf("local image resolver returned unexpected content: %s", mediaType)
	}
	if _, _, err := resolver.ReadLocalImage(context.Background(), "https://example.com/image.png", maxNeuroImageBytes); err == nil {
		t.Fatal("resolver accepted a remote URL")
	}
	if _, _, err := resolver.ReadLocalImage(context.Background(), "local://../fixture.png", maxNeuroImageBytes); err == nil {
		t.Fatal("resolver accepted parent-directory traversal")
	}
	if _, _, err := resolver.ReadLocalImage(context.Background(), "local://assets/fixture.png", int64(len(data)-1)); err == nil {
		t.Fatal("resolver ignored the caller's byte budget")
	}
}

func TestDirectoryNeuroArtifactResolverRejectsSymlinkedAssets(t *testing.T) {
	if os.PathSeparator == 92 {
		t.Skip("symlink behavior may require elevated Windows privileges")
	}
	root := t.TempDir()
	assetDirectory := root + "/assets"
	if err := os.Mkdir(assetDirectory, 0o700); err != nil {
		t.Fatal(err)
	}
	outside := t.TempDir() + "/outside.png"
	if err := os.WriteFile(outside, fixturePNG(), 0o600); err != nil {
		t.Fatal(err)
	}
	if err := os.Symlink(outside, assetDirectory+"/linked.png"); err != nil {
		t.Fatal(err)
	}
	resolver, err := NewDirectoryNeuroArtifactResolver(root)
	if err != nil {
		t.Fatal(err)
	}
	if _, _, err := resolver.ReadLocalImage(context.Background(), "local://assets/linked.png", maxNeuroImageBytes); err == nil {
		t.Fatal("resolver followed a linked image asset")
	}
}


func TestNeuroLocalVisionIsUnavailableUntilAQualifiedLocalAdapterExists(t *testing.T) {
	data := fixturePNG()
	provider := fixtureLocalVisionProvider()
	resolver := &fixtureNeuroArtifactResolver{
		assets: map[string][]byte{"local://assets/fixture.png": data},
		mimeTypes: map[string]string{"local://assets/fixture.png": "image/png"},
	}
	runtime := &NeuroRuntime{
		Providers: []NeuroProvider{provider},
		ArtifactResolver: resolver,
	}
	_, err := runtime.Complete(context.Background(), fixtureImageRequest(data))
	if err == nil || !strings.Contains(err.Error(), "text chat, reasoning, coding and summarization only") {
		t.Fatalf("unqualified local vision path was not rejected explicitly: %v", err)
	}
	if resolver.calls != 0 {
		t.Fatalf("local image data was read despite disabled vision inference: %d reads", resolver.calls)
	}
}
