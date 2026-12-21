export type QueuePriority = "critical" | "high" | "normal" | "low";
export type QueueJobStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed"
  | "blocked"
  | "cancelled";

export interface QueueCandidate {
  key: string;
  repository: string;
  pullRequestNumber: number;
  headSha: string;
  baseSha: string;
  priority: QueuePriority;
  requestedAtMs: number;
  estimatedMinutes: number;
  labels: readonly string[];
}

export interface QueueLease {
  worker: string;
  token: number;
  acquiredAtMs: number;
  expiresAtMs: number;
  heartbeatAtMs: number;
}

export interface QueueJob {
  candidate: QueueCandidate;
  sequence: number;
  status: QueueJobStatus;
  attempts: number;
  lease: QueueLease | null;
  lastError: string | null;
  completedAtMs: number | null;
}

export interface SchedulerConfig {
  maxConcurrent: number;
  maxConcurrentPerRepository: number;
  leaseDurationMs: number;
  ageingIntervalMs: number;
  maxAttempts: number;
  maxJobs: number;
}

export interface SchedulerState {
  config: SchedulerConfig;
  version: number;
  nextSequence: number;
  nextFencingToken: number;
  jobs: readonly QueueJob[];
}

export interface ClaimResult {
  state: SchedulerState;
  job: QueueJob | null;
}

export interface QueueMetrics {
  pending: number;
  running: number;
  completed: number;
  failed: number;
  blocked: number;
  cancelled: number;
  oldestPendingAgeMs: number;
  averageCompletedWaitMs: number;
  repositoriesWithPending: number;
}

export type SchedulerErrorCode =
  | "invalid_config"
  | "invalid_candidate"
  | "duplicate_key"
  | "queue_full"
  | "version_conflict"
  | "lease_missing"
  | "lease_expired"
  | "fence_rejected"
  | "invalid_transition"
  | "attempt_limit"
  | "terminal";

export class SchedulerError extends Error {
  readonly code: SchedulerErrorCode;

  constructor(code: SchedulerErrorCode, message: string) {
    super(message);
    this.name = "SchedulerError";
    this.code = code;
  }
}

const priorityRank: Readonly<Record<QueuePriority, number>> = {
  critical: 400,
  high: 300,
  normal: 200,
  low: 100,
};

const terminal = new Set<QueueJobStatus>(["completed", "failed", "blocked", "cancelled"]);
const shaPattern = /^[0-9a-f]{40,64}$/i;

function validateNow(nowMs: number): void {
  if (!Number.isSafeInteger(nowMs) || nowMs < 0) {
    throw new SchedulerError("invalid_candidate", "timestamp must be a non-negative safe integer");
  }
}

function safeText(value: string, name: string, limit = 240): string {
  if (typeof value !== "string" || value.trim().length === 0 ||
      value.length > limit || /[\u0000-\u001f]/.test(value)) {
    throw new SchedulerError("invalid_candidate", name + " is empty or malformed");
  }
  return value.trim();
}

function validateConfig(config: SchedulerConfig): SchedulerConfig {
  const integerBounds: ReadonlyArray<[keyof SchedulerConfig, number, number]> = [
    ["maxConcurrent", 1, 128],
    ["maxConcurrentPerRepository", 1, 64],
    ["leaseDurationMs", 1_000, 3_600_000],
    ["ageingIntervalMs", 1_000, 86_400_000],
    ["maxAttempts", 1, 100],
    ["maxJobs", 1, 100_000],
  ];
  for (const [field, minimum, maximum] of integerBounds) {
    const value = config[field];
    if (!Number.isSafeInteger(value) || value < minimum || value > maximum) {
      throw new SchedulerError(
        "invalid_config",
        field + " must be an integer in [" + minimum + ", " + maximum + "]",
      );
    }
  }
  return { ...config };
}

function validateCandidate(candidate: QueueCandidate): QueueCandidate {
  const repository = safeText(candidate.repository, "repository", 200);
  if (!/^[^/\s]+\/[^/\s]+$/.test(repository)) {
    throw new SchedulerError("invalid_candidate", "repository must be owner/name");
  }
  if (!Number.isSafeInteger(candidate.pullRequestNumber) ||
      candidate.pullRequestNumber < 1) {
    throw new SchedulerError("invalid_candidate", "pull request number must be positive");
  }
  if (!shaPattern.test(candidate.headSha) || !shaPattern.test(candidate.baseSha)) {
    throw new SchedulerError("invalid_candidate", "head and base must be full Git SHAs");
  }
  if (!(candidate.priority in priorityRank)) {
    throw new SchedulerError("invalid_candidate", "unknown queue priority");
  }
  validateNow(candidate.requestedAtMs);
  if (!Number.isFinite(candidate.estimatedMinutes) ||
      candidate.estimatedMinutes <= 0 || candidate.estimatedMinutes > 24 * 60) {
    throw new SchedulerError("invalid_candidate", "estimated duration is outside policy");
  }
  const labels = candidate.labels.map(item => safeText(item, "label", 64).toLowerCase());
  return {
    ...candidate,
    repository,
    headSha: candidate.headSha.toLowerCase(),
    baseSha: candidate.baseSha.toLowerCase(),
    labels: [...new Set(labels)].sort(),
  };
}

