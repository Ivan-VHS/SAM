import test from "node:test";
import assert from "node:assert/strict";
import { routeNeuroRequest } from "./dist/neuro-router.js";

const local = (patch = {}) => ({
  id: "local.rvoid", family: "local", adapter: "llama_cpp", modelId: "rvoid.base.v1",
  modalities: ["text", "code"],
  capabilities: ["chat", "reasoning", "coding", "tool_call", "streaming", "long_context"],
  maxContext: 32768, maxOutput: 8192, trust: "local", lifecycle: "bound", priority: 10,
  ...patch,
});

const request = (patch = {}) => ({
  id: "req-1", sessionId: "session-1", task: "coding", modalities: ["text", "code"],
  inputTokens: 1200, outputTokens: 1000, privacy: "local_only",
  requestedTools: ["run_tests"], artifactRefs: [], stream: true, deadlineMs: 30000,
  ...patch,
});

test("local-only request selects local bound provider", () => {
  const result = routeNeuroRequest([local()], request());
  assert.equal(result.decision, "admit");
  assert.equal(result.providerId, "local.rvoid");
  assert.equal(result.hostAdapterRequired, true);
});

test("local-only request refuses remote-only provider set", () => {
  const remote = local({
    id: "remote", family: "remote", adapter: "openai_compatible",
    trust: "verified_remote", capabilities: ["coding", "tool_call", "streaming"],
  });
  assert.equal(routeNeuroRequest([remote], request()).decision, "deny");
});

test("unbound and untrusted providers are never selected", () => {
  assert.equal(routeNeuroRequest([local({ lifecycle: "validated" })], request()).decision, "deny");
  const remote = local({
    family: "remote", adapter: "openai_compatible", trust: "untrusted_remote",
  });
  assert.equal(routeNeuroRequest([remote], request({ privacy: "remote_allowed" })).decision, "deny");
});

test("priority is stable and capability-aware", () => {
  const first = local({ id: "first", priority: 10 });
  const second = local({ id: "second", priority: 10 });
  assert.equal(routeNeuroRequest([first, second], request()).providerId, "first");
  assert.equal(routeNeuroRequest([local({ capabilities: ["chat"] }), second], request()).providerId, "second");
});

test("multimodal requests require an opaque artifact reference", () => {
  assert.equal(routeNeuroRequest([local()], request({ modalities: ["text", "image"] })).decision, "deny");
  assert.equal(routeNeuroRequest([local()], request({
    modalities: ["text", "image"], artifactRefs: ["asset:opaque-1"],
    task: "vision", requestedTools: [],
  })).decision, "deny");
  assert.equal(routeNeuroRequest([local()], request({
    artifactRefs: ["https://remote.example/payload"],
  })).decision, "deny");
  assert.equal(routeNeuroRequest([local()], request({
    artifactRefs: ["local://memory/../secret"],
  })).decision, "deny");
  assert.equal(routeNeuroRequest([local()], request({
    artifactRefs: ["asset:"],
  })).decision, "deny");
  assert.equal(routeNeuroRequest([local()], request({
    artifactRefs: ["local://"],
  })).decision, "deny");
});


test("remote Responses and Anthropic adapters are admitted by the shared registry", () => {
  const requestArgs = request({ privacy: "remote_allowed" });
  for (const adapter of ["openai_responses", "anthropic_api"]) {
    const provider = local({
      id: `remote.${adapter}`,
      family: "remote",
      adapter,
      trust: "verified_remote",
    });
    const result = routeNeuroRequest([provider], requestArgs);
    assert.equal(result.decision, "admit", `${adapter}: ${result.reason}`);
    assert.equal(result.adapter, adapter);
  }
});
