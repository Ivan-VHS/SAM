SHELL := /usr/bin/env bash
.PHONY: test-all test-go test-rust gate fleet-dry

gate:
	bash scripts/fast_merge_queue.sh HEAD~1 HEAD

test-go:
	go test -v ./cmd/mq-orchestrator/...

test-rust:
	cargo test --manifest-path src/rust/Cargo.toml

fleet-dry:
	DRY_RUN=1 bash scripts/fleet_automerge.sh .github/federation-repos.json || true

test-all: gate test-go test-rust
