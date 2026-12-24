const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const state = {
  overview: null,
  pulls: [],
  runs: [],
  issues: [],
  releases: [],
  loaded: new Set(),
  page: "overview",
  busy: false
};
const PAGE_TITLES = {
  overview: "Обзор", repositories: "Репозитории", pulls: "Pull Requests",
  runs: "CI / Actions", issues: "Issues", releases: "Релизы",
  automation: "Автоматизация", governance: "Правила и аудит", system: "Система"
};

async function request(path, options = {}) {
  const response = await fetch(path, {
    cache: "no-store",
    ...options,
    headers: { Accept: "application/json", ...(options.headers || {}) }
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || payload.message || "HTTP " + response.status);
  return payload;
}

function node(tag, className, value) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (value !== undefined && value !== null) item.textContent = String(value);
  return item;
}

function safeLink(url, label, className = "table-link") {
  const anchor = node("a", className, label);
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.hostname !== "github.com") throw new Error("untrusted URL");
    anchor.href = parsed.href;
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
  } catch {
    anchor.removeAttribute("href");
    anchor.classList.add("disabled-link");
  }
  return anchor;
}

function repoName(item) {
  if (typeof item.repository === "string") return item.repository;
  if (item.repository && typeof item.repository.full_name === "string") return item.repository.full_name;
  if (typeof item._repository === "string") return item._repository;
  return "—";
}

function dateLabel(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat("ru-RU", {
    day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit"
  }).format(date);
}

function statusInfo(item) {
  if (item.draft) return ["Черновик", "neutral"];
  const value = item.conclusion || item.status || item.state || "";
  const map = {
    success: ["Успешно", "success"], completed: ["Завершено", "neutral"],
    failure: ["Ошибка", "danger"], timed_out: ["Тайм-аут", "danger"],
    cancelled: ["Отменено", "neutral"], in_progress: ["Выполняется", "active"],
    queued: ["В очереди", "warning"], waiting: ["Ожидание", "warning"],
    requested: ["Ожидание", "warning"], open: ["Открыт", "active"],
    closed: ["Закрыт", "neutral"]
  };
  return map[value] || [value || "Неизвестно", "neutral"];
}

function pill(label, tone = "neutral") {
  return node("span", "status-pill " + tone, label);
}

function setConnection(ok, title, detail) {
  const dot = $("#connection-dot");
  dot.className = "connection-dot " + (ok ? "is-online" : "is-offline");
  $("#connection-title").textContent = title;
  $("#connection-detail").textContent = detail || "";
}

function notify(message, tone = "normal") {
  const toast = $("#toast");
  toast.textContent = message;
  toast.className = "toast visible " + tone;
  window.clearTimeout(notify.timer);
  notify.timer = window.setTimeout(() => toast.className = "toast", 3600);
}

function updateTime() {
  $("#last-updated").textContent = "ОБНОВЛЕНО " + new Intl.DateTimeFormat("ru-RU", {
    hour: "2-digit", minute: "2-digit", second: "2-digit"
  }).format(new Date());
}

function showPage(name) {
  if (!PAGE_TITLES[name]) return;
  state.page = name;
  $$(".page").forEach(page => page.classList.toggle("active", page.id === "page-" + name));
  $$(".nav-item").forEach(button => button.classList.toggle("active", button.dataset.page === name));
  $("#page-breadcrumb").textContent = PAGE_TITLES[name];
  if (!state.loaded.has(name)) loadPage(name);
  else if (name === "repositories") renderRepoGrid();
  else if (name === "pulls") renderPulls();
  else if (name === "runs") renderRuns();
  else if (name === "issues") renderIssues();
  else if (name === "releases") renderReleases();
  else if (name === "system") renderSystem();
}

function renderMetric(label, value, caption, tone = "") {
  const card = node("article", "metric");
  card.append(node("span", "", label), node("strong", tone, value), node("small", "", caption));
  return card;
}

