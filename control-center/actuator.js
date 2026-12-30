const root = document.querySelector("#actuator");
if (root) {
  const status = root.querySelector("#actuatorState");
  const metrics = root.querySelector("#actuatorMetrics");
  const modules = root.querySelector("#actuatorModules");
  const events = root.querySelector("#actuatorEvents");
  const refresh = root.querySelector("#actuatorRefresh");
  const message = root.querySelector("#actuatorMessage");
  function node(tag, className, value) {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (value !== undefined) item.textContent = String(value);
    return item;
  }
  function renderMetrics(data) {
    metrics.replaceChildren();
    const values = [
      ["ARCHITECTURE RULES", data.architecture.rule_count],
      ["SOURCE FILES", data.architecture.source_file_count],
      ["LEDGER EVENTS", data.ledger.count],
      ["SIGNING KEY", data.signing_key_configured ? "CONFIGURED" : "NOT CONFIGURED"]
    ];
    for (const [label, value] of values) {
      const card = node("article", "actuatorMetric");
      card.append(node("span", "", label), node("strong", "", value));
      metrics.append(card);
    }
  }
  function renderModules(items) {
    modules.replaceChildren();
    for (const item of items) {
      const card = node("article", "actuatorModule");
      const head = node("div", "actuatorModuleHead");
      head.append(node("b", "", item.name), node("span", "actuatorStateTag " + item.state.toLowerCase(), item.state));
      card.append(head, node("p", "", item.detail));
      modules.append(card);
    }
  }
  function renderEvents(items) {
    events.replaceChildren();
    if (!items.length) {
      events.append(node("p", "actuatorEmpty", "Событий пока нет. Ledger начнёт заполняться при выполнении операций Actuator."));
      return;
    }
    for (const item of items) {
      const row = node("article", "actuatorEvent");
      const body = node("div", "actuatorEventBody");
      body.append(node("b", "", item.type), node("small", "", item.actor + " · " + item.timestamp));
      row.append(body, node("code", "", String(item.event_hash || "").slice(0, 16)));
      events.append(row);
    }
  }
  async function loadActuator() {
    refresh.disabled = true;
    message.textContent = "Запрашиваю локальное состояние SAM Actuator…";
    try {
      const response = await fetch("/api/v1/actuator/overview", { cache: "no-store", headers: { Accept: "application/json" } });
      if (!response.ok) throw new Error("HTTP " + response.status);
      const data = await response.json();
      if (data.schema !== "sam.actuator.overview.v1") throw new Error("Unsupported Actuator response schema.");
      const healthy = data.state === "OPERATIONAL";
      status.textContent = data.state;
      status.className = "actuatorBadge " + (healthy ? "good" : "warn");
      renderMetrics(data);
      renderModules(data.modules);
      renderEvents(data.recent_events || []);
      const violationCount = data.architecture.violation_count || 0;
      message.textContent = healthy
        ? "Локальное ядро отвечает. Архитектура соблюдена; ledger цел."
        : "Требуется внимание: проверь конфигурацию, архитектурные нарушения или целостность ledger.";
      if (violationCount) message.textContent += " Нарушений: " + violationCount + ".";
      if (!data.signing_key_configured) message.textContent += " Ключ подписи артефактов не настроен.";
    } catch (error) {
      status.textContent = "OFFLINE";
      status.className = "actuatorBadge warn";
      message.textContent = error instanceof Error ? error.message : "Не удалось прочитать состояние Actuator.";
    } finally {
      refresh.disabled = false;
    }
  }
  refresh.addEventListener("click", loadActuator);
  loadActuator();
}
