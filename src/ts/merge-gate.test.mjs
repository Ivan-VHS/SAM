import test from "node:test";
import assert from "node:assert/strict";
import { evaluateCanQueue, isConventionalTitle } from "./dist/merge-gate.js";

const eligible = () => ({
  open: true, draft: false, title: "feat(queue): add safe gate",
  checksPresent: true, ciGreen: true, approvals: 1, requiredApprovals: 1,
  threadsResolved: true, autoMergeIntent: true, labels: [],
});

test("accepts a reviewed, green, opted-in PR", () => {
  assert.deepEqual(evaluateCanQueue(eligible()), { allowed: true, reason: "eligible" });
});

test("fails closed for draft, missing checks, red CI and missing approval", () => {
  for (const patch of [
    { draft: true }, { checksPresent: false }, { ciGreen: false },
    { approvals: 0 }, { threadsResolved: false }, { autoMergeIntent: false },
    { labels: ["WIP"] }, { title: "quick change" },
  ]) {
    assert.equal(evaluateCanQueue({ ...eligible(), ...patch }).allowed, false);
  }
});

test("validates Conventional Commit titles", () => {
  assert.equal(isConventionalTitle("fix(queue): close race"), true);
  assert.equal(isConventionalTitle("feat!: break contract"), true);
  assert.equal(isConventionalTitle("change queue"), false);
});
