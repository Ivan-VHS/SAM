package main

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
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

func TestNeuroRemoteVisionRequiresHostApprovedMediaTransfer(t *testing.T) {
	data := fixturePNG()
	provider := fixtureRemoteVisionProvider()
	var providerCalls int
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		providerCalls++
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"model":"vision-test","status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"A small image."}]}],"usage":{"input_tokens":20,"output_tokens":5}}`))
	}))
	defer server.Close()
	runtime := testRuntime(provider, server.URL+"/v1/responses", server.Client())
	runtime.ArtifactResolver = &fixtureNeuroArtifactResolver{
		assets: map[string][]byte{"local://assets/fixture.png": data},
		mimeTypes: map[string]string{"local://assets/fixture.png": "image/png"},
	}
	approval := &fixtureNeuroRemoteApproval{}
	runtime.RemoteMediaApprovalVerifier = approval
	request := fixtureImageRequest(data)
	if _, err := runtime.Complete(context.Background(), request); err == nil ||
		!strings.Contains(err.Error(), "remote media transfer approval failed") {
		t.Fatalf("remote image call without approval was not rejected: %v", err)
	}
	if providerCalls != 0 {
		t.Fatal("remote provider was called before image-transfer approval")
	}

	approval.approved = true
	result, err := runtime.Complete(context.Background(), request)
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "A small image." || approval.calls != 2 || providerCalls != 1 {
		t.Fatalf("approved vision call did not complete: result=%+v approvals=%d provider calls=%d",
			result, approval.calls, providerCalls)
	}
}

func TestNeuroVisionProviderReceivesImagesInResponsesWireFormat(t *testing.T) {
	data := fixturePNG()
	provider := fixtureRemoteVisionProvider()
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var payload map[string]any
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Fatal(err)
		}
		input, ok := payload["input"].([]any)
		if !ok || len(input) != 1 {
			t.Fatalf("unexpected Responses input: %#v", payload["input"])
		}
		message := input[0].(map[string]any)
		content := message["content"].([]any)
		foundImage := false
		for _, raw := range content {
			part := raw.(map[string]any)
			if part["type"] == "input_image" {
				url, _ := part["image_url"].(string)
				if strings.HasPrefix(url, "data:image/png;base64,") {
					foundImage = true
				}
			}
		}
		if !foundImage {
			t.Fatal("Responses payload did not contain a data-URL image block")
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"model":"vision-test","status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":"Image payload accepted."}]}],"usage":{"input_tokens":20,"output_tokens":5}}`))
	}))
	defer server.Close()
	runtime := testRuntime(provider, server.URL+"/v1/responses", server.Client())
	runtime.ArtifactResolver = &fixtureNeuroArtifactResolver{
		assets: map[string][]byte{"local://assets/fixture.png": data},
		mimeTypes: map[string]string{"local://assets/fixture.png": "image/png"},
	}
	runtime.RemoteMediaApprovalVerifier = &fixtureNeuroRemoteApproval{approved: true}
	result, err := runtime.Complete(context.Background(), fixtureImageRequest(data))
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "Image payload accepted." {
		t.Fatalf("unexpected vision completion: %+v", result)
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


func TestNeuroLocalVisionDoesNotRequireRemoteTransferApproval(t *testing.T) {
	data := fixturePNG()
	provider := fixtureLocalVisionProvider()
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var payload map[string]any
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			t.Fatal(err)
		}
		messages := payload["messages"].([]any)
		message := messages[len(messages)-1].(map[string]any)
		parts := message["content"].([]any)
		foundImage := false
		for _, raw := range parts {
			part := raw.(map[string]any)
			if part["type"] == "image_url" {
				foundImage = true
			}
		}
		if !foundImage {
			t.Fatal("local vision provider did not receive an image block")
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"model":"local-vision-test","choices":[{"message":{"content":"Local image accepted."}}],"usage":{"prompt_tokens":10,"completion_tokens":4}}`))
	}))
	defer server.Close()
	runtime := testRuntime(provider, server.URL+"/v1/chat/completions", server.Client())
	runtime.ArtifactResolver = &fixtureNeuroArtifactResolver{
		assets: map[string][]byte{"local://assets/fixture.png": data},
		mimeTypes: map[string]string{"local://assets/fixture.png": "image/png"},
	}
	// Deliberately leave the remote transfer verifier unset. Local inference
	// must not trigger a remote transfer consent path.
	request := fixtureImageRequest(data)
	request.Route.Privacy = "local_only"
	request.Route.RemoteTransferApproval = ""
	result, err := runtime.Complete(context.Background(), request)
	if err != nil {
		t.Fatal(err)
	}
	if result.Text != "Local image accepted." {
		t.Fatalf("local image inference returned an unexpected result: %+v", result)
	}
}
