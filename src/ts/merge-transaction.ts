export type MergePhase =
  | "queued"
  | "preflight"
  | "building"
  | "ready"
  | "merging"
  | "merged"
  | "blocked"
  | "failed"
  | "cancelled";

export interface MergeCandidate {
  repository: string;
  pullRequestNumber: number;
  headSha: string;
  baseSha: string;
  sourceBranch: string;
  targetBranch: string;
}

export interface MergeLease {
  holder: string;
  fencingToken: number;
  acquiredAtMs: number;
  expiresAtMs: number;
}

export interface MergeEvent {
  sequence: number;
  version: number;
  phase: MergePhase;
  action: string;
  actor: string;
  atMs: number;
  evidence: string;
  fencingToken: number | null;
}

export interface MergeTransaction {
  transactionId: string;
  idempotencyKey: string;
  candidate: MergeCandidate;
  phase: MergePhase;
  version: number;
  nextFencingToken: number;
  lease: MergeLease | null;
  events: readonly MergeEvent[];
  failure: string | null;
}

export interface LeaseRequest {
  holder: string;
  nowMs: number;
  ttlMs: number;
  expectedVersion: number;
}

export interface TransitionRequest {
  target: MergePhase;
  actor: string;
  nowMs: number;
  expectedVersion: number;
  holder: string;
  fencingToken: number;
  evidence: string;
  observedHeadSha?: string;
  observedBaseSha?: string;
  checksPassed?: boolean;
}

export type MergeErrorCode =
  | "invalid_candidate"
  | "version_conflict"
  | "lease_held"
  | "lease_expired"
  | "lease_missing"
  | "fence_rejected"
  | "invalid_transition"
  | "stale_head"
  | "stale_base"
  | "checks_required"
  | "event_limit"
  | "terminal";

export class MergeTransactionError extends Error {
  readonly code: MergeErrorCode;

  constructor(code: MergeErrorCode, message: string) {
    super(message);
    this.name = "MergeTransactionError";
    this.code = code;
  }
}

const terminalPhases = new Set<MergePhase>(["merged", "blocked", "failed", "cancelled"]);
const allowedTransitions: Readonly<Record<MergePhase, readonly MergePhase[]>> = {
  queued: ["preflight", "cancelled"],
  preflight: ["building", "blocked", "failed", "cancelled"],
  building: ["ready", "failed", "cancelled"],
  ready: ["merging", "failed", "cancelled"],
  merging: ["merged", "failed", "cancelled"],
  merged: [],
  blocked: [],
  failed: [],
  cancelled: [],
};

const maxEvents = 512;
const minLeaseMs = 1_000;
const maxLeaseMs = 300_000;
const shaPattern = /^[0-9a-f]{40,64}$/i;

function requiredText(value: string, field: string, maxLength = 256): string {
  if (typeof value !== "string" || value.trim().length === 0 ||
      value.length > maxLength || /[\u0000-\u001f]/.test(value)) {
    throw new MergeTransactionError("invalid_candidate", field + " is empty or malformed");
  }
  return value.trim();
}

function validSha(value: string, field: string): string {
  const normalized = requiredText(value, field, 64).toLowerCase();
  if (!shaPattern.test(normalized)) {
    throw new MergeTransactionError("invalid_candidate", field + " must be a 40..64 digit SHA");
  }
  return normalized;
}

function validateCandidate(candidate: MergeCandidate): MergeCandidate {
  const repository = requiredText(candidate.repository, "repository", 200);
  if (!/^[^/\s]+\/[^/\s]+$/.test(repository)) {
    throw new MergeTransactionError("invalid_candidate", "repository must be owner/name");
  }
  if (!Number.isSafeInteger(candidate.pullRequestNumber) ||
      candidate.pullRequestNumber < 1) {
    throw new MergeTransactionError("invalid_candidate", "pull request number must be positive");
  }
  const sourceBranch = requiredText(candidate.sourceBranch, "sourceBranch", 240);
  const targetBranch = requiredText(candidate.targetBranch, "targetBranch", 240);
  if (sourceBranch === targetBranch) {
    throw new MergeTransactionError("invalid_candidate", "source and target branches must differ");
  }
  return {
    repository,
    pullRequestNumber: candidate.pullRequestNumber,
    headSha: validSha(candidate.headSha, "headSha"),
    baseSha: validSha(candidate.baseSha, "baseSha"),
    sourceBranch,
    targetBranch,
  };
}

