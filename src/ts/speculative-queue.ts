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
  speculativeTreeSha: string;
  status: "pending" | "running" | "passed" | "failed" | "cancelled";
}

export function buildSpeculativeSlots(mainSha: string, queue: QueuedPr[]): SpeculativeSlot[] {
  const slots: SpeculativeSlot[] = [];
  let chain = mainSha;
  queue.forEach((pr, idx) => {
    chain = `${chain}+${pr.repo}#${pr.id}@${pr.sha.slice(0, 7)}`;
    slots.push({
      slotIndex: idx + 1,
      baseSha: mainSha,
      includedPrs: queue.slice(0, idx + 1),
      speculativeTreeSha: chain,
      status: "running",
    });
  });
  return slots;
}
