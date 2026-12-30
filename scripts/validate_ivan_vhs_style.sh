#!/usr/bin/env bash
set -euo pipefail

test -s IVAN_VHS_STYLE_MANIFESTO.md
test -s SYSTEM_CONTEXT.prompt
test -s CONTRIBUTING.md
test -s README.md
test -s .github/pull_request_template.md
test -s .github/copilot-instructions.md

grep -Fq '2027.Sovereign.Omega' IVAN_VHS_STYLE_MANIFESTO.md
grep -Fq 'IVAN_VHS_STYLE_MANIFESTO.md' README.md
grep -Fq 'SYSTEM_CONTEXT.prompt' README.md
grep -Fq 'IVAN_VHS_STYLE_MANIFESTO.md' CONTRIBUTING.md
grep -Fq 'SYSTEM_CONTEXT.prompt' CONTRIBUTING.md
grep -Fq 'Ivan-VHS / Infernal Systems review' .github/pull_request_template.md
grep -Fq 'IVAN_VHS_STYLE_MANIFESTO.md' .github/copilot-instructions.md

printf '%s\n' 'Ivan-VHS style contract: OK'
