#!/usr/bin/env node
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const DOCTRINE = "docs/CONTINUITY_DOCTRINE_V1.md";
const LEDGER = "docs/CONTINUITY_EVIDENCE_LEDGER_V1.json";
const AGENTS = "AGENTS.md";
const UNASSIGNED = "UNASSIGNED:";

function parseControls(markdown) {
  const result = [];
  let area = "";
  for (const line of markdown.split(/\r?\n/)) {
    const heading = line.match(/^### ([A-J])\. (.+)$/);
    if (heading) area = `${heading[1]}. ${heading[2]}`;
    const item = line.match(/^- \*\*C(\d{3})\*\* (.+)$/);
    if (item) result.push({ id: `C${item[1]}`, area, requirement: item[2] });
  }
  return result;
}
function safePath(value) {
  return typeof value === "string" && value.length > 0 &&
    !value.includes("\\") && !path.posix.isAbsolute(value) &&
    path.posix.normalize(value) === value && value !== "." &&
    value !== ".." && !value.startsWith("../");
}
export function audit(root, expectedRepository = "") {
  const errors = [];
  const warnings = [];
  for (const file of [DOCTRINE, LEDGER, AGENTS]) {
    if (!fs.existsSync(path.join(root, file))) errors.push(`Missing required file: ${file}`);
  }
  if (errors.length) return { errors, warnings, counts: {} };

  const doctrine = fs.readFileSync(path.join(root, DOCTRINE), "utf8");
  const agents = fs.readFileSync(path.join(root, AGENTS), "utf8");
  const canonical = parseControls(doctrine);
  if (canonical.length !== 100) errors.push(`Doctrine must contain 100 controls; found ${canonical.length}`);
  canonical.forEach((item, index) => {
    const id = `C${String(index + 1).padStart(3, "0")}`;
    if (item.id !== id) errors.push(`Doctrine sequence error at ${id}: found ${item.id}`);
    if (!item.area) errors.push(`${id} is missing its area`);
  });
  if (!agents.includes(DOCTRINE)) errors.push(`AGENTS.md must link to ${DOCTRINE}`);
  if (!agents.includes("C001–C100")) errors.push("AGENTS.md must make C001–C100 mandatory");

  let ledger;
  try {
    ledger = JSON.parse(fs.readFileSync(path.join(root, LEDGER), "utf8"));
  } catch (error) {
    errors.push(`Invalid evidence ledger JSON: ${error.message}`);
    return { errors, warnings, counts: {} };
  }
  if (ledger.schema_version !== 1) errors.push("ledger.schema_version must equal 1");
  if (typeof ledger.repository !== "string" || !/^[^/]+\/[^/]+$/.test(ledger.repository)) errors.push("ledger.repository must be owner/repository");
  if (expectedRepository && ledger.repository !== expectedRepository) errors.push(`Expected ${expectedRepository}, found ${ledger.repository}`);
  if (ledger.doctrine_path !== DOCTRINE) errors.push(`ledger.doctrine_path must equal ${DOCTRINE}`);
  if (typeof ledger.interpretation !== "string" || !ledger.interpretation.includes("not proof")) errors.push("Ledger must state that candidate references are not proof");
  if (!Array.isArray(ledger.controls) || ledger.controls.length !== 100) {
    errors.push(`Ledger must contain 100 controls; found ${Array.isArray(ledger.controls) ? ledger.controls.length : "non-array"}`);
    return { errors, warnings, counts: {} };
  }

  const counts = { implemented: 0, partial: 0, planned: 0, blocked: 0 };
  for (let i = 0; i < 100; i += 1) {
    const item = ledger.controls[i];
    const source = canonical[i];
    const id = `C${String(i + 1).padStart(3, "0")}`;
    if (!item || item.id !== id) { errors.push(`Ledger entry ${i + 1} must be ${id}`); continue; }
    if (item.requirement !== source?.requirement) errors.push(`${id} requirement differs from doctrine`);
    if (item.area !== source?.area) errors.push(`${id} area differs from doctrine`);
    if (typeof item.owner !== "string" || !item.owner.trim()) errors.push(`${id} has no owner`);
    if (!Object.hasOwn(counts, item.status)) errors.push(`${id} has invalid status: ${String(item.status)}`);
    else counts[item.status] += 1;
    if (typeof item.next_step !== "string" || item.next_step.trim().length < 20) errors.push(`${id} needs a concrete next_step`);
    if (typeof item.verification_command !== "string" || !item.verification_command.trim()) errors.push(`${id} needs a verification_command or UNASSIGNED marker`);
    if (!Array.isArray(item.candidate_evidence)) errors.push(`${id} candidate_evidence must be an array`);
    else {
      const seen = new Set();
      for (const evidence of item.candidate_evidence) {
        if (!evidence || !safePath(evidence.path)) { errors.push(`${id} has an unsafe evidence path`); continue; }
        if (seen.has(evidence.path)) errors.push(`${id} repeats ${evidence.path}`);
        seen.add(evidence.path);
        if (!fs.existsSync(path.join(root, evidence.path))) errors.push(`${id} evidence path missing: ${evidence.path}`);
        if (typeof evidence.meaning !== "string" || !evidence.meaning.trim()) errors.push(`${id} evidence path needs an explanation`);
      }
    }
    if (item.status === "implemented") {
      if (item.verification_command.startsWith(UNASSIGNED)) errors.push(`${id} implemented without an executable check`);
      if (!item.candidate_evidence?.length) errors.push(`${id} implemented without evidence`);
      if (typeof item.verified_revision !== "string" || item.verified_revision.length < 7) errors.push(`${id} implemented without verified_revision`);
    }
    if (item.status === "partial" && item.verification_command.startsWith(UNASSIGNED)) errors.push(`${id} partial status needs an assigned check`);
    if (item.status === "planned" && !item.verification_command.startsWith(UNASSIGNED)) warnings.push(`${id} is planned but has a check command; review status`);
  }
  return { errors, warnings, counts, repository: ledger.repository };
}

function selfTest() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "continuity-doctrine-"));
  try {
    fs.mkdirSync(path.join(root, "docs"), { recursive: true });
    const controls = [];
    const lines = ["# Test doctrine"];
    for (let i = 1; i <= 100; i += 1) {
      if ((i - 1) % 10 === 0) {
        const letter = String.fromCharCode(65 + Math.floor((i - 1) / 10));
        lines.push(`### ${letter}. Area ${letter}`);
      }
      const id = `C${String(i).padStart(3, "0")}`;
      const area = `${String.fromCharCode(65 + Math.floor((i - 1) / 10))}. Area ${String.fromCharCode(65 + Math.floor((i - 1) / 10))}`;
      const requirement = `Requirement ${id}`;
      lines.push(`- **${id}** ${requirement}`);
      controls.push({ id, area, requirement, owner: "test owner", status: "planned", candidate_evidence: [], verification_command: UNASSIGNED + " define a check", next_step: "Implement the check and add positive and failure-path tests." });
    }
    fs.writeFileSync(path.join(root, DOCTRINE), lines.join("\n"));
    fs.writeFileSync(path.join(root, AGENTS), `Read ${DOCTRINE}; C001–C100 are mandatory.\n`);
    fs.writeFileSync(path.join(root, LEDGER), JSON.stringify({ schema_version: 1, repository: "test/project", doctrine_path: DOCTRINE, interpretation: "Candidate references are not proof.", controls }));
    const valid = audit(root, "test/project");
    if (valid.errors.length) throw new Error(valid.errors.join("; "));
    const baseline = JSON.parse(fs.readFileSync(path.join(root, LEDGER), "utf8"));

    const broken = JSON.parse(JSON.stringify(baseline));
    broken.controls.pop();
    fs.writeFileSync(path.join(root, LEDGER), JSON.stringify(broken));
    const invalid = audit(root, "test/project");
    if (!invalid.errors.some(message => message.includes("100 controls"))) throw new Error("Incomplete ledger was not rejected");

    const falseClaim = JSON.parse(JSON.stringify(baseline));
    falseClaim.controls[0].status = "implemented";
    falseClaim.controls[0].verified_revision = "abcdef0";
    fs.writeFileSync(path.join(root, LEDGER), JSON.stringify(falseClaim));
    const falseResult = audit(root, "test/project");
    if (!falseResult.errors.some(message => message.includes("implemented without an executable check"))) throw new Error("Unverified implementation claim was not rejected");

    const partialClaim = JSON.parse(JSON.stringify(baseline));
    partialClaim.controls[0].status = "partial";
    fs.writeFileSync(path.join(root, LEDGER), JSON.stringify(partialClaim));
    const partialResult = audit(root, "test/project");
    if (!partialResult.errors.some(message => message.includes("partial status needs an assigned check"))) throw new Error("Unverified partial claim was not rejected");

    const unsafePath = JSON.parse(JSON.stringify(baseline));
    unsafePath.controls[0].candidate_evidence = [{ path: "../../outside", meaning: "malicious traversal test" }];
    fs.writeFileSync(path.join(root, LEDGER), JSON.stringify(unsafePath));
    const pathResult = audit(root, "test/project");
    if (!pathResult.errors.some(message => message.includes("unsafe evidence path"))) throw new Error("Path traversal was not rejected");

    process.stdout.write("Self-test PASS: valid baseline accepted; incomplete, overstated and unsafe ledgers rejected.\n");
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

if (process.argv.includes("--self-test")) selfTest();
else {
  const result = audit(process.cwd(), process.env.GITHUB_REPOSITORY ?? "");
  if (result.repository) process.stdout.write(`Repository: ${result.repository}\n`);
  if (result.counts) process.stdout.write(`Controls: ${Object.values(result.counts).reduce((a, b) => a + b, 0)}; implemented ${result.counts.implemented}; partial ${result.counts.partial}; planned ${result.counts.planned}; blocked ${result.counts.blocked}.\n`);
  for (const warning of result.warnings) process.stdout.write(`WARNING: ${warning}\n`);
  for (const error of result.errors) process.stderr.write(`ERROR: ${error}\n`);
  if (result.errors.length) process.exitCode = 1;
  else process.stdout.write("Ledger structure and candidate paths PASS. This audit does not certify the controls themselves.\n");
}
