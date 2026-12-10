import test from "node:test";
import assert from "node:assert/strict";
import {
  cancelCandidate,
  claimNextCandidate,
  createScheduler,
  effectivePriority,
  enqueueCandidate,
  finishCandidate,
  heartbeatCandidate,
  queueMetrics,
  reapExpiredLeases,
  SchedulerError,
} from "./dist/merge-scheduler.js";

const config = (patch = {}) => ({
  maxConcurrent: 2,
  maxConcurrentPerRepository: 1,
  leaseDurationMs: 5000,
  ageingIntervalMs: 1000,
  maxAttempts: 3,
  maxJobs: 100,
  ...patch,
});

const candidate = (key, patch = {}) => ({
  key,
  repository: "Ivan-VHS/SAM",
  pullRequestNumber: 100,
  headSha: "a".repeat(40),
  baseSha: "b".repeat(40),
  priority: "normal",
  requestedAtMs: 1000,
  estimatedMinutes: 4,
  labels: [],
  ...patch,
});

const enqueue = (state, item) => enqueueCandidate(state, item, state.version);
const claim = (state, worker = "worker-1", time = 2000) =>
  claimNextCandidate(state, worker, time, state.version);

test("creates an empty queue with validated policy", () => {
  const state = createScheduler(config());
  assert.equal(state.version, 0);
  assert.equal(state.jobs.length, 0);
  assert.throws(
    () => createScheduler(config({ maxConcurrent: 0 })),
    (error) => error instanceof SchedulerError && error.code === "invalid_config",
  );
});

test("validates candidate ids, repository and full object ids", () => {
  const state = createScheduler(config());
  assert.throws(
    () => enqueue(state, candidate("x")),
    (error) => error instanceof SchedulerError && error.code === "invalid_candidate",
  );
  assert.throws(
    () => enqueue(state, candidate("job-01", { repository: "invalid" })),
    (error) => error instanceof SchedulerError && error.code === "invalid_candidate",
  );
  assert.throws(
    () => enqueue(state, candidate("job-01", { headSha: "abcdef0" })),
    (error) => error instanceof SchedulerError && error.code === "invalid_candidate",
  );
});

test("enqueues normalized labels and increments optimistic version", () => {
  const initial = createScheduler(config());
  const state = enqueue(initial, candidate("job-01", { labels: ["Priority", "priority", "Ready"] }));
  assert.equal(state.version, 1);
  assert.deepEqual(state.jobs[0].candidate.labels, ["priority", "ready"]);
  assert.equal(initial.jobs.length, 0);
});

test("rejects duplicate candidate idempotency key", () => {
  const state = enqueue(createScheduler(config()), candidate("job-01"));
  assert.throws(
    () => enqueue(state, candidate("job-01")),
    (error) => error instanceof SchedulerError && error.code === "duplicate_key",
  );
});

test("rejects stale queue version", () => {
  const state = createScheduler(config());
  assert.throws(
    () => enqueueCandidate(state, candidate("job-01"), 99),
    (error) => error instanceof SchedulerError && error.code === "version_conflict",
  );
});

test("queue capacity is bounded", () => {
  let state = createScheduler(config({ maxJobs: 1 }));
  state = enqueue(state, candidate("job-01"));
  assert.throws(
    () => enqueue(state, candidate("job-02")),
    (error) => error instanceof SchedulerError && error.code === "queue_full",
  );
});

test("critical priority wins over normal priority", () => {
  let state = createScheduler(config());
  state = enqueue(state, candidate("normal-01", { requestedAtMs: 1900 }));
  state = enqueue(state, candidate("critical-01", { priority: "critical", requestedAtMs: 1900 }));
  const result = claim(state);
  assert.equal(result.job.candidate.key, "critical-01");
  assert.equal(result.job.status, "running");
});

test("ageing raises low priority above recent normal work", () => {
  const low = {
    ...candidate("low-old", { priority: "low", requestedAtMs: 0 }),
    sequence: 1,
    status: "pending",
    attempts: 0,
    lease: null,
    lastError: null,
    completedAtMs: null,
  };
  const recent = {
    ...candidate("normal-new", { priority: "normal", requestedAtMs: 400000 }),
    sequence: 2,
    status: "pending",
    attempts: 0,
    lease: null,
    lastError: null,
    completedAtMs: null,
  };
  assert.ok(effectivePriority(low, 400000, 1000) >
            effectivePriority(recent, 400000, 1000));
});

test("per-repository concurrency is enforced", () => {
  let state = createScheduler(config({ maxConcurrent: 3, maxConcurrentPerRepository: 1 }));
  state = enqueue(state, candidate("repo-a-1", { repository: "owner/a" }));
  state = enqueue(state, candidate("repo-a-2", { repository: "owner/a", pullRequestNumber: 101 }));
  state = enqueue(state, candidate("repo-b-1", { repository: "owner/b" }));
  const first = claim(state, "worker-1");
  const second = claim(first.state, "worker-2");
  assert.equal(first.job.candidate.repository, "owner/a");
  assert.equal(second.job.candidate.repository, "owner/b");
});

test("global concurrency is enforced", () => {
  let state = createScheduler(config({ maxConcurrent: 1 }));
  state = enqueue(state, candidate("job-01"));
  state = enqueue(state, candidate("job-02", { repository: "owner/other" }));
  const first = claim(state);
  const second = claim(first.state, "worker-2");
  assert.ok(first.job);
  assert.equal(second.job, null);
});

