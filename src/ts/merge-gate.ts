export interface PullRequestContext {
  open: boolean;
  draft: boolean;
  title: string;
  checksPresent: boolean;
  ciGreen: boolean;
  approvals: number;
  requiredApprovals: number;
  threadsResolved: boolean;
  autoMergeIntent: boolean;
  labels: readonly string[];
}

export interface GateDecision {
  allowed: boolean;
  reason: string;
}

type GateRule = {
  readonly id: string;
  readonly reason: string;
  readonly accepts: (pr: PullRequestContext) => boolean;
};

type ResolvedGateInput = {
  readonly context: PullRequestContext;
};

type GatePlan = {
  readonly rules: readonly GateRule[];
};

type GateExecution = {
  readonly decision: GateDecision;
};

const blockingLabels = new Set([
  "do-not-merge",
  "wip",
  "hold",
  "security-review-pending",
]);

const conventionalKinds = new Set([
  "feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert",
]);

/* Declarative policy registry. Order is policy: the first failed rule is the receipt reason. */
const gateRules: readonly GateRule[] = [
  { id: "open", reason: "not_open", accepts: pr => pr.open },
  { id: "ready", reason: "draft", accepts: pr => !pr.draft },
  { id: "checks_present", reason: "missing_checks", accepts: pr => pr.checksPresent },
  { id: "checks_green", reason: "checks_not_green", accepts: pr => pr.ciGreen },
  { id: "threads_resolved", reason: "threads_unresolved", accepts: pr => pr.threadsResolved },
  { id: "approvals", reason: "approval_required", accepts: pr => pr.approvals >= Math.max(1, pr.requiredApprovals) },
  { id: "intent", reason: "missing_intent", accepts: pr => pr.autoMergeIntent },
  { id: "labels", reason: "blocking_label", accepts: pr => !pr.labels.some(label => blockingLabels.has(label.toLowerCase())) },
  { id: "title", reason: "invalid_title", accepts: pr => isConventionalTitle(pr.title) },
];

export function isConventionalTitle(title: string): boolean {
  if (!title || title.trim() !== title) return false;
  const colon = title.indexOf(":");
  if (colon < 1 || !title.slice(colon + 1).trim()) return false;
  let header = title.slice(0, colon);
  if (header.endsWith("!")) header = header.slice(0, -1);
  const open = header.indexOf("(");
  if (open >= 0) {
    if (!header.endsWith(")") || open === 0 || open === header.length - 2) return false;
    header = header.slice(0, open);
  }
  return conventionalKinds.has(header);
}

/* Stage 1: freeze the typed snapshot consumed by the pure gate. */
function resolveInput(pr: PullRequestContext): ResolvedGateInput {
  return { context: pr };
}

/* Stage 2: select the ordered policy registry. Planning has no side effects. */
function planEvaluation(_input: ResolvedGateInput): GatePlan {
  return { rules: gateRules };
}

/* Stage 3: evaluate specialized predicates until the first blocker is found. */
function executeEvaluation(input: ResolvedGateInput, plan: GatePlan): GateExecution {
  for (const rule of plan.rules) {
    if (!rule.accepts(input.context)) {
      return { decision: { allowed: false, reason: rule.reason } };
    }
  }
  return { decision: { allowed: true, reason: "eligible" } };
}

/* Stage 4: publish the stable decision record. */
function commitDecision(execution: GateExecution): GateDecision {
  return execution.decision;
}

export function evaluateCanQueue(pr: PullRequestContext): GateDecision {
  const resolved = resolveInput(pr);
  const plan = planEvaluation(resolved);
  const execution = executeEvaluation(resolved, plan);
  return commitDecision(execution);
}
