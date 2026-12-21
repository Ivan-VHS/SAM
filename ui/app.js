import { evaluateCanQueue } from "./policy.mjs";

const fixtures = [
  {
    id: "SAM-PR-142", repository: "Reaper", number: 142,
    title: "feat: typed diagnostics extension",
    open: true, draft: false, checksPresent: true, ciGreen: true,
    approvals: 1, requiredApprovals: 1, threadsResolved: true,
    autoMergeIntent: true, labels: [],
  },
  {
    id: "DAK-PR-088", repository: "DAK", number: 88,
    title: "fix: boot image bounds",
    open: true, draft: false, checksPresent: true, ciGreen: true,
    approvals: 0, requiredApprovals: 1, threadsResolved: true,
    autoMergeIntent: true, labels: [],
  },
  {
    id: "VENTU-PR-063", repository: "VentuSample", number: 63,
    title: "feat(audio): render queue",
    open: true, draft: false, checksPresent: true, ciGreen: false,
    approvals: 1, requiredApprovals: 1, threadsResolved: true,
    autoMergeIntent: true, labels: [],
  },
  {
    id: "PYT-PR-207", repository: "Pytyliki", number: 207,
    title: "perf: memory probe bounds",
    open: true, draft: false, checksPresent: true, ciGreen: true,
    approvals: 2, requiredApprovals: 1, threadsResolved: true,
    autoMergeIntent: true, labels: [],
  },
  {
    id: "OPL-PR-039", repository: "OPlague", number: 39,
    title: "chore: driver catalog refresh",
    open: true, draft: false, checksPresent: true, ciGreen: true,
    approvals: 1, requiredApprovals: 1, threadsResolved: true,
    autoMergeIntent: true, labels: ["security-review-pending"],
  },
];

let records = fixtures.map(record => ({ ...record }));
let lastEvaluation = [];
let activeFilter = "all";

const queueRows = document.querySelector("#queueRows");
const totalCount = document.querySelector("#totalCount");
const eligibleCount = document.querySelector("#eligibleCount");
const blockedCount = document.querySelector("#blockedCount");
const evaluationMessage = document.querySelector("#evaluationMessage");
const auditState = document.querySelector("#auditState");
const auditSource = document.querySelector("#auditSource");
const auditResult = document.querySelector("#auditResult");

function checkLabel(record) {
  if (!record.checksPresent) return "MISSING";
  return record.ciGreen ? "GREEN" : "PENDING / RED";
}

function approvalLabel(record) {
  return `${record.approvals} / ${Math.max(1, record.requiredApprovals)}`;
}

function statusClass(decision) {
  return decision.allowed ? "good" : "bad";
}

function renderQueue() {
  queueRows.replaceChildren();
  const visible = lastEvaluation.filter(item =>
    activeFilter === "all" || (activeFilter === "eligible" ? item.decision.allowed : !item.decision.allowed)
  );

  for (const item of visible) {
    const { record, decision } = item;
    const row = document.createElement("tr");
    const repoCell = document.createElement("td");
    const title = document.createElement("b");
    title.textContent = record.repository;
    const subtitle = document.createElement("small");
    subtitle.textContent = `${record.title} · #${record.number}`;
    const mark = document.createElement("span");
    mark.className = "repo-mark";
    mark.textContent = record.repository.slice(0, 1).toUpperCase();
    repoCell.append(mark, title, subtitle);

    const checks = document.createElement("td");
    checks.innerHTML = `<span class="status ${record.checksPresent && record.ciGreen ? "good" : "warn"}">${checkLabel(record)}</span>`;
    const approvals = document.createElement("td");
    approvals.textContent = approvalLabel(record);
    const threads = document.createElement("td");
    threads.innerHTML = `<span class="status ${record.threadsResolved ? "good" : "bad"}">${record.threadsResolved ? "RESOLVED" : "OPEN"}</span>`;
    const policy = document.createElement("td");
    policy.innerHTML = `<span class="status ${statusClass(decision)}">${decision.allowed ? "ELIGIBLE" : decision.reason.replaceAll("_", " ").toUpperCase()}</span>`;
    row.append(repoCell, checks, approvals, threads, policy);
    queueRows.append(row);
  }

  totalCount.textContent = String(records.length).padStart(2, "0");
  const allowed = lastEvaluation.filter(item => item.decision.allowed).length;
  eligibleCount.textContent = String(allowed).padStart(2, "0");
  blockedCount.textContent = String(lastEvaluation.length - allowed).padStart(2, "0");
}

function evaluateAll(sourceLabel = "Built-in sample fixture set") {
  lastEvaluation = records.map(record => ({
    record,
    decision: evaluateCanQueue(record),
  }));
  renderQueue();
  const allowed = lastEvaluation.filter(item => item.decision.allowed).length;
  evaluationMessage.textContent = `Evaluated ${records.length} local records. ${allowed} eligible; ${records.length - allowed} blocked. No merge actions performed.`;
  auditState.textContent = "EVALUATED";
  auditSource.textContent = sourceLabel;
  auditResult.textContent = `${allowed} eligible / ${records.length - allowed} blocked`;
}

function importRecords(file) {
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const payload = JSON.parse(String(reader.result));
      if (!Array.isArray(payload) || payload.length > 500) {
        throw new Error("Expected a JSON array with no more than 500 records.");
      }
      for (const record of payload) {
        if (!record || typeof record !== "object" ||
            typeof record.repository !== "string" ||
            typeof record.title !== "string" ||
            !Array.isArray(record.labels)) {
          throw new Error("Every record must include repository, title and labels.");
        }
      }
      records = payload;
      evaluateAll(file.name);
    } catch (error) {
      evaluationMessage.textContent = error instanceof Error ? error.message : "Could not read fixture file.";
    }
  };
  reader.readAsText(file);
}

document.querySelector("#evaluateAll").addEventListener("click", () => evaluateAll());
document.querySelector("#fixtureFile").addEventListener("change", event => {
  const file = event.target.files?.[0];
  if (file) importRecords(file);
  event.target.value = "";
});

document.querySelectorAll(".filter").forEach(button => {
  button.addEventListener("click", () => {
    activeFilter = button.dataset.filter || "all";
    document.querySelectorAll(".filter").forEach(item => item.classList.toggle("active", item === button));
    renderQueue();
  });
});

document.querySelector("#exportAudit").addEventListener("click", () => {
  const report = {
    schema: "sam.local-eligibility-audit.v1",
    generatedAt: new Date().toISOString(),
    source: "local-fixture-workbench",
    actionsPerformed: [],
    results: lastEvaluation.map(item => ({
      repository: item.record.repository,
      number: item.record.number,
      allowed: item.decision.allowed,
      reason: item.decision.reason,
    })),
  };
  const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "sam-local-eligibility-audit.json";
  link.click();
  URL.revokeObjectURL(url);
});

evaluateAll();
