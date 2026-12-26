package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"mime"
	"os"
	"path/filepath"
	"strings"
)

const (
	maxNeuroImagesPerMessage = 4
	maxNeuroImagesPerRequest = 12
	maxNeuroImageBytes int64 = 8 << 20
	maxNeuroTotalImageBytes int64 = 32 << 20
)

type NeuroImageReference struct {
	AssetRef string
	SHA256 string
	MIMEType string
}

type NeuroResolvedImage struct {
	MIMEType string
	Base64Data string
	DataURL string
}

type NeuroArtifactResolver interface {
	// ReadLocalImage must resolve only approved local:// handles within a
	// user-authorized asset namespace. It must not interpret URLs or paths.
	ReadLocalImage(context.Context, string, int64) ([]byte, string, error)
}

 // DirectoryNeuroArtifactResolver resolves local:// references beneath one
 // pre-provisioned, non-symlink asset root. The root must be writable only by
 // the trusted host account; untrusted clients receive references, not paths.
 type DirectoryNeuroArtifactResolver struct {
	root string
 }

 func NewDirectoryNeuroArtifactResolver(root string) (*DirectoryNeuroArtifactResolver, error) {
	if strings.TrimSpace(root) == "" {
		return nil, errors.New("image asset root is required")
	}
	absolute, err := filepath.Abs(root)
	if err != nil {
		return nil, fmt.Errorf("resolve image asset root: %w", err)
	}
	info, err := os.Lstat(absolute)
	if err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
		return nil, errors.New("image asset root must be a real directory")
	}
	resolved, err := filepath.EvalSymlinks(absolute)
	if err != nil || filepath.Clean(resolved) != filepath.Clean(absolute) {
		return nil, errors.New("image asset root must not resolve through a symlink")
	}
	return &DirectoryNeuroArtifactResolver{root: absolute}, nil
 }

 func (resolver *DirectoryNeuroArtifactResolver) ReadLocalImage(ctx context.Context, reference string, maximumBytes int64) ([]byte, string, error) {
	if resolver == nil || ctx == nil || maximumBytes <= 0 || maximumBytes > maxNeuroImageBytes {
		return nil, "", errors.New("image resolver, context and bounded byte limit are required")
	}
	if !strings.HasPrefix(reference, "local://") || len(reference) > 512 ||
		strings.IndexByte(reference, 92) >= 0 ||
		strings.IndexFunc(reference, func(char rune) bool { return char < 0x20 || char == 0x7f }) >= 0 {
		return nil, "", errors.New("image asset reference must be a bounded local:// handle")
	}
	relative := strings.TrimPrefix(reference, "local://")
	parts := strings.Split(relative, "/")
	if relative == "" || filepath.IsAbs(filepath.FromSlash(relative)) || filepath.VolumeName(relative) != "" {
		return nil, "", errors.New("image asset reference is not a relative path")
	}
	current := resolver.root
	for index, part := range parts {
		if part == "" || part == "." || part == ".." || strings.Contains(part, ":") {
			return nil, "", errors.New("image asset reference contains an invalid path component")
		}
		current = filepath.Join(current, part)
		info, err := os.Lstat(current)
		if err != nil {
			return nil, "", fmt.Errorf("inspect image asset path: %w", err)
		}
		if info.Mode()&os.ModeSymlink != 0 {
			return nil, "", errors.New("image asset path must not traverse symbolic links")
		}
		if index < len(parts)-1 && !info.IsDir() {
			return nil, "", errors.New("image asset parent is not a directory")
		}
		if index == len(parts)-1 && !info.Mode().IsRegular() {
			return nil, "", errors.New("image asset is not a regular file")
		}
	}
	file, err := os.Open(current)
	if err != nil {
		return nil, "", fmt.Errorf("open image asset: %w", err)
	}
	defer file.Close()
	openedInfo, err := file.Stat()
	if err != nil || !openedInfo.Mode().IsRegular() {
		return nil, "", errors.New("opened image asset is not a regular file")
	}
	if openedInfo.Size() <= 0 || openedInfo.Size() > maximumBytes {
		return nil, "", errors.New("image asset is empty or exceeds the byte limit")
	}
	data, err := io.ReadAll(io.LimitReader(file, maximumBytes+1))
	if err != nil {
		return nil, "", fmt.Errorf("read image asset: %w", err)
	}
	if int64(len(data)) != openedInfo.Size() || int64(len(data)) > maximumBytes {
		return nil, "", errors.New("image asset changed or exceeded its limit while being read")
	}
	actualMIME := neuroDetectImageMIME(data)
	if actualMIME == "" {
		return nil, "", errors.New("image asset has an unsupported or unrecognized file signature")
	}
	if err := ctx.Err(); err != nil {
		return nil, "", err
	}
	return data, actualMIME, nil
 }

