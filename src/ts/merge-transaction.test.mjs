import test from "node:test";
import assert from "node:assert/strict";
import {
  acquireMergeLease,
  cancelMergeTransaction,
  createMergeTransaction,
  MergeTransactionError,
  renewMergeLease,
  sameMergeCandidate,
  transitionMergeTransaction,
} from "./dist/merge-transaction.js";

const candidate = (patch = {}) => ({
  repository: "Ivan-VHS/SAM",
  pullRequestNumber: 42,
  headSha: "a".repeat(40),
  baseSha: "b".repeat(40),
  sourceBranch: "feature/queue-gate",
  targetBranch: "main",
  ...patch,
});

const lease = (transaction, holder = "worker-1", nowMs = 1000, ttlMs = 5000) =>
  acquireMergeLease(transaction, {
    holder,
    nowMs,
    ttlMs,
    expectedVersion: transaction.version,
  });

const step = (transaction, target, token, patch = {}) =>
  transitionMergeTransaction(transaction, {
    target,
    actor: "worker-1",
    nowMs: 2000,
    expectedVersion: transaction.version,
    holder: "worker-1",
    fencingToken: token,
    evidence: "contract test evidence",
    ...patch,
  });

test("creates a stable idempotency identity for the exact candidate", () => {
  const first = createMergeTransaction(candidate());
  const second = createMergeTransaction(candidate());
  const changedHead = createMergeTransaction(candidate({ headSha: "c".repeat(40) }));
  assert.equal(first.idempotencyKey, second.idempotencyKey);
  assert.notEqual(first.idempotencyKey, changedHead.idempotencyKey);
  assert.equal(first.phase, "queued");
  assert.equal(first.events[0].action, "created");
});

test("rejects invalid candidate repository and SHA", () => {
  assert.throws(
    () => createMergeTransaction(candidate({ repository: "not-a-repository" })),
    (error) => error instanceof MergeTransactionError && error.code === "invalid_candidate",
  );
  assert.throws(
    () => createMergeTransaction(candidate({ headSha: "not-a-sha" })),
    (error) => error instanceof MergeTransactionError && error.code === "invalid_candidate",
  );
});

test("rejects stale transaction versions", () => {
  const tx = createMergeTransaction(candidate());
  assert.throws(
    () => acquireMergeLease(tx, {
      holder: "worker-1", nowMs: 1000, ttlMs: 2000, expectedVersion: 0,
    }),
    (error) => error instanceof MergeTransactionError && error.code === "version_conflict",
  );
});

test("permits only one active lease holder", () => {
  const tx = lease(createMergeTransaction(candidate()));
  assert.throws(
    () => lease(tx, "worker-2", 1500),
    (error) => error instanceof MergeTransactionError && error.code === "lease_held",
  );
});

test("expired leases can be replaced with a higher fencing token", () => {
  const first = lease(createMergeTransaction(candidate()), "worker-1", 1000, 1000);
  const firstToken = first.lease.fencingToken;
  const second = lease(first, "worker-2", 2000, 5000);
  assert.equal(second.lease.holder, "worker-2");
  assert.ok(second.lease.fencingToken > firstToken);
});

test("rejects leases outside the bounded duration policy", () => {
  const tx = createMergeTransaction(candidate());
  assert.throws(
    () => lease(tx, "worker-1", 1000, 999),
    (error) => error instanceof MergeTransactionError && error.code === "invalid_candidate",
  );
  assert.throws(
    () => lease(tx, "worker-1", 1000, 300001),
    (error) => error instanceof MergeTransactionError && error.code === "invalid_candidate",
  );
});

test("lease renewal requires the current holder and fence", () => {
  const tx = lease(createMergeTransaction(candidate()));
  assert.throws(
    () => renewMergeLease(tx, {
      holder: "worker-2",
      fencingToken: tx.lease.fencingToken,
      nowMs: 2000,
      ttlMs: 3000,
      expectedVersion: tx.version,
    }),
    (error) => error instanceof MergeTransactionError && error.code === "fence_rejected",
  );
  const renewed = renewMergeLease(tx, {
    holder: "worker-1",
    fencingToken: tx.lease.fencingToken,
    nowMs: 2000,
    ttlMs: 3000,
    expectedVersion: tx.version,
  });
  assert.equal(renewed.lease.expiresAtMs, 5000);
});

test("expired lease cannot perform a phase transition", () => {
  const tx = lease(createMergeTransaction(candidate()), "worker-1", 1000, 1000);
  assert.throws(
    () => step(tx, "preflight", tx.lease.fencingToken, { nowMs: 2000 }),
    (error) => error instanceof MergeTransactionError && error.code === "lease_expired",
  );
});

