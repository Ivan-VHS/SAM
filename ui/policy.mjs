const BLOCKING_LABELS = new Set([
  "do-not-merge",
  "wip",
  "hold",
  "security-review-pending",
]);

const CONVENTIONAL_KINDS = new Set([
  "feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert",
]);

export function isConventionalTitle(title) {
  if (typeof title !== "string" || !title || title.trim() !== title) return false;

  const colon = title.indexOf(":");
  if (colon < 1 || !title.slice(colon + 1).trim()) return false;

  let header = title.slice(0, colon);
  if (header.endsWith("!")) header = header.slice(0, -1);

  const open = header.indexOf("(");
  if (open >= 0) {
    if (!header.endsWith(")") || open === 0 || open === header.length - 2) return false;
    header = header.slice(0, open);
  }

  return CONVENTIONAL_KINDS.has(header);
}

export function evaluateCanQueue(pr) {
  if (!pr || typeof pr !== "object") return { allowed: false, reason: "invalid_context" };
  if (!pr.open) return { allowed: false, reason: "not_open" };
  if (pr.draft) return { allowed: false, reason: "draft" };
  if (!pr.checksPresent) return { allowed: false, reason: "missing_checks" };
  if (!pr.ciGreen) return { allowed: false, reason: "checks_not_green" };
  if (!pr.threadsResolved) return { allowed: false, reason: "threads_unresolved" };
  if (Number(pr.approvals) < Math.max(1, Number(pr.requiredApprovals) || 0)) {
    return { allowed: false, reason: "approval_required" };
  }
  if (!pr.autoMergeIntent) return { allowed: false, reason: "missing_intent" };
  if (Array.isArray(pr.labels) && pr.labels.some(label =>
    BLOCKING_LABELS.has(String(label).toLowerCase())
  )) {
    return { allowed: false, reason: "blocking_label" };
  }
  if (!isConventionalTitle(pr.title)) return { allowed: false, reason: "invalid_title" };
  return { allowed: true, reason: "eligible" };
}