type NeuroRemoteMediaApprovalVerifier interface {
	VerifyRemoteMediaTransfer(context.Context, string, string, string) error
}

func neuroAllowedImageMIME(value string) bool {
	mediaType, _, err := mime.ParseMediaType(value)
	if err != nil {
		return false
	}
	switch strings.ToLower(mediaType) {
	case "image/png", "image/jpeg", "image/webp":
		return true
	default:
		return false
	}
}

func neuroDetectImageMIME(data []byte) string {
	if neuroImageSignatureMatches(data, "image/png") {
		return "image/png"
	}
	if neuroImageSignatureMatches(data, "image/jpeg") {
		return "image/jpeg"
	}
	if neuroImageSignatureMatches(data, "image/webp") {
		return "image/webp"
	}
	return ""
}

func neuroImageSignatureMatches(data []byte, mediaType string) bool {
	switch strings.ToLower(mediaType) {
	case "image/png":
		return len(data) >= 24 &&
			bytes.Equal(data[:8], []byte{0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a}) &&
			string(data[12:16]) == "IHDR"
	case "image/jpeg":
		return len(data) >= 4 && data[0] == 0xff && data[1] == 0xd8 &&
			data[2] == 0xff && data[len(data)-2] == 0xff && data[len(data)-1] == 0xd9
	case "image/webp":
		return len(data) >= 12 && string(data[:4]) == "RIFF" && string(data[8:12]) == "WEBP"
	default:
		return false
	}
}

func hasNeuroImages(request NeuroCompletionRequest) bool {
	for _, message := range request.Messages {
		if len(message.Images) > 0 {
			return true
		}
	}
	return false
}