test("phase machine refuses to skip required steps", () => {
  const tx = lease(createMergeTransaction(candidate()));
  assert.throws(
    () => step(tx, "ready", tx.lease.fencingToken, {
      checksPassed: true,
      observedHeadSha: candidate().headSha,
      observedBaseSha: candidate().baseSha,
    }),
    (error) => error instanceof MergeTransactionError && error.code === "invalid_transition",
  );
});

test("stale fencing token cannot mutate after lease takeover", () => {
  const original = lease(createMergeTransaction(candidate()), "worker-1", 1000, 1000);
  const takeover = lease(original, "worker-2", 2000, 5000);
  assert.throws(
    () => transitionMergeTransaction(takeover, {
      target: "preflight",
      actor: "worker-1",
      nowMs: 2100,
      expectedVersion: takeover.version,
      holder: "worker-1",
      fencingToken: original.lease.fencingToken,
      evidence: "stale worker",
    }),
    (error) => error instanceof MergeTransactionError && error.code === "fence_rejected",
  );
});

test("preflight and building require a valid lease", () => {
  const tx = lease(createMergeTransaction(candidate()));
  const preflight = step(tx, "preflight", tx.lease.fencingToken);
  const building = step(preflight, "building", tx.lease.fencingToken);
  assert.equal(preflight.phase, "preflight");
  assert.equal(building.phase, "building");
});

test("ready requires green checks and the captured head and base SHAs", () => {
  const tx = lease(createMergeTransaction(candidate()));
  const preflight = step(tx, "preflight", tx.lease.fencingToken);
  const building = step(preflight, "building", tx.lease.fencingToken);
  assert.throws(
    () => step(building, "ready", tx.lease.fencingToken, {
      checksPassed: false,
      observedHeadSha: candidate().headSha,
      observedBaseSha: candidate().baseSha,
    }),
    (error) => error instanceof MergeTransactionError && error.code === "checks_required",
  );
  assert.throws(
    () => step(building, "ready", tx.lease.fencingToken, {
      checksPassed: true,
      observedHeadSha: "c".repeat(40),
      observedBaseSha: candidate().baseSha,
    }),
    (error) => error instanceof MergeTransactionError && error.code === "stale_head",
  );
  assert.throws(
    () => step(building, "ready", tx.lease.fencingToken, {
      checksPassed: true,
      observedHeadSha: candidate().headSha,
      observedBaseSha: "d".repeat(40),
    }),
    (error) => error instanceof MergeTransactionError && error.code === "stale_base",
  );
});

test("successful lifecycle commits and releases the lease", () => {
  const tx = lease(createMergeTransaction(candidate()));
  const preflight = step(tx, "preflight", tx.lease.fencingToken);
  const building = step(preflight, "building", tx.lease.fencingToken);
  const observed = {
    checksPassed: true,
    observedHeadSha: candidate().headSha,
    observedBaseSha: candidate().baseSha,
  };
  const ready = step(building, "ready", tx.lease.fencingToken, observed);
  const merging = step(ready, "merging", tx.lease.fencingToken, observed);
  const merged = step(merging, "merged", tx.lease.fencingToken, observed);
  assert.equal(merged.phase, "merged");
  assert.equal(merged.lease, null);
  assert.equal(merged.events.at(-1).phase, "merged");
});

test("blocked and failed outcomes are terminal and release the lease", () => {
  for (const target of ["blocked", "failed"]) {
    const tx = lease(createMergeTransaction(candidate()));
    const preflight = step(tx, "preflight", tx.lease.fencingToken);
    const terminal = step(preflight, target, tx.lease.fencingToken);
    assert.equal(terminal.phase, target);
    assert.equal(terminal.lease, null);
  }
});

test("cancel is auditable and releases the lease", () => {
  const tx = lease(createMergeTransaction(candidate()));
  const cancelled = cancelMergeTransaction(tx, {
    actor: "operator",
    nowMs: 2000,
    expectedVersion: tx.version,
    holder: "worker-1",
    fencingToken: tx.lease.fencingToken,
    evidence: "operator requested cancellation",
  });
  assert.equal(cancelled.phase, "cancelled");
  assert.equal(cancelled.lease, null);
});

test("terminal transaction cannot be reopened", () => {
  const tx = lease(createMergeTransaction(candidate()));
  const cancelled = cancelMergeTransaction(tx, {
    actor: "operator",
    nowMs: 2000,
    expectedVersion: tx.version,
    holder: "worker-1",
    fencingToken: tx.lease.fencingToken,
    evidence: "cancel",
  });
  assert.throws(
    () => lease(cancelled, "worker-2", 3000),
    (error) => error instanceof MergeTransactionError && error.code === "terminal",
  );
});

test("same candidate comparison includes both protected refs", () => {
  assert.equal(sameMergeCandidate(candidate(), candidate()), true);
  assert.equal(sameMergeCandidate(candidate(), candidate({ baseSha: "c".repeat(40) })), false);
});
