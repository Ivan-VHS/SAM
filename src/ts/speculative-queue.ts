export interface QueuedPr {
  id: string;
  repo: string;
  title: string;
  sha: string;
}

export interface SpeculativeSlot {
  slotIndex: number;
  baseSha: string;
  includedPrs: QueuedPr[];
  speculativePlanId: string;
  status: "pending" | "running" | "passed" | "failed" | "cancelled";
}

/**
 * Creates deterministic plan identifiers for prefix builds.
 * These identifiers are not Git object IDs and must never be passed to git.
 */
export function buildSpeculativeSlots(mainSha: string, queue: QueuedPr[]): SpeculativeSlot[] {
  if (!mainSha.trim()) throw new Error("main SHA is required");
  const slots: SpeculativeSlot[] = [];
  queue.forEach((pr, idx) => {
    if (!pr.repo.includes("/") || !pr.id.trim() || pr.sha.length < 7) {
      throw new Error(`invalid queue entry at index ${idx}`);
    }
    const includedPrs = queue.slice(0, idx + 1);
    const plan = includedPrs.map(item => `${item.repo}#${item.id}@${item.sha.slice(0, 12)}`).join("|");
    slots.push({
      slotIndex: idx + 1,
      baseSha: mainSha,
      includedPrs,
      speculativePlanId: `${mainSha.slice(0, 12)}:${plan}`,
      status: "pending",
    });
  });
  return slots;
}
