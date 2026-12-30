SHELL := /usr/bin/env bash

.PHONY: sam-app test-control-center samctl sam-verify sam-audit fleet-list fleet-dry fleet-request fleet-audit test-ecosystem-audit test-neuro-native test-neuro-contracts test-kontexa-cognition test-all test-go test-rust test-ts test-csharp test-kotlin test-swift test-php test-sql test-bash test-lua test-zig test-haskell test-erlang test-malbolge test-reaper

sam-app:
	python control-center/server.py

test-control-center:
	python -m py_compile control-center/server.py control-center/test_server.py
	python -m unittest discover -s control-center -p 'test_server.py' -v
	node --check control-center/live-app.js
	python control-center/validate.py

samctl:
	python -m sam --help

sam-workbench:
	python tools/sam-workbench.py --help

test-workbench:
	python -m py_compile tools/sam_workbench/*.py tools/sam-workbench.py
	python -m unittest discover -s tests -p 'test_sam_workbench.py' -v

sam-verify:
	python -m sam verify --repo .

sam-audit:
	python -m sam audit --repo .

fleet-list:
	python -m sam fleet-list

fleet-dry:
	python -m sam fleet-dry-run

fleet-request:
	python tools/samctl.py fleet request --confirm

fleet-audit:
	python -m sam fleet-audit

test-ecosystem-audit:
	python -m unittest discover -s tests -p 'test_ecosystem_audit.py' -v

test-portfolio-fabric:
	python tools/portfolio_fabric.py --format text
	python -m unittest discover -s tests -p 'test_portfolio_fabric.py' -v

test-neuro-native:
	bash scripts/test_neuro_native.sh

test-neuro-contracts:
	python scripts/validate_neuro_contracts.py

test-kontexa-cognition:
	PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v

test-go:
	cd cmd/mq-orchestrator && go test ./...

test-rust:
	cargo test --manifest-path src/rust/Cargo.toml

test-ts:
	cd src/ts && npm install --no-audit --no-fund && npm test

test-csharp:
	dotnet run --project src/csharp/Sam.Policy.csproj --configuration Release

test-kotlin:
	cd src/kotlin && gradle --no-daemon run

test-swift:
	swiftc -parse-as-library -D SAM_CONTRACT_TESTS src/swift/RiskAndPolicyEvaluator.swift -o /tmp/sam-swift-contracts
	/tmp/sam-swift-contracts

test-php:
	php -l src/php/WebhookArbiter.php
	php src/php/contract_test.php

test-sql:
	psql "$$SAM_DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/merge_queue_schema.sql
	psql "$$SAM_DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/merge_queue_schema_test.sql
	psql "$$SAM_DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/neuro_memory_schema.sql
	psql "$$SAM_DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/neuro_memory_schema_test.sql

test-bash:
	for script in scripts/fleet_automerge.sh scripts/fast_merge_queue.sh scripts/test_fleet_automerge.sh scripts/validate_malbolge.sh; do bash -n "$$script"; done
	bash scripts/test_fleet_automerge.sh

test-lua:
	lua lua/queue_rate_limiter_test.lua

test-zig:
	zig test src/zig/ring_slot_scheduler.zig

test-haskell:
	runghc -isrc/haskell src/haskell/Main.hs

test-erlang:
	mkdir -p /tmp/sam-erlang
	erlc -o /tmp/sam-erlang src/erlang/merge_slot_worker.erl src/erlang/merge_slot_worker_tests.erl
	erl -noshell -pa /tmp/sam-erlang -eval 'eunit:test(merge_slot_worker_tests, [verbose]), halt().'

test-malbolge:
	bash scripts/validate_malbolge.sh

test-reaper-workbench:
	python -m reaper --check workbench/idea_matrix.rpr
	python -m reaper --check workbench/git_worktree.rpr
	python -m reaper --check tests/workbench_idea_matrix.rpr
	python -m reaper --check tests/workbench_git_worktree.rpr
	python -m reaper tests/workbench_idea_matrix.rpr
	python -m reaper tests/workbench_git_worktree.rpr

test-reaper:
	python -m reaper --check policy/merge_queue_policy.rpr
	python -m reaper --check dashboard/experience_shell.rpr
	python -m reaper --check tests/dashboard_experience_shell.rpr
	python -m reaper --check dashboard/github_studio_pro.rpr
	python -m reaper --check dashboard/capability_forge_6448.rpr
	python -m reaper --check tests/capability_forge_6448.rpr
	python -m reaper --check tests/github_studio_pro.rpr
	python -m reaper tests/dashboard_experience_shell.rpr
	python -m reaper tests/github_studio_pro.rpr
	python -m reaper tests/capability_forge_6448.rpr
	python -m reaper --check neuro/reaper/examples/pytyliki_neural_metrics.rpr
	python -m reaper neuro/reaper/examples/pytyliki_neural_metrics.rpr
	python -m reaper --check neuro/reaper/examples/neuroc_smoke.rpr
	python -m reaper neuro/reaper/examples/neuroc_smoke.rpr
	python -m reaper --check reaper_ecosystem/github_studio_pro_v1.rpr
	python -m reaper --check tests/github_studio_pro_smoke_v1.rpr
	python -m reaper tests/github_studio_pro_smoke_v1.rpr

test-all: sam-verify test-ecosystem-audit test-neuro-native test-neuro-contracts test-kontexa-cognition test-go test-rust test-ts test-csharp test-kotlin test-swift test-php test-sql test-bash test-lua test-zig test-haskell test-erlang test-malbolge test-reaper

test-github-studio:
	node --test github-studio/core.test.mjs
	node github-studio/validate-capabilities.mjs