function renderRepoRow(repo, compact = false) {
  const row = node("article", compact ? "repo-row compact" : "repo-row");
  const mark = node("span", "repo-mark", (repo.name || repo.repository || "R").slice(0, 1).toUpperCase());
  const body = node("div", "repo-row-main");
  const title = node("strong", "", repo.name || repo.repository);
  const meta = node("small", "", repo.description || repo.repository);
  body.append(title, meta);
  const stats = node("div", "repo-row-stats");
  if (repo.error) {
    stats.append(pill("Нет доступа", "danger"));
  } else {
    stats.append(pill(repo.archived ? "Архив" : repo.visibility || "active", repo.archived ? "neutral" : "success"));
    stats.append(node("span", "repo-stat", repo.open_prs + " PR"));
    stats.append(node("span", "repo-stat", repo.failed_runs + " CI"));
  }
  const link = safeLink(repo.url || "https://github.com/" + repo.repository, "↗", "repo-open");
  row.append(mark, body, stats, link);
  return row;
}

function renderCompactPull(item) {
  const row = node("div", "compact-row");
  const titleWrap = node("div", "compact-row-main");
  const title = safeLink(item.html_url, "#" + item.number + "  " + (item.title || "Без заголовка"), "compact-title");
  const meta = node("small", "", repoName(item) + " · " + (item.user?.login || "—"));
  titleWrap.append(title, meta);
  const [label, tone] = statusInfo(item);
  row.append(titleWrap, pill(label, tone));
  return row;
}

function renderCompactRun(item) {
  const row = node("div", "compact-row");
  const titleWrap = node("div", "compact-row-main");
  titleWrap.append(node("strong", "", item.name || "GitHub Actions"));
  titleWrap.append(node("small", "", repoName(item) + " · " + dateLabel(item.updated_at)));
  const [label, tone] = statusInfo(item);
  row.append(titleWrap, pill(label, tone));
  return row;
}

async function loadOverview() {
  $("#overview-state").textContent = "СИНХРОНИЗАЦИЯ";
  const overview = await request("/api/overview");
  state.overview = overview;
  state.pulls = (await request("/api/pulls")).items || [];
  state.runs = (await request("/api/runs")).items || [];
  $("#overview-metrics").replaceChildren(
    renderMetric("РЕПОЗИТОРИИ", overview.totals.repositories, overview.totals.configured + " в конфигурации", overview.totals.repositories === overview.totals.configured ? "good" : "warn"),
    renderMetric("ОТКРЫТЫЕ PR", overview.totals.open_prs, "во всех доступных проектах"),
    renderMetric("СБОИ CI", overview.totals.failed_runs, "среди последних запусков", overview.totals.failed_runs ? "bad" : "good"),
    renderMetric("ПОЛИТИКА", "ACTIVE", "единый SAM merge gate", "good")
  );
  $("#overview-repositories").replaceChildren();
  overview.repositories.forEach(repo => $("#overview-repositories").append(renderRepoRow(repo, true)));
  if (!overview.repositories.length) $("#overview-repositories").append(node("p", "empty-state", "Нет репозиториев в allow-list."));
  $("#overview-pulls").replaceChildren();
  [...state.pulls].sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at)).slice(0, 5)
    .forEach(item => $("#overview-pulls").append(renderCompactPull(item)));
  $("#overview-runs").replaceChildren();
  [...state.runs].sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at)).slice(0, 5)
    .forEach(item => $("#overview-runs").append(renderCompactRun(item)));
  if (!state.pulls.length) $("#overview-pulls").append(node("p", "empty-state", "Открытых PR не найдено."));
  if (!state.runs.length) $("#overview-runs").append(node("p", "empty-state", "Запусков Actions не найдено."));
  $("#nav-repo-count").textContent = overview.totals.repositories;
  $("#nav-pr-count").textContent = overview.totals.open_prs;
  $("#overview-state").textContent = overview.totals.repositories === overview.totals.configured ? "ВСЕ ПРОЕКТЫ ДОСТУПНЫ" : "ЧАСТИЧНАЯ ДОСТУПНОСТЬ";
  state.loaded.add("overview");
  state.loaded.add("repositories");
  updateTime();
  return overview;
}

function filtered(items, inputId) {
  const query = ($(inputId)?.value || "").trim().toLowerCase();
  if (!query) return items;
  return items.filter(item => [
    item.title, item.name, item.tag_name, item.repository, repoName(item),
    item.user?.login, item.head?.ref, item.base?.ref
  ].filter(Boolean).join(" ").toLowerCase().includes(query));
}

