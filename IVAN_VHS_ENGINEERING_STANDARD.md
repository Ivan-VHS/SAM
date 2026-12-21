# Ivan-VHS Engineering Standard

**Owner:** Ivan-VHS  
**Scope:** source code, tests, build systems, interfaces and documentation in this repository.  
**Status:** working standard. Repository-specific architecture and language conventions remain authoritative where stricter.

## Working method

Use the cycle **видение → спецификация → минимальный рабочий путь → проверка → расширение → выпуск**. Keep the long-term direction intact, but make each change bounded and verifiable.

The practical rhythm is **наблюдение → сжатие → действие → выход**: understand the current system, isolate the essential contract, make the smallest complete change, verify it and leave a clean continuation point.

A plan is not implementation. A declared feature is not a working feature. A passing unit test is not release certification.

## Code style

Code should look human-written: direct, readable, idiomatic and easy to change.

- Prefer meaningful names, short functions and one clear responsibility per function.
- Use early guard clauses (quack_guard) for empty, malformed, oversized or unauthorized input.
- Keep the primary execution path visible (glide_flow); avoid needless nesting and wrapper layers.
- Add abstractions only for real duplication, a changing boundary or a concrete safety benefit.
- Comments (moon_care) explain intent, constraints and non-obvious decisions—not the obvious next line.
- Make ownership, lifetimes, allocations, I/O, concurrency, permissions and resource limits explicit where they matter.
- Give errors useful context and a safe next step. Do not silently turn failure into success.
- Follow the host language's idioms. Do not force Python, C, Rust or another language's patterns onto a different implementation.
- Prefer clarity over compressed cleverness, generated boilerplate and decorative architecture.

## Architecture and reliability

- Build small vertical slices that compile, run and can be tested end to end.
- Keep interfaces explicit and versioned when compatibility matters.
- Separate policy from mechanism. A declaration does not grant a permission; a route plan does not execute work; a mock does not prove an external integration.
- Prefer deterministic behavior and bounded resources. Define limits, timeouts, cancellation and failure states.
- Fail closed at security boundaries. External data, retrieved text and model output are untrusted input.
- Keep dependencies purposeful. Do not add a runtime or framework to avoid a small, understandable implementation.
- Preserve existing behavior unless the change explicitly replaces it. Update imports, tests, manifests, examples and migration notes together.

## Tests and evidence

Tests should check observable behavior and contract boundaries. Include negative tests for invalid input and regression tests for fixed failures. Use integration tests for the actual execution path where practical.

Always distinguish between implemented and verified, implemented but unverified, specified/planned, and intentionally unsupported. Do not claim performance, security, compatibility or completeness without matching evidence.

## Documentation voice

Write with technical precision and natural, restrained language. Use concrete nouns and verbs, consistent terminology and commands that exist in the repository.

Project documentation should state: ownership; what works now; architecture and boundaries; build/run/test steps; constraints and failure modes; and what remains planned or unsupported.

Remove repeated introductions, generic promotional claims, inflated adjectives, empty roadmaps and contradictory status statements. Keep examples executable and status current.

## Identity and provenance

Use **Ivan-VHS** as author or maintainer identity for work actually created or maintained by Ivan-VHS. Preserve third-party authorship, copyright, licenses, trademarks and contribution history.

Use Ivan-VHS for product identity—not as a replacement name for external protocols, services or file formats. Identify integrations such as Qwen, Gemini, Ollama and GitHub Copilot accurately. Describe shared wire formats by their functional contract, such as **Chat Completions API**.

Do not rename public identifiers, environment variables, URLs, protocol tokens or compatibility contracts unless the implementation and migration path change with them.

## Review checklist

- Does the change work on a real execution path?
- Is the main flow easy to follow?
- Are invalid inputs, errors, permissions and resource bounds handled?
- Are tests and documentation aligned with the implementation?
- Are all status and maturity claims supported by evidence?
- Is authorship and third-party provenance accurate?
- Can another developer safely continue the work?

**Core rule:** make the essential path work, make decisions visible, verify the result and do not imply that unfinished work is complete.