function hashIdentity(value: string): string {
  let a = 0x811c9dc5;
  let b = 0x9e3779b9;
  for (let index = 0; index < value.length; index += 1) {
    const code = value.charCodeAt(index);
    a = Math.imul(a ^ code, 0x01000193) >>> 0;
    b = Math.imul(b ^ (code + index), 0x85ebca6b) >>> 0;
  }
  return a.toString(16).padStart(8, "0") + b.toString(16).padStart(8, "0");
}

function validNow(nowMs: number): void {
  if (!Number.isSafeInteger(nowMs) || nowMs < 0) {
    throw new MergeTransactionError("invalid_candidate", "nowMs must be a non-negative safe integer");
  }
}

function appendEvent(
  transaction: MergeTransaction,
  action: string,
  actor: string,
  nowMs: number,
  evidence: string,
  fencingToken: number | null,
  phase = transaction.phase,
): MergeTransaction {
  if (transaction.events.length >= maxEvents) {
    throw new MergeTransactionError("event_limit", "merge event journal is full");
  }
  const event: MergeEvent = {
    sequence: transaction.events.length + 1,
    version: transaction.version + 1,
    phase,
    action,
    actor,
    atMs: nowMs,
    evidence,
    fencingToken,
  };
  return {
    ...transaction,
    version: transaction.version + 1,
    events: [...transaction.events, event],
  };
}

export function createMergeTransaction(candidateInput: MergeCandidate): MergeTransaction {
  const candidate = validateCandidate(candidateInput);
  const identity = [
    candidate.repository,
    candidate.pullRequestNumber.toString(),
    candidate.headSha,
    candidate.baseSha,
    candidate.sourceBranch,
    candidate.targetBranch,
  ].join("|");
  const idempotencyKey = hashIdentity(identity);
  const transaction: MergeTransaction = {
    transactionId: "mq-" + idempotencyKey,
    idempotencyKey,
    candidate,
    phase: "queued",
    version: 0,
    nextFencingToken: 1,
    lease: null,
    events: [],
    failure: null,
  };
  return appendEvent(
    transaction,
    "created",
    "system",
    0,
    "candidate identity captured; repository has not been mutated",
    null,
  );
}

export function acquireMergeLease(
  transaction: MergeTransaction,
  request: LeaseRequest,
): MergeTransaction {
  validNow(request.nowMs);
  const holder = requiredText(request.holder, "lease holder", 128);
  if (!Number.isSafeInteger(request.expectedVersion) ||
      request.expectedVersion !== transaction.version) {
    throw new MergeTransactionError("version_conflict", "transaction version changed");
  }
  if (!Number.isSafeInteger(request.ttlMs) ||
      request.ttlMs < minLeaseMs || request.ttlMs > maxLeaseMs) {
    throw new MergeTransactionError(
      "invalid_candidate",
      "lease duration must be between 1 second and 5 minutes",
    );
  }
  if (terminalPhases.has(transaction.phase)) {
    throw new MergeTransactionError("terminal", "terminal transactions cannot acquire leases");
  }
  if (transaction.lease !== null && transaction.lease.expiresAtMs > request.nowMs) {
    throw new MergeTransactionError("lease_held", "another live lease owns this transaction");
  }
  const token = transaction.nextFencingToken;
  if (!Number.isSafeInteger(token) || token < 1 || token >= Number.MAX_SAFE_INTEGER) {
    throw new MergeTransactionError("fence_rejected", "fencing token space is exhausted");
  }
  const lease: MergeLease = {
    holder,
    fencingToken: token,
    acquiredAtMs: request.nowMs,
    expiresAtMs: request.nowMs + request.ttlMs,
  };
  const updated = appendEvent(
    { ...transaction, lease, nextFencingToken: token + 1 },
    "lease_acquired",
    holder,
    request.nowMs,
    "exclusive lease granted",
    token,
  );
  return updated;
}