function renderRepoGrid() {
  const root = $("#repositories-list");
  const rows = filtered(state.overview?.repositories || [], "#repo-search");
  root.replaceChildren();
  rows.forEach(repo => {
    const card = node("article", "repo-card");
    const head = node("div", "repo-card-head");
    head.append(node("span", "repo-mark large", (repo.name || "R").slice(0, 1).toUpperCase()));
    const badges = node("div", "repo-card-badges");
    if (repo.error) badges.append(pill("Нет доступа", "danger"));
    else {
      badges.append(pill(repo.archived ? "Архив" : repo.visibility, repo.archived ? "neutral" : "success"));
      if (repo.failed_runs) badges.append(pill(repo.failed_runs + " CI fail", "danger"));
    }
    head.append(badges);
    card.append(head, node("h3", "", repo.name), node("p", "repo-description", repo.description || "Описание не задано."));
    const stats = node("div", "repo-card-stats");
    stats.append(node("span", "", (repo.open_prs ?? "—") + " открытых PR"));
    stats.append(node("span", "", (repo.failed_runs ?? "—") + " сбоев CI"));
    card.append(stats);
    const foot = node("div", "repo-card-foot");
    foot.append(node("small", "", "Ветка: " + (repo.default_branch || "—")));
    foot.append(safeLink(repo.url, "Открыть GitHub ↗"));
    card.append(foot);
    root.append(card);
  });
  $("#repo-total").textContent = rows.length + " / " + (state.overview?.repositories?.length || 0);
}

function makeTable(headers, rows) {
  const table = node("table", "data-table");
  const thead = node("thead");
  const headRow = node("tr");
  headers.forEach(label => headRow.append(node("th", "", label)));
  thead.append(headRow);
  const tbody = node("tbody");
  rows.forEach(row => {
    const tr = node("tr");
    row.forEach(cell => {
      const td = node("td");
      if (cell instanceof Node) td.append(cell);
      else td.textContent = cell === undefined || cell === null || cell === "" ? "—" : String(cell);
      tr.append(td);
    });
    tbody.append(tr);
  });
  table.append(thead, tbody);
  return table;
}

function renderPulls() {
  const rows = filtered(state.pulls, "#pull-search").filter(item => {
    const f = $("#pull-filter").value;
    return f === "all" || (f === "draft" && item.draft) || (f === "ready" && !item.draft);
  }).sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at));
  const data = rows.map(item => {
    const [label, tone] = statusInfo(item);
    return [
      repoName(item),
      safeLink(item.html_url, "#" + item.number + "  " + (item.title || "Без заголовка")),
      pill(label, tone),
      item.user?.login || "—",
      dateLabel(item.updated_at)
    ];
  });
  const root = $("#pulls-table");
  root.replaceChildren(rows.length ? makeTable(["Репозиторий", "Изменение", "Статус", "Автор", "Обновлён"], data) : node("div", "empty-state", "По текущим фильтрам Pull Requests не найдены."));
  $("#pull-total").textContent = rows.length + " PR";
}

function renderRuns() {
  const filter = $("#run-filter").value;
  const rows = filtered(state.runs, "#run-search").filter(item => {
    const status = item.conclusion || item.status;
    if (filter === "all") return true;
    if (filter === "failure") return ["failure", "timed_out"].includes(status);
    if (filter === "success") return status === "success";
    return status === filter;
  }).sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at));
  const data = rows.map(item => {
    const [label, tone] = statusInfo(item);
    const actions = node("div", "table-actions");
    actions.append(safeLink(item.html_url, "Открыть ↗"));
    if (item.status === "completed" && ["failure", "timed_out"].includes(item.conclusion)) {
      const retry = node("button", "small-action", "Повторить сбои");
      retry.type = "button";
      retry.addEventListener("click", () => retryFailed(item));
      actions.append(retry);
    }
    return [
      repoName(item),
      node("div", "table-primary", item.name || "GitHub Actions"),
      pill(label, tone),
      item.head_branch || "—",
      dateLabel(item.updated_at),
      actions
    ];
  });
  const root = $("#runs-table");
  root.replaceChildren(rows.length ? makeTable(["Репозиторий", "Workflow", "Статус", "Ветка", "Обновлён", "Действия"], data) : node("div", "empty-state", "Запусков по выбранному фильтру нет."));
  $("#run-total").textContent = rows.length + " запусков";
}