function jobIndex(state: SchedulerState, key: string): number {
  return state.jobs.findIndex(job => job.candidate.key === key);
}

function cloneState(state: SchedulerState, patch: Partial<SchedulerState>): SchedulerState {
  return { ...state, ...patch, version: state.version + 1 };
}

export function createScheduler(config: SchedulerConfig): SchedulerState {
  const validated = validateConfig(config);
  return {
    config: validated,
    version: 0,
    nextSequence: 1,
    nextFencingToken: 1,
    jobs: [],
  };
}

export function enqueueCandidate(
  state: SchedulerState,
  candidateInput: QueueCandidate,
  expectedVersion: number,
): SchedulerState {
  if (expectedVersion !== state.version) {
    throw new SchedulerError("version_conflict", "scheduler version changed");
  }
  const candidate = validateCandidate(candidateInput);
  if (jobIndex(state, candidate.key) >= 0) {
    throw new SchedulerError("duplicate_key", "candidate key is already present");
  }
  if (state.jobs.length >= state.config.maxJobs) {
    throw new SchedulerError("queue_full", "scheduler job limit has been reached");
  }
  const job: QueueJob = {
    candidate,
    sequence: state.nextSequence,
    status: "pending",
    attempts: 0,
    lease: null,
    lastError: null,
    completedAtMs: null,
  };
  return cloneState(state, {
    nextSequence: state.nextSequence + 1,
    jobs: [...state.jobs, job],
  });
}

export function effectivePriority(job: QueueJob, nowMs: number, ageingIntervalMs: number): number {
  const age = Math.max(0, nowMs - job.candidate.requestedAtMs);
  const ageing = Math.floor(age / ageingIntervalMs);
  return priorityRank[job.candidate.priority] + Math.min(ageing, 1_000);
}

function liveRunning(job: QueueJob, nowMs: number): boolean {
  return job.status === "running" && job.lease !== null &&
    job.lease.expiresAtMs > nowMs;
}

export function claimNextCandidate(
  state: SchedulerState,
  workerInput: string,
  nowMs: number,
  expectedVersion: number,
): ClaimResult {
  validateNow(nowMs);
  const worker = safeText(workerInput, "worker", 128);
  if (expectedVersion !== state.version) {
    throw new SchedulerError("version_conflict", "scheduler version changed");
  }
  const live = state.jobs.filter(job => liveRunning(job, nowMs));
  if (live.length >= state.config.maxConcurrent) {
    return { state, job: null };
  }

  const runningByRepository = new Map<string, number>();
  for (const job of live) {
    const repository = job.candidate.repository;
    runningByRepository.set(repository, (runningByRepository.get(repository) ?? 0) + 1);
  }
  const eligible = state.jobs
    .filter(job => job.status === "pending" && job.attempts < state.config.maxAttempts)
    .filter(job => (runningByRepository.get(job.candidate.repository) ?? 0) <
      state.config.maxConcurrentPerRepository)
    .sort((left, right) => {
      const priorityDelta = effectivePriority(right, nowMs, state.config.ageingIntervalMs) -
        effectivePriority(left, nowMs, state.config.ageingIntervalMs);
      return priorityDelta || left.sequence - right.sequence;
    });
  const selected = eligible[0];
  if (selected === undefined) return { state, job: null };

  const token = state.nextFencingToken;
  if (!Number.isSafeInteger(token) || token < 1 || token >= Number.MAX_SAFE_INTEGER) {
    throw new SchedulerError("fence_rejected", "fencing token space is exhausted");
  }
  const lease: QueueLease = {
    worker,
    token,
    acquiredAtMs: nowMs,
    heartbeatAtMs: nowMs,
    expiresAtMs: nowMs + state.config.leaseDurationMs,
  };
  const job: QueueJob = {
    ...selected,
    status: "running",
    attempts: selected.attempts + 1,
    lease,
  };
  const jobs = state.jobs.map(item => item.candidate.key === selected.candidate.key ? job : item);
  return {
    state: cloneState(state, { jobs, nextFencingToken: token + 1 }),
    job,
  };
}

function requireLease(
  job: QueueJob,
  worker: string,
  token: number,
  nowMs: number,
): QueueLease {
  const lease = job.lease;
  if (job.status !== "running" || lease === null) {
    throw new SchedulerError("lease_missing", "job has no active lease");
  }
  if (lease.worker !== worker || lease.token !== token) {
    throw new SchedulerError("fence_rejected", "lease worker or fencing token does not match");
  }
  if (lease.expiresAtMs <= nowMs) {
    throw new SchedulerError("lease_expired", "job lease has expired");
  }
  return lease;
}

