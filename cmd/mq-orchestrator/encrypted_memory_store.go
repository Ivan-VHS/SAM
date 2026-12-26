package main

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
)

const (
	encryptedMemoryMagic = "SAMMEM01"
	defaultMemoryPayloadBytes int64 = 16 << 20
)

var memoryObjectIDPattern = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$`)

// EncryptedMemoryStore is a local, host-keyed AES-256-GCM payload store.
// The encryption key must come from a trusted OS/host secret facility; this
// type deliberately does not persist or derive the key itself.
type EncryptedMemoryStore struct {
	root string
	aead cipher.AEAD
	maximumPayloadBytes int64
	mu sync.RWMutex
}

func NewEncryptedMemoryStore(root string, key []byte, maximumPayloadBytes int64) (*EncryptedMemoryStore, error) {
	if len(key) != 32 {
		return nil, errors.New("memory encryption key must contain exactly 32 bytes")
	}
	if strings.TrimSpace(root) == "" {
		return nil, errors.New("encrypted memory root is required")
	}
	if maximumPayloadBytes <= 0 || maximumPayloadBytes > 16<<20 {
		maximumPayloadBytes = defaultMemoryPayloadBytes
	}
	absolute, err := filepath.Abs(root)
	if err != nil {
		return nil, fmt.Errorf("resolve encrypted memory root: %w", err)
	}
	if err := os.MkdirAll(absolute, 0o700); err != nil {
		return nil, fmt.Errorf("create encrypted memory root: %w", err)
	}
	info, err := os.Lstat(absolute)
	if err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
		return nil, errors.New("encrypted memory root must be a real directory")
	}
	resolved, err := filepath.EvalSymlinks(absolute)
	if err != nil || filepath.Clean(resolved) != filepath.Clean(absolute) {
		return nil, errors.New("encrypted memory root must not resolve through symlinks")
	}
	if err := os.Chmod(absolute, 0o700); err != nil {
		return nil, fmt.Errorf("secure encrypted memory root permissions: %w", err)
	}
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, fmt.Errorf("initialize AES-256: %w", err)
	}
	aead, err := cipher.NewGCM(block)
	if err != nil {
		return nil, fmt.Errorf("initialize AES-GCM: %w", err)
	}
	return &EncryptedMemoryStore{
		root: absolute, aead: aead, maximumPayloadBytes: maximumPayloadBytes,
	}, nil
}

func (store *EncryptedMemoryStore) objectPath(id string) (string, error) {
	if store == nil || !memoryObjectIDPattern.MatchString(id) {
		return "", errors.New("memory object ID is invalid")
	}
	return filepath.Join(store.root, id+".mem"), nil
}

func memoryAAD(id string, digest []byte) []byte {
	aad := make([]byte, 0, len(encryptedMemoryMagic)+1+len(id)+len(digest))
	aad = append(aad, encryptedMemoryMagic...)
	aad = append(aad, 0)
	aad = append(aad, id...)
	aad = append(aad, digest...)
	return aad
}

func (store *EncryptedMemoryStore) Write(id string, plaintext []byte, replace bool) (string, error) {
	if store == nil || store.aead == nil {
		return "", errors.New("encrypted memory store is not configured")
	}
	if int64(len(plaintext)) > store.maximumPayloadBytes {
		return "", errors.New("memory payload exceeds the configured size limit")
	}
	target, err := store.objectPath(id)
	if err != nil {
		return "", err
	}
	digest := sha256.Sum256(plaintext)
	nonce := make([]byte, store.aead.NonceSize())
	if _, err := io.ReadFull(rand.Reader, nonce); err != nil {
		return "", fmt.Errorf("generate memory nonce: %w", err)
	}
	ciphertext := store.aead.Seal(nil, nonce, plaintext, memoryAAD(id, digest[:]))
	envelope := make([]byte, 0, len(encryptedMemoryMagic)+len(nonce)+len(digest)+len(ciphertext))
	envelope = append(envelope, encryptedMemoryMagic...)
	envelope = append(envelope, nonce...)
	envelope = append(envelope, digest[:]...)
	envelope = append(envelope, ciphertext...)

	store.mu.Lock()
	defer store.mu.Unlock()
	if info, statErr := os.Lstat(target); statErr == nil {
		if info.Mode()&os.ModeSymlink != 0 || !info.Mode().IsRegular() {
			return "", errors.New("memory object path is not a regular file")
		}
		if !replace {
			return "", errors.New("memory object already exists")
		}
	} else if !errors.Is(statErr, os.ErrNotExist) {
		return "", fmt.Errorf("inspect memory object: %w", statErr)
	}

	temporary, err := os.CreateTemp(store.root, ".memory-*.tmp")
	if err != nil {
		return "", fmt.Errorf("create temporary memory object: %w", err)
	}
	tempName := temporary.Name()
	defer os.Remove(tempName)
	if err := temporary.Chmod(0o600); err != nil {
		_ = temporary.Close()
		return "", fmt.Errorf("secure temporary memory object: %w", err)
	}
	if _, err := temporary.Write(envelope); err != nil {
		_ = temporary.Close()
		return "", fmt.Errorf("write encrypted memory object: %w", err)
	}
	if err := temporary.Sync(); err != nil {
		_ = temporary.Close()
		return "", fmt.Errorf("flush encrypted memory object: %w", err)
	}
	if err := temporary.Close(); err != nil {
		return "", fmt.Errorf("close encrypted memory object: %w", err)
	}
	if replace {
		if err := os.Rename(tempName, target); err != nil {
			return "", fmt.Errorf("atomically replace memory object: %w", err)
		}
	} else {
		// A hard-link publish is atomic and fails rather than overwriting a
		// concurrently-created object with the same ID.
		if err := os.Link(tempName, target); err != nil {
			return "", fmt.Errorf("publish memory object without overwrite: %w", err)
		}
	}
	if directory, err := os.Open(store.root); err == nil {
		_ = directory.Sync()
		_ = directory.Close()
	}
	return hex.EncodeToString(digest[:]), nil
}

func (store *EncryptedMemoryStore) Load(id, expectedDigest string) ([]byte, string, error) {
	if store == nil || store.aead == nil {
		return nil, "", errors.New("encrypted memory store is not configured")
	}
	target, err := store.objectPath(id)
	if err != nil {
		return nil, "", err
	}
	store.mu.RLock()
	defer store.mu.RUnlock()
	info, err := os.Lstat(target)
	if err != nil {
		return nil, "", fmt.Errorf("inspect encrypted memory object: %w", err)
	}
	if info.Mode()&os.ModeSymlink != 0 || !info.Mode().IsRegular() {
		return nil, "", errors.New("encrypted memory object must be a regular non-symlink file")
	}
	maximumEnvelope := int64(len(encryptedMemoryMagic)+store.aead.NonceSize()+sha256.Size+store.aead.Overhead()) + store.maximumPayloadBytes
	if info.Size() < int64(len(encryptedMemoryMagic)+store.aead.NonceSize()+sha256.Size+store.aead.Overhead()) ||
		info.Size() > maximumEnvelope {
		return nil, "", errors.New("encrypted memory envelope size is invalid")
	}
	file, err := os.Open(target)
	if err != nil {
		return nil, "", fmt.Errorf("open encrypted memory object: %w", err)
	}
	defer file.Close()
	envelope, err := io.ReadAll(io.LimitReader(file, maximumEnvelope+1))
	if err != nil {
		return nil, "", fmt.Errorf("read encrypted memory object: %w", err)
	}
	if int64(len(envelope)) != info.Size() || !strings.HasPrefix(string(envelope[:len(encryptedMemoryMagic)]), encryptedMemoryMagic) {
		return nil, "", errors.New("encrypted memory envelope header is invalid")
	}
	cursor := len(encryptedMemoryMagic)
	nonce := envelope[cursor : cursor+store.aead.NonceSize()]
	cursor += store.aead.NonceSize()
	digestBytes := envelope[cursor : cursor+sha256.Size]
	cursor += sha256.Size
	digest := hex.EncodeToString(digestBytes)
	if expectedDigest != "" && !strings.EqualFold(expectedDigest, digest) {
		return nil, "", errors.New("encrypted memory digest does not match the ledger")
	}
	plaintext, err := store.aead.Open(nil, nonce, envelope[cursor:], memoryAAD(id, digestBytes))
	if err != nil {
		return nil, "", errors.New("encrypted memory authentication failed")
	}
	actual := sha256.Sum256(plaintext)
	if !strings.EqualFold(hex.EncodeToString(actual[:]), digest) {
		return nil, "", errors.New("decrypted memory payload digest is invalid")
	}
	return plaintext, digest, nil
}

// Delete removes the encrypted object. It does not claim physical secure
// erasure from SSD snapshots, filesystem journals or backups.
func (store *EncryptedMemoryStore) Delete(id string) error {
	if store == nil {
		return errors.New("encrypted memory store is not configured")
	}
	target, err := store.objectPath(id)
	if err != nil {
		return err
	}
	store.mu.Lock()
	defer store.mu.Unlock()
	info, err := os.Lstat(target)
	if errors.Is(err, os.ErrNotExist) {
		return nil
	}
	if err != nil {
		return fmt.Errorf("inspect memory object before deletion: %w", err)
	}
	if info.Mode()&os.ModeSymlink != 0 || !info.Mode().IsRegular() {
		return errors.New("refusing to delete a linked or non-regular memory object")
	}
	if err := os.Remove(target); err != nil {
		return fmt.Errorf("delete encrypted memory object: %w", err)
	}
	if directory, err := os.Open(store.root); err == nil {
		_ = directory.Sync()
		_ = directory.Close()
	}
	return nil
}