function renderIssues() {
  const rows = filtered(state.issues, "#issue-search").sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at));
  const data = rows.map(item => [
    repoName(item),
    safeLink(item.html_url, "#" + item.number + "  " + item.title),
    (item.labels || []).map(label => label.name).join(", ") || "—",
    (item.assignees || []).map(user => user.login).join(", ") || "—",
    dateLabel(item.updated_at)
  ]);
  const root = $("#issues-table");
  root.replaceChildren(rows.length ? makeTable(["Репозиторий", "Задача", "Метки", "Назначено", "Обновлена"], data) : node("div", "empty-state", "Открытые Issues не найдены."));
  $("#issue-total").textContent = rows.length + " задач";
}

function renderReleases() {
  const rows = filtered(state.releases, "#release-search").sort((a, b) => new Date(b.published_at || b.created_at) - new Date(a.published_at || a.created_at));
  const root = $("#releases-list");
  root.replaceChildren();
  rows.forEach(item => {
    const card = node("article", "release-card");
    const repo = repoName(item);
    card.append(node("p", "eyebrow", repo), node("h3", "", item.name || item.tag_name || "Release"));
    card.append(node("p", "release-tag", item.tag_name || "Без тега"));
    card.append(node("p", "release-date", dateLabel(item.published_at || item.created_at)));
    const foot = node("div", "release-foot");
    foot.append(pill(item.prerelease ? "Pre-release" : "Published", item.prerelease ? "warning" : "success"));
    foot.append(safeLink(item.html_url, "Открыть выпуск ↗"));
    card.append(foot);
    root.append(card);
  });
  if (!rows.length) root.append(node("div", "empty-state", "Опубликованных релизов пока нет."));
  $("#release-total").textContent = rows.length + " выпусков";
}

async function loadCollection(kind) {
  const response = await request("/api/" + kind);
  const rows = response.items || [];
  const errors = rows.filter(item => item.error);
  state[kind] = rows.filter(item => !item.error);
  if (errors.length) notify(kind + ": недоступны данные из " + errors.length + " репозиториев.", "error");
  return state[kind];
}

async function loadPage(name) {
  try {
    if (name === "overview" || name === "repositories") {
      await loadOverview();
      if (name === "repositories") renderRepoGrid();
      return;
    }
    if (name === "pulls") {
      await loadCollection("pulls");
      renderPulls();
    } else if (name === "runs") {
      await loadCollection("runs");
      renderRuns();
    } else if (name === "issues") {
      await loadCollection("issues");
      renderIssues();
    } else if (name === "releases") {
      await loadCollection("releases");
      renderReleases();
    } else if (name === "system") {
      await renderSystem();
    }
    state.loaded.add(name);
    updateTime();
  } catch (error) {
    notify("Не удалось загрузить раздел: " + error.message, "error");
  }
}

async function checkHealth() {
  try {
    const health = await request("/api/health");
    setConnection(health.authenticated, health.authenticated ? "GitHub подключён" : "GitHub не подключён", health.login || health.message);
    return health;
  } catch (error) {
    setConnection(false, "Нет соединения", error.message);
    return { authenticated: false, message: error.message };
  }
}

async function renderSystem() {
  const health = await checkHealth();
  const root = $("#system-status");
  root.replaceChildren();
  const rows = [
    ["Локальный API", "Активен", "success"],
    ["GitHub CLI", health.authenticated ? "Авторизован" : "Нет авторизации", health.authenticated ? "success" : "danger"],
    ["Аккаунт", health.login || "Не определён", "neutral"],
    ["Fleet allow-list", (state.overview?.totals?.repositories ?? "—") + " доступно", "neutral"],
    ["Конфигурация", (state.overview?.totals?.configured ?? "—") + " включено", "neutral"],
    ["Канал действий", "Только localhost + явное подтверждение", "success"]
  ];
  rows.forEach(([label, value, tone]) => {
    const row = node("div", "system-row");
    row.append(node("span", "", label), node("strong", "", value), pill(tone === "danger" ? "Проверить" : "OK", tone));
    root.append(row);
  });
}