test("claim issues a monotonic fencing token", () => {
  let state = createScheduler(config({ maxConcurrent: 2, maxConcurrentPerRepository: 2 }));
  state = enqueue(state, candidate("job-01"));
  state = enqueue(state, candidate("job-02", { pullRequestNumber: 101 }));
  const first = claim(state, "worker-1");
  const second = claim(first.state, "worker-2");
  assert.ok(second.job.lease.token > first.job.lease.token);
});

test("heartbeat extends only a live lease owned by the caller", () => {
  let state = enqueue(createScheduler(config()), candidate("job-01"));
  const claimed = claim(state);
  state = heartbeatCandidate(
    claimed.state, "job-01", "worker-1", claimed.job.lease.token,
    3000, claimed.state.version,
  );
  assert.equal(state.jobs[0].lease.expiresAtMs, 8000);
  assert.throws(
    () => heartbeatCandidate(state, "job-01", "other-worker", claimed.job.lease.token,
      4000, state.version),
    (error) => error instanceof SchedulerError && error.code === "fence_rejected",
  );
});

test("expired lease is requeued for another worker", () => {
  let state = enqueue(createScheduler(config()), candidate("job-01"));
  const claimed = claim(state);
  state = reapExpiredLeases(claimed.state, 7000, claimed.state.version);
  assert.equal(state.jobs[0].status, "pending");
  assert.equal(state.jobs[0].lease, null);
  const reclaimed = claim(state, "worker-2", 7001);
  assert.equal(reclaimed.job.lease.worker, "worker-2");
  assert.ok(reclaimed.job.lease.token > claimed.job.lease.token);
});

test("maximum attempts fail closed after repeated lease expiry", () => {
  let state = enqueue(createScheduler(config({ maxAttempts: 1 })), candidate("job-01"));
  const claimed = claim(state);
  state = reapExpiredLeases(claimed.state, 7000, claimed.state.version);
  assert.equal(state.jobs[0].status, "failed");
  assert.equal(state.jobs[0].completedAtMs, 7000);
});

test("failed worker result is retried until attempt budget is exhausted", () => {
  let state = enqueue(createScheduler(config({ maxAttempts: 2 })), candidate("job-01"));
  let claimed = claim(state);
  state = finishCandidate(
    claimed.state, "job-01", "worker-1", claimed.job.lease.token,
    2500, "failed", "transient test failure", claimed.state.version,
  );
  assert.equal(state.jobs[0].status, "pending");
  claimed = claim(state, "worker-2", 3000);
  state = finishCandidate(
    claimed.state, "job-01", "worker-2", claimed.job.lease.token,
    3500, "failed", "second attempt failed", claimed.state.version,
  );
  assert.equal(state.jobs[0].status, "failed");
});

test("successful completion releases lease and records completion time", () => {
  let state = enqueue(createScheduler(config()), candidate("job-01"));
  const claimed = claim(state);
  state = finishCandidate(
    claimed.state, "job-01", "worker-1", claimed.job.lease.token,
    2500, "completed", "all merge checks passed", claimed.state.version,
  );
  assert.equal(state.jobs[0].status, "completed");
  assert.equal(state.jobs[0].lease, null);
  assert.equal(state.jobs[0].completedAtMs, 2500);
});

test("blocked result is terminal", () => {
  let state = enqueue(createScheduler(config()), candidate("job-01"));
  const claimed = claim(state);
  state = finishCandidate(
    claimed.state, "job-01", "worker-1", claimed.job.lease.token,
    2500, "blocked", "required review is missing", claimed.state.version,
  );
  assert.equal(state.jobs[0].status, "blocked");
});

test("operator cancellation invalidates the lease", () => {
  let state = enqueue(createScheduler(config()), candidate("job-01"));
  const claimed = claim(state);
  state = cancelCandidate(claimed.state, "job-01", claimed.state.version);
  assert.equal(state.jobs[0].status, "cancelled");
  assert.equal(state.jobs[0].lease, null);
});

test("terminal candidates cannot be cancelled again", () => {
  let state = enqueue(createScheduler(config()), candidate("job-01"));
  const claimed = claim(state);
  state = cancelCandidate(claimed.state, "job-01", claimed.state.version);
  assert.throws(
    () => cancelCandidate(state, "job-01", state.version),
    (error) => error instanceof SchedulerError && error.code === "terminal",
  );
});

test("queue metrics describe current work and wait durations", () => {
  let state = createScheduler(config());
  state = enqueue(state, candidate("job-01", { repository: "owner/a", requestedAtMs: 1000 }));
  state = enqueue(state, candidate("job-02", { repository: "owner/b", requestedAtMs: 1500 }));
  const claimed = claim(state, "worker-1", 2000);
  state = finishCandidate(
    claimed.state, claimed.job.candidate.key, "worker-1", claimed.job.lease.token,
    3000, "completed", "done", claimed.state.version,
  );
  const metrics = queueMetrics(state, 5000);
  assert.equal(metrics.completed, 1);
  assert.equal(metrics.pending, 1);
  assert.equal(metrics.oldestPendingAgeMs, 3500);
  assert.equal(metrics.averageCompletedWaitMs, 2000);
  assert.equal(metrics.repositoriesWithPending, 1);
});

test("expired worker cannot finish a job", () => {
  let state = enqueue(createScheduler(config()), candidate("job-01"));
  const claimed = claim(state);
  assert.throws(
    () => finishCandidate(
      claimed.state, "job-01", "worker-1", claimed.job.lease.token,
      8000, "completed", "too late", claimed.state.version,
    ),
    (error) => error instanceof SchedulerError && error.code === "lease_expired",
  );
});