export function heartbeatCandidate(
  state: SchedulerState,
  key: string,
  workerInput: string,
  token: number,
  nowMs: number,
  expectedVersion: number,
): SchedulerState {
  validateNow(nowMs);
  if (expectedVersion !== state.version) {
    throw new SchedulerError("version_conflict", "scheduler version changed");
  }
  const worker = safeText(workerInput, "worker", 128);
  const index = jobIndex(state, key);
  if (index < 0) throw new SchedulerError("lease_missing", "job was not found");
  const current = state.jobs[index];
  const lease = requireLease(current, worker, token, nowMs);
  if (nowMs < lease.heartbeatAtMs) {
    throw new SchedulerError("invalid_transition", "heartbeat timestamp moved backwards");
  }
  const renewed: QueueLease = {
    ...lease,
    heartbeatAtMs: nowMs,
    expiresAtMs: nowMs + state.config.leaseDurationMs,
  };
  const jobs = state.jobs.map((job, item) => item === index ? { ...job, lease: renewed } : job);
  return cloneState(state, { jobs });
}

export function finishCandidate(
  state: SchedulerState,
  key: string,
  workerInput: string,
  token: number,
  nowMs: number,
  outcome: "completed" | "failed" | "blocked",
  detail: string,
  expectedVersion: number,
): SchedulerState {
  validateNow(nowMs);
  if (expectedVersion !== state.version) {
    throw new SchedulerError("version_conflict", "scheduler version changed");
  }
  const worker = safeText(workerInput, "worker", 128);
  const reason = safeText(detail, "detail", 2_000);
  const index = jobIndex(state, key);
  if (index < 0) throw new SchedulerError("lease_missing", "job was not found");
  const current = state.jobs[index];
  requireLease(current, worker, token, nowMs);
  if (outcome === "failed" && current.attempts < state.config.maxAttempts) {
    const retry: QueueJob = {
      ...current,
      status: "pending",
      lease: null,
      lastError: reason,
    };
    const jobs = state.jobs.map((job, item) => item === index ? retry : job);
    return cloneState(state, { jobs });
  }
  const completed: QueueJob = {
    ...current,
    status: outcome,
    lease: null,
    lastError: outcome === "completed" ? null : reason,
    completedAtMs: nowMs,
  };
  const jobs = state.jobs.map((job, item) => item === index ? completed : job);
  return cloneState(state, { jobs });
}

export function cancelCandidate(
  state: SchedulerState,
  key: string,
  expectedVersion: number,
): SchedulerState {
  if (expectedVersion !== state.version) {
    throw new SchedulerError("version_conflict", "scheduler version changed");
  }
  const index = jobIndex(state, key);
  if (index < 0) throw new SchedulerError("invalid_candidate", "candidate was not found");
  const current = state.jobs[index];
  if (terminal.has(current.status)) {
    throw new SchedulerError("terminal", "terminal candidate cannot be cancelled");
  }
  const cancelled: QueueJob = {
    ...current,
    status: "cancelled",
    lease: null,
    completedAtMs: null,
  };
  const jobs = state.jobs.map((job, item) => item === index ? cancelled : job);
  return cloneState(state, { jobs });
}

export function reapExpiredLeases(
  state: SchedulerState,
  nowMs: number,
  expectedVersion: number,
): SchedulerState {
  validateNow(nowMs);
  if (expectedVersion !== state.version) {
    throw new SchedulerError("version_conflict", "scheduler version changed");
  }
  let changed = false;
  const jobs = state.jobs.map(job => {
    if (job.status !== "running" || job.lease === null ||
        job.lease.expiresAtMs > nowMs) return job;
    changed = true;
    if (job.attempts >= state.config.maxAttempts) {
      return {
        ...job,
        status: "failed" as const,
        lease: null,
        lastError: "worker lease expired after the maximum attempt count",
        completedAtMs: nowMs,
      };
    }
    return {
      ...job,
      status: "pending" as const,
      lease: null,
      lastError: "worker lease expired; job returned to the queue",
    };
  });
  return changed ? cloneState(state, { jobs }) : state;
}

export function queueMetrics(state: SchedulerState, nowMs: number): QueueMetrics {
  validateNow(nowMs);
  const counts = {
    pending: 0,
    running: 0,
    completed: 0,
    failed: 0,
    blocked: 0,
    cancelled: 0,
  };
  const waiting: number[] = [];
  const waitingRepositories = new Set<string>();
  const completedWaits: number[] = [];
  for (const job of state.jobs) {
    counts[job.status] += 1;
    if (job.status === "pending") {
      waiting.push(Math.max(0, nowMs - job.candidate.requestedAtMs));
      waitingRepositories.add(job.candidate.repository);
    }
    if (job.status === "completed" && job.completedAtMs !== null) {
      completedWaits.push(Math.max(0, job.completedAtMs - job.candidate.requestedAtMs));
    }
  }
  const average = completedWaits.length === 0
    ? 0
    : completedWaits.reduce((sum, value) => sum + value, 0) / completedWaits.length;
  return {
    ...counts,
    oldestPendingAgeMs: waiting.length === 0 ? 0 : Math.max(...waiting),
    averageCompletedWaitMs: average,
    repositoriesWithPending: waitingRepositories.size,
  };
}

