import test from "node:test";
import assert from "node:assert/strict";
import { evaluateCanQueue, isConventionalTitle } from "./policy.mjs";
import { createStatus } from "./status.mjs";

const eligible = () => ({
  open: true,
  draft: false,
  title: "feat(queue): add safe gate",
  checksPresent: true,
  ciGreen: true,
  approvals: 1,
  requiredApprovals: 1,
  threadsResolved: true,
  autoMergeIntent: true,
  labels: [],
});

test("accepts a reviewed, green and explicitly opted-in request", () => {
  assert.deepEqual(evaluateCanQueue(eligible()), { allowed: true, reason: "eligible" });
});

test("fails closed for each missing eligibility condition", () => {
  const changes = [
    { open: false },
    { draft: true },
    { checksPresent: false },
    { ciGreen: false },
    { approvals: 0 },
    { threadsResolved: false },
    { autoMergeIntent: false },
    { labels: ["WIP"] },
    { title: "quick change" },
  ];
  for (const patch of changes) {
    assert.equal(evaluateCanQueue({ ...eligible(), ...patch }).allowed, false);
  }
});

test("validates Conventional Commit titles and malformed input", () => {
  assert.equal(isConventionalTitle("fix(queue): close race"), true);
  assert.equal(isConventionalTitle("feat!: break contract"), true);
  assert.equal(isConventionalTitle("change queue"), false);
  assert.equal(isConventionalTitle("feat(): empty scope"), false);
  assert.equal(isConventionalTitle(null), false);
});

test("blocks explicit safety labels case-insensitively", () => {
  assert.deepEqual(evaluateCanQueue({ ...eligible(), labels: ["Security-Review-Pending"] }),
    { allowed: false, reason: "blocking_label" });
});

test("renders imported status text without interpreting HTML", () => {
  const documentStub = {
    createElement(tagName) {
      return { tagName, className: "", textContent: "" };
    },
  };
  const untrustedLabel = '<img src=x onerror="alert(1)">';
  const status = createStatus(documentStub, untrustedLabel, "bad");
  assert.equal(status.tagName, "span");
  assert.equal(status.className, "status bad");
  assert.equal(status.textContent, untrustedLabel);
});

test("normalizes unknown status tones to the neutral warning style", () => {
  const documentStub = {
    createElement(tagName) {
      return { tagName, className: "", textContent: "" };
    },
  };
  assert.equal(createStatus(documentStub, "unknown", "constructor").className, "status warn");
});
