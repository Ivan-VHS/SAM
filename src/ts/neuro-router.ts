export type NeuroFamily = "local" | "remote";
export type NeuroPrivacy = "local_only" | "remote_allowed";
export type NeuroLifecycle = "contract_only" | "validated" | "bound" | "disabled";

export interface NeuroProvider {
  id: string;
  family: NeuroFamily;
  adapter: "ollama" | "llama_cpp" | "openai_compatible" | "openai_responses" | "anthropic_api" | "gemini_api" | "qwen_api";
  modelId: string;
  modalities: string[];
  capabilities: string[];
  maxContext: number;
  maxOutput: number;
  trust: "local" | "verified_remote" | "untrusted_remote";
  lifecycle: NeuroLifecycle;
  priority: number;
}

export interface NeuroRequest {
  id: string;
  sessionId: string;
  task: "chat" | "reasoning" | "coding" | "vision" | "audio" | "video" | "search" | "agent" | "embedding" | "reranking" | "summarization";
  modalities: string[];
  inputTokens: number;
  outputTokens: number;
  privacy: NeuroPrivacy;
  requestedTools: string[];
  artifactRefs: string[];
  stream: boolean;
  deadlineMs: number;
}

export interface NeuroRoutePlan {
  decision: "admit" | "deny";
  reason: string;
  providerId?: string;
  modelId?: string;
  adapter?: NeuroProvider["adapter"];
  hostAdapterRequired: boolean;
}

const modalities = new Set(["text", "image", "audio", "video", "document", "code"]);
const capabilities = new Set([
  "chat", "reasoning", "coding", "vision", "audio_input", "audio_output",
  "video", "web_search", "tool_call", "json_mode", "streaming",
  "long_context", "embeddings", "reranking",
]);
const tools = new Set([
  "web_search", "file_search", "read_project", "run_tests",
  "write_project", "image_generation", "audio_transcription",
]);
const taskCapability: Record<NeuroRequest["task"], string> = {
  chat: "chat", summarization: "chat", reasoning: "reasoning", coding: "coding",
  vision: "vision", audio: "audio_input", video: "video", search: "web_search",
  agent: "tool_call", embedding: "embeddings", reranking: "reranking",
};

function uniqueAllowed(values: string[], allowed: Set<string>, maximum: number): boolean {
  return values.length <= maximum && new Set(values).size === values.length &&
    values.every(value => value.length > 0 && allowed.has(value));
}

function adapterMatchesFamily(provider: NeuroProvider): boolean {
  if (provider.adapter === "ollama" || provider.adapter === "llama_cpp") return provider.family === "local";
  if (provider.adapter === "openai_compatible" || provider.adapter === "openai_responses" ||\n      provider.adapter === "anthropic_api" || provider.adapter === "gemini_api" ||
      provider.adapter === "qwen_api") return provider.family === "remote";
  return false;
}

function validOpaqueArtifactRef(ref: string): boolean {
  if (!ref || ref.length > 512 || /\s/.test(ref)) return false;
  const payload = ref.startsWith("asset:")
    ? ref.slice("asset:".length)
    : ref.startsWith("local://")
      ? ref.slice("local://".length)
      : "";
  if (!payload || payload.startsWith("/")) return false;
  return !payload.split("/").some(part => part === "..");
}

