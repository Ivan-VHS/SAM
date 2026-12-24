const supportedTones = new Set(["good", "bad", "warn"]);

export function createStatus(document, label, tone = "warn") {
  const status = document.createElement("span");
  const safeTone = supportedTones.has(tone) ? tone : "warn";
  status.className = `status ${safeTone}`;
  status.textContent = String(label ?? "");
  return status;
}