export function renewMergeLease(
  transaction: MergeTransaction,
  request: LeaseRequest & { fencingToken: number },
): MergeTransaction {
  validNow(request.nowMs);
  const lease = transaction.lease;
  if (lease === null) {
    throw new MergeTransactionError("lease_missing", "transaction has no active lease");
  }
  if (lease.fencingToken !== request.fencingToken || lease.holder !== request.holder) {
    throw new MergeTransactionError("fence_rejected", "lease owner or fencing token does not match");
  }
  if (lease.expiresAtMs <= request.nowMs) {
    throw new MergeTransactionError("lease_expired", "expired lease cannot be renewed");
  }
  if (request.expectedVersion !== transaction.version) {
    throw new MergeTransactionError("version_conflict", "transaction version changed");
  }
  if (!Number.isSafeInteger(request.ttlMs) ||
      request.ttlMs < minLeaseMs || request.ttlMs > maxLeaseMs) {
    throw new MergeTransactionError("invalid_candidate", "lease duration is outside policy");
  }
  const renewed: MergeLease = { ...lease, expiresAtMs: request.nowMs + request.ttlMs };
  return appendEvent(
    { ...transaction, lease: renewed },
    "lease_renewed",
    request.holder,
    request.nowMs,
    "lease renewed before expiry",
    request.fencingToken,
  );
}

function assertLiveLease(transaction: MergeTransaction, request: TransitionRequest): void {
  const lease = transaction.lease;
  if (lease === null) {
    throw new MergeTransactionError("lease_missing", "transition requires an active lease");
  }
  if (lease.holder !== request.holder || lease.fencingToken !== request.fencingToken) {
    throw new MergeTransactionError("fence_rejected", "stale owner or fencing token");
  }
  if (lease.expiresAtMs <= request.nowMs) {
    throw new MergeTransactionError("lease_expired", "lease expired before transition");
  }
}

function validateTransitionEvidence(
  transaction: MergeTransaction,
  request: TransitionRequest,
): void {
  const needsChecks = request.target === "ready" || request.target === "merging" ||
    request.target === "merged";
  if (needsChecks && request.checksPassed !== true) {
    throw new MergeTransactionError("checks_required", "green checks are required for this transition");
  }
  if (request.target === "ready" || request.target === "merging" ||
      request.target === "merged") {
    if (request.observedHeadSha !== transaction.candidate.headSha) {
      throw new MergeTransactionError("stale_head", "pull request head SHA changed");
    }
    if (request.observedBaseSha !== transaction.candidate.baseSha) {
      throw new MergeTransactionError("stale_base", "target branch base SHA changed");
    }
  }
}

export function transitionMergeTransaction(
  transaction: MergeTransaction,
  request: TransitionRequest,
): MergeTransaction {
  validNow(request.nowMs);
  if (request.expectedVersion !== transaction.version) {
    throw new MergeTransactionError("version_conflict", "transaction version changed");
  }
  assertLiveLease(transaction, request);
  if (terminalPhases.has(transaction.phase)) {
    throw new MergeTransactionError("terminal", "transaction is already terminal");
  }
  if (!allowedTransitions[transaction.phase].includes(request.target)) {
    throw new MergeTransactionError(
      "invalid_transition",
      "transition " + transaction.phase + " -> " + request.target + " is not allowed",
    );
  }
  const actor = requiredText(request.actor, "actor", 128);
  const evidence = requiredText(request.evidence, "evidence", 2000);
  if (request.target === "blocked" || request.target === "failed") {
    const reason = evidence;
    const updated = appendEvent(
      { ...transaction, phase: request.target, lease: null, failure: reason },
      request.target,
      actor,
      request.nowMs,
      evidence,
      request.fencingToken,
      request.target,
    );
    return updated;
  }
  validateTransitionEvidence(transaction, request);
  const updated = appendEvent(
    { ...transaction, phase: request.target },
    "phase_transition",
    actor,
    request.nowMs,
    evidence,
    request.fencingToken,
    request.target,
  );
  if (request.target === "merged" || request.target === "cancelled") {
    return { ...updated, lease: null };
  }
  return updated;
}

export function cancelMergeTransaction(
  transaction: MergeTransaction,
  request: Omit<TransitionRequest, "target">,
): MergeTransaction {
  return transitionMergeTransaction(transaction, {
    ...request,
    target: "cancelled",
  });
}

/** A new head/base pair always creates a distinct idempotency identity. */
export function sameMergeCandidate(
  left: MergeCandidate,
  right: MergeCandidate,
): boolean {
  return left.repository === right.repository &&
    left.pullRequestNumber === right.pullRequestNumber &&
    left.headSha === right.headSha &&
    left.baseSha === right.baseSha &&
    left.sourceBranch === right.sourceBranch &&
    left.targetBranch === right.targetBranch;
}