export function routeNeuroRequest(
  providers: readonly NeuroProvider[],
  request: NeuroRequest,
): NeuroRoutePlan {
  const deny = (reason: string): NeuroRoutePlan => ({
    decision: "deny", reason, hostAdapterRequired: false,
  });

  if (!request.id || request.id.length > 96 || !request.sessionId || request.sessionId.length > 96) return deny("request and session identifiers are required");
  if (!Object.hasOwn(taskCapability, request.task)) return deny("task is not registered");
  if (!request.modalities.length || !uniqueAllowed(request.modalities, modalities, 6)) return deny("invalid modalities");
  if (!Number.isSafeInteger(request.inputTokens) || request.inputTokens < 0 || request.inputTokens > 1_048_576 ||
      !Number.isSafeInteger(request.outputTokens) || request.outputTokens < 1 || request.outputTokens > 65_536 ||
      request.inputTokens + request.outputTokens > 1_048_576) return deny("token budget is outside the supported envelope");
  if (request.privacy !== "local_only" && request.privacy !== "remote_allowed") return deny("invalid privacy mode");
  if (!uniqueAllowed(request.requestedTools, tools, 32)) return deny("requested tools are invalid or duplicated");
  if (request.artifactRefs.length > 32 || new Set(request.artifactRefs).size !== request.artifactRefs.length ||
      request.artifactRefs.some(ref => !validOpaqueArtifactRef(ref))) return deny("artifact references must be opaque local or asset handles");
  if (request.modalities.some(modality => !["text", "code"].includes(modality)) && request.artifactRefs.length === 0) {
    return deny("non-text input requires an opaque artifact reference");
  }
  if (!Number.isSafeInteger(request.deadlineMs) || request.deadlineMs < 100 || request.deadlineMs > 600_000) {
    return deny("deadline must be in 100..600000 milliseconds");
  }
  if (providers.length === 0 || providers.length > 64) return deny("provider count must be in 1..64");

  const seen = new Set<string>();
  let selected: NeuroProvider | undefined;
  for (const provider of providers) {
    if (!provider.id || provider.id.length > 96 || !provider.modelId || provider.modelId.length > 128 ||
        !provider.adapter || seen.has(provider.id)) {
      return deny("provider identifiers must be complete, bounded and unique");
    }
    if (!provider.modalities.length || !uniqueAllowed(provider.modalities, modalities, 6) ||
        !provider.capabilities.length || !uniqueAllowed(provider.capabilities, capabilities, 14)) {
      return deny("provider modality or capability declaration is invalid");
    }
    if (!["contract_only", "validated", "bound", "disabled"].includes(provider.lifecycle)) {
      return deny("provider lifecycle state is invalid");
    }
    if (provider.family !== "local" && provider.family !== "remote") {
      return deny("provider family must be local or remote");
    }
    seen.add(provider.id);
    if (!Number.isSafeInteger(provider.priority) || provider.priority < 0 || provider.priority > 100 ||
        !Number.isSafeInteger(provider.maxContext) || provider.maxContext < 1 || provider.maxContext > 1_048_576 ||
        !Number.isSafeInteger(provider.maxOutput) || provider.maxOutput < 1 ||
        provider.maxOutput > 65_536 || provider.maxOutput > provider.maxContext) {
      return deny("provider limits or priority are invalid");
    }
    if (!adapterMatchesFamily(provider)) return deny("provider adapter and family do not match");
    if ((provider.family === "local" && provider.trust !== "local") ||
        (provider.family === "remote" && !["verified_remote", "untrusted_remote"].includes(provider.trust))) {
      return deny("provider trust state is invalid");
    }
    if (provider.lifecycle !== "bound" || !provider.capabilities.includes(taskCapability[request.task]) ||
        !provider.modalities.length || !uniqueAllowed(provider.modalities, modalities, 6) ||
        !request.modalities.every(modality => provider.modalities.includes(modality)) ||
        request.inputTokens + request.outputTokens > provider.maxContext ||
        request.outputTokens > provider.maxOutput ||
        (request.privacy === "local_only" && provider.family !== "local") ||
        (request.privacy === "remote_allowed" && provider.family === "remote" && provider.trust !== "verified_remote") ||
        (request.requestedTools.length > 0 && !provider.capabilities.includes("tool_call")) ||
        (request.stream && !provider.capabilities.includes("streaming")) ||
        (request.inputTokens > 32_768 && !provider.capabilities.includes("long_context"))) continue;

    if (!selected || provider.priority < selected.priority) selected = provider;
  }

  if (!selected) return deny("no bound provider satisfies task, modality, privacy and budget constraints");
  return {
    decision: "admit",
    reason: "route planned; host adapter required",
    providerId: selected.id,
    modelId: selected.modelId,
    adapter: selected.adapter,
    hostAdapterRequired: true,
  };
}