function confirmAction(title, copy, actionLabel) {
  const dialog = $("#confirm-dialog");
  $("#dialog-title").textContent = title;
  $("#dialog-copy").textContent = copy;
  $("#dialog-confirm").textContent = actionLabel || "Подтвердить";
  dialog.showModal();
  return new Promise(resolve => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "confirm"), { once: true });
  });
}

async function postAction(path, payload) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-SAM-Action": "confirm" },
    body: JSON.stringify({ ...payload, confirm: true })
  });
}

async function runDryRun() {
  const button = $("#dry-run-button");
  button.disabled = true;
  $("#queue-output").textContent = "Проверяем очередь по текущей политике SAM…";
  try {
    const result = await request("/api/queue/dry-run");
    $("#queue-output").textContent = result.output || "Dry-run завершён. Подробный вывод отсутствует.";
    notify("Проверка очереди завершена.");
  } catch (error) {
    $("#queue-output").textContent = "Ошибка dry-run:\n" + error.message;
    notify(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

async function requestAutoMerge() {
  const accepted = await confirmAction(
    "Запросить GitHub Auto-Merge?",
    "SAM повторно проверит все PR в разрешённом списке и запросит Auto-Merge только там, где действующая политика, независимое одобрение, проверки, review threads и явный opt-in выполнены. Немедленного merge и обхода branch protection не будет.",
    "Запросить Auto-Merge"
  );
  if (!accepted) return;
  const button = $("#request-queue-button");
  button.disabled = true;
  $("#queue-output").textContent = "Повторная проверка допуска и отправка разрешённых Auto-Merge запросов…";
  try {
    const result = await postAction("/api/queue/request", {});
    $("#queue-output").textContent = result.output || "Запрос обработан.";
    notify("SAM завершил обработку запросов Auto-Merge.", "success");
    state.loaded.delete("overview");
    await loadOverview();
  } catch (error) {
    $("#queue-output").textContent = "Запрос не выполнен:\n" + error.message;
    notify(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

async function retryFailed(item) {
  const repo = repoName(item);
  const accepted = await confirmAction(
    "Повторить только упавшие задания?",
    "Workflow run " + item.id + " в " + repo + " завершился со статусом " + item.conclusion + ". GitHub повторит только failed jobs. Успешные задания не перезапускаются.",
    "Повторить сбои"
  );
  if (!accepted) return;
  try {
    await postAction("/api/runs/retry-failed", { repo, run_id: String(item.id) });
    notify("Повтор упавших заданий отправлен.", "success");
    state.loaded.delete("runs");
    await loadPage("runs");
  } catch (error) {
    notify("Повтор не выполнен: " + error.message, "error");
  }
}

async function refreshCurrent() {
  state.loaded.delete(state.page);
  if (state.page === "overview" || state.page === "repositories") state.loaded.delete("overview");
  await loadPage(state.page);
  if (state.page === "system") await renderSystem();
}

function wire() {
  $$(".nav-item").forEach(button => button.addEventListener("click", () => showPage(button.dataset.page)));
  $$("[data-open]").forEach(button => button.addEventListener("click", () => showPage(button.dataset.open)));
  $("#refresh-button").addEventListener("click", refreshCurrent);
  $("#system-refresh").addEventListener("click", async () => {
    await renderSystem();
    updateTime();
  });
  $("#dry-run-button").addEventListener("click", runDryRun);
  $("#request-queue-button").addEventListener("click", requestAutoMerge);
  $("#repo-search").addEventListener("input", renderRepoGrid);
  $("#pull-search").addEventListener("input", renderPulls);
  $("#pull-filter").addEventListener("change", renderPulls);
  $("#run-search").addEventListener("input", renderRuns);
  $("#run-filter").addEventListener("change", renderRuns);
  $("#issue-search").addEventListener("input", renderIssues);
  $("#release-search").addEventListener("input", renderReleases);
}

async function start() {
  wire();
  await checkHealth();
  try {
    await loadOverview();
  } catch (error) {
    $("#overview-state").textContent = "НЕТ ПОДКЛЮЧЕНИЯ";
    $("#overview-repositories").replaceChildren(node("p", "empty-state", error.message));
    notify("Проверьте gh auth login и настройки GitHub App: " + error.message, "error");
  }
}
start();