func resolveNeuroImageReferences(ctx context.Context, request NeuroCompletionRequest,
	resolver NeuroArtifactResolver) (NeuroCompletionRequest, error) {
	totalCount := 0
	var totalBytes int64
	resolvedMessages := make([]NeuroChatMessage, len(request.Messages))
	for messageIndex, message := range request.Messages {
		resolvedMessages[messageIndex] = message
		resolvedMessages[messageIndex].Images = append([]NeuroImageReference(nil), message.Images...)
		resolvedMessages[messageIndex].resolvedImages = nil
		if len(message.Images) == 0 {
			continue
		}
		if resolver == nil {
			return NeuroCompletionRequest{}, errors.New("local image artifact resolver is required")
		}
		if message.Role != "user" {
			return NeuroCompletionRequest{}, errors.New("image references are accepted only on user messages")
		}
		if len(message.Images) > maxNeuroImagesPerMessage {
			return NeuroCompletionRequest{}, errors.New("message exceeds the image attachment limit")
		}
		resolved := make([]NeuroResolvedImage, 0, len(message.Images))
		for _, reference := range message.Images {
			if !strings.HasPrefix(reference.AssetRef, "local://") ||
				strings.Contains(reference.AssetRef, "..") ||
				strings.ContainsAny(reference.AssetRef, " \t\r\n") ||
				len(reference.AssetRef) > 512 {
				return NeuroCompletionRequest{}, errors.New("image asset reference must be a bounded local:// handle")
			}
			if !localModelDigestPattern.MatchString(reference.SHA256) ||
				!neuroAllowedImageMIME(reference.MIMEType) {
				return NeuroCompletionRequest{}, errors.New("image digest or MIME type is invalid")
			}
			totalCount++
			if totalCount > maxNeuroImagesPerRequest {
				return NeuroCompletionRequest{}, errors.New("request exceeds the total image attachment limit")
			}
			imageBytes, resolvedMIME, err := resolver.ReadLocalImage(ctx, reference.AssetRef, maxNeuroImageBytes)
			if err != nil {
				return NeuroCompletionRequest{}, fmt.Errorf("resolve image asset %q: %w", reference.AssetRef, err)
			}
			if len(imageBytes) == 0 || int64(len(imageBytes)) > maxNeuroImageBytes {
				return NeuroCompletionRequest{}, errors.New("resolved image is empty or exceeds the 8 MiB per-image limit")
			}
			totalBytes += int64(len(imageBytes))
			if totalBytes > maxNeuroTotalImageBytes {
				return NeuroCompletionRequest{}, errors.New("request exceeds the total image byte limit")
			}
			declaredMIME, _, _ := mime.ParseMediaType(reference.MIMEType)
			actualMIME, _, actualErr := mime.ParseMediaType(resolvedMIME)
			if actualErr != nil || !strings.EqualFold(declaredMIME, actualMIME) ||
				!neuroAllowedImageMIME(actualMIME) || !neuroImageSignatureMatches(imageBytes, actualMIME) {
				return NeuroCompletionRequest{}, errors.New("resolved image MIME type or file signature does not match its declared type")
			}
			digest := sha256.Sum256(imageBytes)
			actualDigest := hex.EncodeToString(digest[:])
			if !strings.EqualFold(actualDigest, reference.SHA256) {
				return NeuroCompletionRequest{}, errors.New("resolved image SHA-256 does not match its declared digest")
			}
			encoded := base64.StdEncoding.EncodeToString(imageBytes)
			resolved = append(resolved, NeuroResolvedImage{
				MIMEType: actualMIME, Base64Data: encoded,
				DataURL: "data:" + actualMIME + ";base64," + encoded,
			})
		}
		resolvedMessages[messageIndex].resolvedImages = resolved
	}
	request.Messages = resolvedMessages
	return request, nil
}

func neuroResponsesContent(message NeuroChatMessage) any {
	if len(message.resolvedImages) == 0 {
		return message.Content
	}
	content := make([]map[string]any, 0, 1+len(message.resolvedImages))
	if message.Content != "" {
		content = append(content, map[string]any{"type": "input_text", "text": message.Content})
	}
	for _, image := range message.resolvedImages {
		content = append(content, map[string]any{"type": "input_image", "image_url": image.DataURL})
	}
	return content
}

func neuroOpenAIChatContent(message NeuroChatMessage) any {
	if len(message.resolvedImages) == 0 {
		return message.Content
	}
	content := make([]map[string]any, 0, 1+len(message.resolvedImages))
	if message.Content != "" {
		content = append(content, map[string]any{"type": "text", "text": message.Content})
	}
	for _, image := range message.resolvedImages {
		content = append(content, map[string]any{
			"type": "image_url",
			"image_url": map[string]any{"url": image.DataURL},
		})
	}
	return content
}

func neuroAnthropicContent(message NeuroChatMessage) any {
	if len(message.resolvedImages) == 0 {
		return message.Content
	}
	content := make([]map[string]any, 0, 1+len(message.resolvedImages))
	if message.Content != "" {
		content = append(content, map[string]any{"type": "text", "text": message.Content})
	}
	for _, image := range message.resolvedImages {
		content = append(content, map[string]any{
			"type": "image",
			"source": map[string]any{
				"type": "base64", "media_type": image.MIMEType, "data": image.Base64Data,
			},
		})
	}
	return content
}

func neuroGeminiContent(message NeuroChatMessage) []map[string]any {
	content := make([]map[string]any, 0, 1+len(message.resolvedImages))
	if message.Content != "" {
		content = append(content, map[string]any{"type": "text", "text": message.Content})
	}
	for _, image := range message.resolvedImages {
		content = append(content, map[string]any{
			"type": "inline_data",
			"mime_type": image.MIMEType,
			"data": image.Base64Data,
		})
	}
	return content
}
