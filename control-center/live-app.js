const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const state = {
  overview: null,
  pulls: [],
  runs: [],
  issues: [],
  releases: [],
  branches: [],
  workflows: [],
  docs: [],
  currentDoc: null,
  access: null,
  loaded: new Set(),
  page: "overview",
  busy: false
};
const PAGE_TITLES = {
  overview: "Обзор", repositories: "Репозитории", branches: "Ветки",
  pulls: "Pull Requests", reviews: "Ревью", runs: "CI / Runs", workflows: "Workflows",
  issues: "Issues", releases: "Релизы", docs: "Документация",
  automation: "Автоматизация", governance: "Правила", access: "Доступы",
  audit: "Аудит и ресурсы", system: "Система"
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
  $$$(".page").forEach(page => page.classList.toggle("active", page.id === "page-" + name));
  $$$(".nav-item").forEach(button => button.classList.toggle("active", button.dataset.page === name));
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
    if (["queued", "in_progress", "waiting", "pending"].includes(item.status)) {
      const cancel = node("button", "small-action danger-action", "Отменить");
      cancel.type = "button";
      cancel.addEventListener("click", () => cancelRun(item));
      actions.append(cancel);
    }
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
    foot.append(pill(item.draft ? "Draft" : item.prerelease ? "Pre-release" : "Published",
      item.draft ? "warning" : item.prerelease ? "warning" : "success"));
    foot.append(safeLink(item.html_url, "Открыть выпуск ↗"));
    if (item.draft) {
      const publish = node("button", "small-action", "Опубликовать");
      publish.type = "button";
      publish.addEventListener("click", () => publishReleaseAction(item));
      foot.append(publish);
    }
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
    if (!state.overview) await loadOverview();
    if (name === "branches") {
      populateRepoSelect("#branch-repo");
      await loadBranches(selectedRepo("#branch-repo"));
    } else if (name === "reviews") {
      populateRepoSelect("#review-repo");
      $("#review-details").replaceChildren(node("p", "empty-state", "Введите номер PR и загрузите историю ревью."));
    } else if (name === "workflows") {
      populateRepoSelect("#workflow-repo");
      const repo = selectedRepo("#workflow-repo");
      await Promise.all([loadWorkflows(repo), loadBranches(repo)]);
    } else if (name === "access") {
      populateRepoSelect("#access-repo");
      await loadAccess(selectedRepo("#access-repo"));
    } else if (name === "docs") {
      populateRepoSelect("#docs-repo");
      await loadDocs(selectedRepo("#docs-repo"));
    } else if (name === "audit") {
      await loadAuditPage();
    } else if (name === "pulls") {
      populateRepoSelect("#pr-repo");
      await loadCollection("pulls");
      renderPulls();
    } else if (name === "runs") {
      await loadCollection("runs");
      renderRuns();
    } else if (name === "issues") {
      populateRepoSelect("#issue-create-repo");
      populateRepoSelect("#issue-edit-repo");
      await loadCollection("issues");
      renderIssues();
    } else if (name === "releases") {
      populateRepoSelect("#release-repo");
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

async function cancelRun(item) {
  const repo = repoName(item);
  const accepted = await confirmAction(
    "Отменить workflow run?",
    "GitHub остановит активный запуск " + item.id + " в " + repo + ". Уже завершённые шаги не откатываются.",
    "Отменить запуск"
  );
  if (!accepted) return;
  try {
    await postAction("/api/runs/cancel", {repo, run_id: String(item.id)});
    notify("Отмена workflow отправлена.", "success");
    state.loaded.delete("runs");
    await loadPage("runs");
  } catch (error) { notify("Не удалось отменить запуск: " + error.message, "error"); }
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


function selectedRepo(selector) {
  const value = $(selector)?.value;
  if (!value) throw new Error("Сначала выберите репозиторий.");
  return value;
}

function populateRepoSelect(selector, preferred) {
  const select = $(selector);
  if (!select || !state.overview) return;
  const previous = preferred || select.value;
  select.replaceChildren();
  state.overview.repositories.forEach(repo => {
    const option = node("option", "", repo.repository);
    option.value = repo.repository;
    if (repo.error) option.textContent += " · недоступен";
    select.append(option);
  });
  if (previous && [...select.options].some(option => option.value === previous)) select.value = previous;
}

function populateBranchSelect(selector, rows, preferred) {
  const select = $(selector);
  if (!select) return;
  const previous = preferred || select.value;
  select.replaceChildren();
  rows.forEach(branch => {
    const option = node("option", "", branch.name + (branch.protected ? " · protected" : ""));
    option.value = branch.name;
    select.append(option);
  });
  if (previous && [...select.options].some(option => option.value === previous)) select.value = previous;
}

function humanBytes(value) {
  let amount = Number(value || 0);
  const units = ["B", "KiB", "MiB", "GiB", "TiB"];
  let index = 0;
  while (amount >= 1024 && index < units.length - 1) { amount /= 1024; index++; }
  return amount.toFixed(index ? 1 : 0) + " " + units[index];
}

function shortDuration(seconds) {
  let value = Math.max(0, Number(seconds || 0));
  const hours = Math.floor(value / 3600);
  const minutes = Math.floor((value % 3600) / 60);
  const remaining = Math.floor(value % 60);
  return hours ? hours + " ч " + minutes + " мин" : minutes + " мин " + remaining + " с";
}

async function confirmedPost(title, description, label, path, payload, successMessage) {
  const accepted = await confirmAction(title, description, label);
  if (!accepted) return null;
  const result = await postAction(path, payload);
  notify(successMessage || "Операция выполнена.", "success");
  return result;
}

async function loadBranches(repo) {
  const response = await request("/api/branches?repo=" + encodeURIComponent(repo));
  state.branches = response.items || [];
  const meta = state.overview?.repositories?.find(item => item.repository === repo);
  const defaultBranch = meta?.default_branch;
  populateBranchSelect("#branch-base", state.branches, defaultBranch);
  populateBranchSelect("#compare-base", state.branches, defaultBranch);
  populateBranchSelect("#compare-head", state.branches, state.branches.find(item => item.name !== defaultBranch)?.name || defaultBranch);
  populateBranchSelect("#dispatch-branch", state.branches, defaultBranch);
  renderBranches();
  return state.branches;
}

function renderBranches() {
  const rows = state.branches.filter(item =>
    (item.name || "").toLowerCase().includes(($("#branch-search").value || "").trim().toLowerCase())
  );
  const data = rows.map(item => {
    const isDefault = state.overview?.repositories?.find(repo => repo.repository === $("#branch-repo").value)?.default_branch === item.name;
    const protection = item.protected ? pill("Protected", "success") : pill("Обычная", "neutral");
    const actions = node("div", "table-actions");
    actions.append(safeLink(item.url, "Открыть ↗"));
    if (!item.protected && !isDefault) {
      const remove = node("button", "small-action danger-action", "Удалить");
      remove.type = "button";
      remove.addEventListener("click", () => removeBranch(item.name));
      actions.append(remove);
    }
    return [item.name, (item.sha || "").slice(0, 12), protection, isDefault ? pill("Default", "warning") : "—", actions];
  });
  const root = $("#branches-list");
  root.replaceChildren(rows.length ? makeTable(["Ветка", "HEAD SHA", "Защита", "Роль", "Действия"], data) : node("div", "empty-state", "Ветки не найдены."));
  $("#branch-total").textContent = rows.length + " веток";
}

async function removeBranch(name) {
  try {
    await confirmedPost(
      "Удалить ветку " + name + "?",
      "SAM удалит только нез защищённую не-default ветку в выбранном репозитории. Защищённые и default ветки блокируются сервером.",
      "Удалить ветку", "/api/branches/delete",
      {repo: selectedRepo("#branch-repo"), name},
      "Ветка удалена."
    );
    await loadBranches(selectedRepo("#branch-repo"));
  } catch (error) { notify("Не удалось удалить ветку: " + error.message, "error"); }
}

async function createBranchAction() {
  const repo = selectedRepo("#branch-repo");
  const name = $("#branch-name").value.trim();
  const base = $("#branch-base").value;
  if (!name) { notify("Введите имя новой ветки.", "error"); return; }
  try {
    const result = await confirmedPost(
      "Создать ветку?",
      "Будет создана новая ветка " + name + " от " + base + " в " + repo + ".",
      "Создать ветку", "/api/branches/create", {repo, name, base},
      "Ветка создана."
    );
    if (result) {
      $("#branch-name").value = "";
      await loadBranches(repo);
    }
  } catch (error) { notify("Не удалось создать ветку: " + error.message, "error"); }
}

async function compareBranchesAction() {
  try {
    const repo = selectedRepo("#branch-repo");
    const base = $("#compare-base").value;
    const head = $("#compare-head").value;
    const result = await request("/api/branches/compare?repo=" + encodeURIComponent(repo) +
      "&base=" + encodeURIComponent(base) + "&head=" + encodeURIComponent(head));
    const root = $("#branch-compare-result");
    root.replaceChildren();
    const summary = node("div", "compare-summary");
    summary.append(
      node("strong", "", result.status || "unknown"),
      node("span", "", base + " → " + head),
      node("span", "", String(result.ahead_by ?? "—") + " ahead"),
      node("span", "", String(result.behind_by ?? "—") + " behind"),
      node("span", "", String(result.total_commits ?? "—") + " commits")
    );
    root.append(summary);
    const changes = result.files || [];
    if (changes.length) {
      const tableRows = changes.map(file => [
        file.filename, pill(file.status || "changed", "neutral"),
        "+" + (file.additions || 0), "−" + (file.deletions || 0)
      ]);
      root.append(makeTable(["Файл", "Статус", "Добавлено", "Удалено"], tableRows));
    } else root.append(node("p", "hint", "GitHub не вернул список файлов для сравнения."));
  } catch (error) { notify("Сравнение не выполнено: " + error.message, "error"); }
}

async function loadReviewDetails() {
  const repo = selectedRepo("#review-repo");
  const number = Number($("#review-pr").value);
  if (!Number.isInteger(number) || number < 1) throw new Error("Укажите корректный номер PR.");
  const result = await request("/api/reviews?repo=" + encodeURIComponent(repo) + "&pr=" + number);
  const root = $("#review-details");
  root.replaceChildren();
  const header = node("div", "review-summary");
  header.append(
    safeLink(result.url, "#" + result.number + " · " + result.title, "compact-title"),
    pill(result.state === "open" ? "Открыт" : result.state, result.state === "open" ? "success" : "neutral"),
    node("span", "hint", "Автор: " + (result.author || "—")),
    node("span", "hint", "HEAD: " + (result.head_sha || "").slice(0, 12))
  );
  root.append(header);
  const reviews = (result.reviews || []).map(item => [
    item.user?.login || "—",
    pill(item.state || "PENDING", item.state === "APPROVED" ? "success" : item.state === "CHANGES_REQUESTED" ? "danger" : "neutral"),
    dateLabel(item.submitted_at),
    item.body || "—"
  ]);
  root.append(node("h3", "subsection-title", "История ревью"));
  root.append(reviews.length ? makeTable(["Пользователь", "Решение", "Дата", "Комментарий"], reviews) : node("p", "empty-state", "Ревью ещё нет."));
  const comments = (result.inline_comments || []).map(item => [
    item.user?.login || "—", item.path || "—", item.line || "—", item.body || "—", dateLabel(item.created_at)
  ]);
  root.append(node("h3", "subsection-title", "Inline-комментарии"));
  root.append(comments.length ? makeTable(["Пользователь", "Файл", "Строка", "Комментарий", "Дата"], comments) : node("p", "empty-state", "Inline-комментариев нет."));
  root.append(node("h3", "subsection-title", "Review threads"));
  const threads = result.review_threads || [];
  threads.forEach(thread => {
    const item = node("div", "review-thread");
    const details = node("div", "review-thread-main");
    details.append(
      node("strong", "", (thread.path || "Файл") + (thread.line ? ":" + thread.line : "")),
      node("small", "", thread.isResolved ? "Resolved" : "Unresolved")
    );
    const firstComment = thread.comments?.nodes?.[0];
    if (firstComment) details.append(node("p", "", (firstComment.author?.login || "reviewer") + ": " + (firstComment.body || "")));
    const toggle = node("button", "small-action", thread.isResolved ? "Снова открыть" : "Resolve");
    toggle.type = "button";
    toggle.addEventListener("click", () => toggleReviewThread(thread));
    item.append(details, toggle);
    root.append(item);
  });
  if (!threads.length) root.append(node("p", "empty-state", result.review_threads_error || "Review threads не обнаружены или недоступны."));
  if (result.review_threads_truncated) root.append(node("p", "hint", "Показаны первые 100 review threads; полный список доступен в GitHub."));
  root.append(node("p", "hint", "GitHub остаётся источником истины для состояния review threads и окончательного допуска к merge."));
}

async function toggleReviewThread(thread) {
  const repo = selectedRepo("#review-repo");
  const number = Number($("#review-pr").value);
  const resolved = !thread.isResolved;
  const accepted = await confirmAction(
    resolved ? "Пометить обсуждение решённым?" : "Снова открыть обсуждение?",
    "GitHub обновит состояние inline review thread в PR #" + number + ". Это влияет на состояние review discussion и может влиять на merge gate.",
    resolved ? "Resolve thread" : "Reopen thread"
  );
  if (!accepted) return;
  try {
    await postAction("/api/reviews/thread", {
      repo, pr_number: number, thread_id: thread.id, resolved
    });
    notify(resolved ? "Обсуждение отмечено решённым." : "Обсуждение снова открыто.", "success");
    await loadReviewDetails();
  } catch (error) { notify("Не удалось изменить review thread: " + error.message, "error"); }
}

async function submitReviewAction() {
  const repo = selectedRepo("#review-repo");
  const number = Number($("#review-pr").value);
  const action = $("#review-action").value;
  const review = $("#review-body").value;
  const descriptions = {
    APPROVE: "Отправить APPROVE от текущего GitHub-аккаунта. Автор PR не может одобрить собственный PR.",
    COMMENT: "Отправить комментарий как GitHub review.",
    REQUEST_CHANGES: "Отправить REQUEST_CHANGES. Это блокирующее решение для PR до исправления."
  };
  const result = await confirmedPost(
    "Отправить " + action + "?",
    descriptions[action], "Отправить", "/api/reviews/submit",
    {repo, pr_number: number, action, review}, "Ревью отправлено."
  );
  if (result) { await loadReviewDetails(); }
}

async function removeReviewRequestsAction() {
  const repo = selectedRepo("#review-repo");
  const number = Number($("#review-pr").value);
  const reviewers = $("#reviewers-list").value.split(",").map(item => item.trim()).filter(Boolean);
  const teams = $("#review-teams").value.split(",").map(item => item.trim()).filter(Boolean);
  const result = await confirmedPost(
    "Снять запрос на ревью?",
    "GitHub удалит ожидающие запросы на ревью для перечисленных пользователей и команд. Уже отправленные ревью не удаляются.",
    "Снять запрос", "/api/reviews/remove-request",
    {repo, pr_number: number, reviewers, teams}, "Запросы на ревью сняты."
  );
  if (result) await loadReviewDetails();
}

async function requestReviewersAction() {
  const repo = selectedRepo("#review-repo");
  const number = Number($("#review-pr").value);
  const reviewers = $("#reviewers-list").value.split(",").map(item => item.trim()).filter(Boolean);
  const teams = $("#review-teams").value.split(",").map(item => item.trim()).filter(Boolean);
  const result = await confirmedPost(
    "Запросить рецензентов?",
    "GitHub отправит запрос на ревью для указанных пользователей и команд.",
    "Запросить", "/api/reviews/request",
    {repo, pr_number: number, reviewers, teams}, "Запрос на ревью отправлен."
  );
  if (result) await loadReviewDetails();
}

async function loadWorkflows(repo) {
  const response = await request("/api/workflows?repo=" + encodeURIComponent(repo));
  state.workflows = response.items || [];
  renderWorkflows();
}

function renderWorkflows() {
  const query = ($("#workflow-search").value || "").trim().toLowerCase();
  const rows = state.workflows.filter(item => (item.name + " " + item.path).toLowerCase().includes(query));
  const root = $("#workflow-list");
  root.replaceChildren();
  rows.forEach(item => {
    const card = node("article", "workflow-card");
    const head = node("div", "workflow-card-head");
    head.append(node("span", "workflow-icon", "⌘"), pill(item.state || "unknown", item.state === "active" ? "success" : "warning"));
    card.append(head, node("h3", "", item.name || "Workflow"), node("p", "repo-description", item.path || ""));
    const actions = node("div", "workflow-actions");
    const toggle = node("button", "small-action", item.state === "active" ? "Отключить" : "Включить");
    toggle.type = "button";
    toggle.addEventListener("click", () => toggleWorkflowAction(item));
    const dispatch = node("button", "small-action", "Запустить");
    dispatch.type = "button";
    dispatch.disabled = item.state !== "active";
    dispatch.addEventListener("click", () => {
      $("#dispatch-workflow").value = String(item.id);
      $("#dispatch-branch").focus();
    });
    const edit = node("button", "small-action", "Изменить YAML");
    edit.type = "button";
    edit.addEventListener("click", async () => {
      $("#workflow-editor-path").value = item.path || "";
      $("#workflow-change-title").value = "ci: update " + (item.name || "workflow");
      try { await loadWorkflowSource(item.path); }
      catch (error) { notify("Не удалось загрузить workflow: " + error.message, "error"); }
      $("#workflow-editor-content").focus();
    });
    actions.append(toggle, dispatch, edit);
    actions.append(safeLink(item.url, "GitHub ↗"));
    card.append(actions);
    root.append(card);
  });
  if (!rows.length) root.append(node("p", "empty-state", "Workflow не найдены."));
  $("#workflow-total").textContent = rows.length + " workflow";
  const select = $("#dispatch-workflow");
  select.replaceChildren();
  rows.forEach(item => {
    const option = node("option", "", item.name + " · " + item.state);
    option.value = String(item.id);
    option.disabled = item.state !== "active";
    select.append(option);
  });
}

async function toggleWorkflowAction(item) {
  const enabled = item.state !== "active";
  try {
    const result = await confirmedPost(
      enabled ? "Включить workflow?" : "Отключить workflow?",
      "Изменение состояния workflow " + item.name + ". Обязательные workflows SAM защищены серверной политикой.",
      enabled ? "Включить" : "Отключить", "/api/workflows/toggle",
      {repo: selectedRepo("#workflow-repo"), workflow_id: String(item.id), enabled},
      enabled ? "Workflow включён." : "Workflow отключён."
    );
    if (result) await loadWorkflows(selectedRepo("#workflow-repo"));
  } catch (error) { notify("Состояние workflow не изменено: " + error.message, "error"); }
}

async function dispatchWorkflowAction() {
  const repo = selectedRepo("#workflow-repo");
  const workflow_id = $("#dispatch-workflow").value;
  const branch = $("#dispatch-branch").value;
  let inputs;
  try { inputs = JSON.parse($("#dispatch-inputs").value || "{}"); }
  catch { notify("Inputs должны быть корректным JSON-объектом.", "error"); return; }
  const result = await confirmedPost(
    "Запустить workflow вручную?",
    "SAM проверил наличие workflow_dispatch в выбранном файле. GitHub создаст новый запуск в ветке " + branch + ".",
    "Запустить", "/api/workflows/dispatch",
    {repo, workflow_id, branch, inputs}, "Workflow dispatch отправлен."
  );
  if (result) { state.loaded.delete("runs"); await loadPage("runs"); }
}


async function loadWorkflowSource(pathValue) {
  const repo = selectedRepo("#workflow-repo");
  const path = pathValue || $("#workflow-editor-path").value.trim();
  if (!path) throw new Error("Укажите путь workflow YAML.");
  const result = await request("/api/workflows/source?repo=" + encodeURIComponent(repo) +
    "&path=" + encodeURIComponent(path));
  $("#workflow-editor-path").value = result.path;
  $("#workflow-editor-content").value = result.content;
  $("#workflow-change-title").value = $("#workflow-change-title").value.trim() ||
    "ci: update " + result.path.split("/").pop();
  $("#workflow-change-description").value = "";
  notify("Workflow загружен из " + result.branch + ".");
  return result;
}

async function saveWorkflowChangeAction() {
  const repo = selectedRepo("#workflow-repo");
  const path = $("#workflow-editor-path").value.trim();
  const title = $("#workflow-change-title").value.trim();
  const description = $("#workflow-change-description").value;
  const content = $("#workflow-editor-content").value;
  if (!path || !title || !content.trim()) throw new Error("Путь, заголовок и YAML содержимое обязательны.");
  const result = await confirmedPost(
    "Создать Draft PR с изменением workflow?",
    "SAM создаст новую ветку и Draft Pull Request для " + path + " в " + repo +
      ". Изменение не попадёт в default branch и не будет запущено автоматически.",
    "Создать Draft PR", "/api/workflows/change",
    {repo, path, title, description, content},
    "Draft PR для workflow создан."
  );
  if (result) {
    notify("Создан Draft PR #" + result.pull_request, "success");
    await loadWorkflows(repo);
  }
}

async function loadAccess(repo) {
  state.access = await request("/api/access?repo=" + encodeURIComponent(repo));
  renderAccess();
}

function renderAccess() {
  const data = state.access;
  if (!data) return;
  $("#access-settings-link").href = data.settings_url;
  $("#branch-rules-link").href = data.branch_rules_url;
  const rows = (data.collaborators || []).map(item => [
    item.login, item.type || "User", item.permission || "unknown"
  ]);
  $("#access-list").replaceChildren(rows.length ? makeTable(["Пользователь", "Тип", "Роль"], rows) :
    node("div", "empty-state", data.collaborators_error || "Список участников недоступен или пуст."));
  const root = $("#access-protection");
  root.replaceChildren();
  root.append(node("p", "hint", "Default branch: " + data.default_branch));
  root.append(node("p", "hint", "Права текущего GitHub-аккаунта: " + JSON.stringify(data.current_user_permissions)));
  if (data.branch_protection) {
    const protection = data.branch_protection;
    const required = protection.required_status_checks?.contexts || [];
    root.append(node("p", "hint", "Защита включена. Required status checks: " + (required.length ? required.join(", ") : "нет данных")));
    root.append(node("p", "hint", "Required reviews: " + (protection.required_pull_request_reviews?.required_approving_review_count ?? "не указано")));
  } else root.append(node("p", "hint", "Детали branch protection недоступны: " + (data.branch_protection_error || "не настроена или недостаточно прав.")));
  const rules = data.rulesets || [];
  root.append(node("h3", "subsection-title", "Repository rulesets"));
  root.append(rules.length ? makeTable(["ID", "Название", "Состояние", "Target"], rules.map(item => [
    item.id, item.name, item.enforcement, item.target
  ])) : node("p", "hint", data.rulesets_error || "Rulesets не обнаружены."));
}

async function accessUpdateAction() {
  const repo = selectedRepo("#access-repo");
  const username = $("#access-username").value.trim();
  const permission = $("#access-permission").value;
  const result = await confirmedPost(
    "Изменить доступ?",
    "GitHub отправит приглашение или установит роль " + permission + " для " + username + ". Роль admin недоступна в SAM.",
    "Сохранить доступ", "/api/access/update",
    {repo, username, permission}, "Изменение доступа отправлено."
  );
  if (result) await loadAccess(repo);
}

async function accessRemoveAction() {
  const repo = selectedRepo("#access-repo");
  const username = $("#access-remove-user").value.trim();
  const result = await confirmedPost(
    "Отозвать доступ?",
    "Пользователь " + username + " будет удалён из collaborators выбранного репозитория. Владелец репозитория и текущий оператор защищены.",
    "Отозвать", "/api/access/remove", {repo, username}, "Доступ отозван."
  );
  if (result) await loadAccess(repo);
}

async function loadDocs(repo) {
  const response = await request("/api/docs?repo=" + encodeURIComponent(repo));
  state.docs = response.items || [];
  renderDocs();
}

function renderDocs() {
  const query = ($("#docs-search").value || "").trim().toLowerCase();
  const rows = state.docs.filter(item => item.path.toLowerCase().includes(query));
  const root = $("#docs-list");
  root.replaceChildren();
  rows.forEach(item => {
    const row = node("div", "doc-row");
    const name = node("button", "doc-open", item.path);
    name.type = "button";
    name.addEventListener("click", () => loadDocument(item.path));
    row.append(name, node("small", "", humanBytes(item.size || 0)));
    root.append(row);
  });
  $("#docs-total").textContent = rows.length + " / " + state.docs.length;
  if (!rows.length) root.append(node("p", "empty-state", "Документы не найдены."));
}

async function loadDocument(path) {
  const repo = selectedRepo("#docs-repo");
  const document = await request("/api/docs/content?repo=" + encodeURIComponent(repo) + "&path=" + encodeURIComponent(path));
  state.currentDoc = document;
  $("#doc-path").value = document.path;
  $("#doc-title").value = "docs: update " + path.split("/").pop();
  $("#doc-content").value = document.content;
  notify("Документ загружен из " + document.branch + ".");
}

async function saveDocumentAction() {
  const repo = selectedRepo("#docs-repo");
  const path = $("#doc-path").value.trim();
  const title = $("#doc-title").value.trim();
  const description = $("#doc-description").value;
  const content = $("#doc-content").value;
  const result = await confirmedPost(
    "Создать PR с документацией?",
    "SAM создаст отдельную ветку, сохранит Markdown-файл и откроет Pull Request в default branch " +
      (state.overview?.repositories?.find(item => item.repository === repo)?.default_branch || "main") +
      ". Изменение не попадёт в основную ветку автоматически.",
    "Создать PR", "/api/docs/change",
    {repo, path, title, description, content}, "PR с документацией создан."
  );
  if (result) {
    notify("Документация отправлена в PR #" + result.pull_request, "success");
    await loadDocs(repo);
  }
}

async function loadAuditPage() {
  const [resources, events] = await Promise.all([
    request("/api/resources"), request("/api/audit/events")
  ]);
  const totals = resources.totals || {};
  const root = $("#resource-metrics");
  root.replaceChildren(
    renderMetric("РЕПОЗИТОРИИ", totals.repositories || 0, "в измерении"),
    renderMetric("РАЗМЕР РЕПОЗИТОРИЕВ", humanBytes((totals.repository_size_kib || 0) * 1024), "GitHub repository size"),
    renderMetric("ОТКРЫТЫЕ PR", totals.open_prs || 0, "текущий снимок"),
    renderMetric("АРТЕФАКТЫ", humanBytes(totals.artifact_bytes || 0), (totals.artifact_count || 0) + " артефактов")
  );
  $("#resource-note").textContent = resources.measurement_note || "";
  const rows = (resources.repositories || []).map(item => [
    item.repository, humanBytes((item.size_kib || 0) * 1024), item.open_prs,
    item.workflow_runs_sampled, shortDuration(item.workflow_wall_seconds_sampled),
    item.artifact_count, humanBytes(item.artifact_bytes), (item.errors || []).join("; ") || "—"
  ]);
  $("#resources-table").replaceChildren(makeTable(
    ["Репозиторий", "Размер", "PR", "Runs sample", "Wall time", "Артефакты", "Storage sample", "Ограничения"], rows
  ));
  renderAuditEvents(events.items || []);
}

function renderAuditEvents(events) {
  const rows = events.map(item => [
    item.created_at, item.actor, item.repository || "—", item.action, item.target
  ]);
  $("#audit-events").replaceChildren(rows.length ? makeTable(
    ["Время", "Оператор", "Репозиторий", "Действие", "Объект"], rows
  ) : node("div", "empty-state", "Локальный журнал SAM пока пуст."));
}

async function runLocalAudit() {
  const button = $("#audit-run");
  button.disabled = true;
  $("#audit-summary").textContent = "Выполняется read-only аудит локальных клонов...";
  try {
    const result = await request("/api/audit");
    const summary = result.summary || {};
    const root = $("#audit-summary");
    root.replaceChildren();
    root.append(node("p", "hint", "Сканирование: " + result.repos_root + " · " + (result.generated_at || "")));
    root.append(makeTable(["Показатель", "Значение"], [
      ["Репозитории в конфигурации", summary.configured_repositories],
      ["Локальные клоны", summary.cloned_repositories],
      ["Не клонированы локально", summary.repositories_not_cloned],
      ["Workflow-файлы", summary.workflow_files],
      ["Группы дубликатов workflow", summary.cross_repository_duplicate_groups]
    ]));
    const rows = (result.repositories || []).map(item => [
      item.repository, item.clone_status, item.workflow_count || 0,
      item.git?.branch_count ?? "—", item.git?.stale_branch_candidates?.length ?? "—",
      item.unpinned_action_ref_count || 0
    ]);
    root.append(makeTable(["Репозиторий", "Clone", "Workflows", "Ветки", "Stale candidates", "Unpinned refs"], rows));
    root.append(node("p", "hint", "Read-only: никаких веток, файлов, настроек и Git history не изменено."));
    notify("Аудит завершён.", "success");
  } catch (error) {
    $("#audit-summary").textContent = "Аудит недоступен: " + error.message;
    notify(error.message, "error");
  } finally { button.disabled = false; }
}


function csvValues(selector) {
  return $(selector).value.split(",").map(item => item.trim()).filter(Boolean);
}

async function updatePullMetadataAction() {
  const repo = selectedRepo("#pr-repo");
  const number = Number($("#pr-number").value);
  if (!Number.isInteger(number) || number < 1) throw new Error("Укажите корректный номер PR.");
  const title = $("#pr-title").value.trim();
  const body = $("#pr-body").value;
  const stateValue = $("#pr-state").value;
  const base = $("#pr-base").value.trim();
  const payload = {
    repo, pr_number: number,
    title: title || null, body: body.trim() ? body : null,
    state: stateValue || null, base: base || null
  };
  if (!payload.title && payload.body === null && !payload.state && !payload.base) {
    throw new Error("Нет изменений для сохранения.");
  }
  const changes = [
    payload.title ? "заголовок" : null,
    payload.body !== null ? "описание" : null,
    payload.state ? "статус " + payload.state : null,
    payload.base ? "base " + payload.base : null
  ].filter(Boolean).join(", ");
  const result = await confirmedPost(
    "Изменить Pull Request?",
    "GitHub обновит " + repo + " #" + number + ": " + changes + ". Слияние не выполняется.",
    "Сохранить", "/api/pulls/update", payload, "Pull Request обновлён."
  );
  if (result) {
    $("#pr-title").value = "";
    $("#pr-body").value = "";
    $("#pr-state").value = "";
    $("#pr-base").value = "";
    state.loaded.delete("pulls");
    await loadPage("pulls");
  }
}

async function changePullDraftAction(ready) {
  const repo = selectedRepo("#pr-repo");
  const number = Number($("#pr-number").value);
  if (!Number.isInteger(number) || number < 1) throw new Error("Укажите корректный номер PR.");
  const result = await confirmedPost(
    ready ? "Отметить PR как готовый?" : "Вернуть PR в Draft?",
    ready ? "GitHub переведёт pull request из Draft в Ready for review." :
      "GitHub переведёт pull request обратно в Draft. Это не закрывает PR.",
    ready ? "Mark ready" : "Convert to draft",
    "/api/pulls/draft", {repo, pr_number: number, ready},
    ready ? "PR отмечен готовым." : "PR переведён в Draft."
  );
  if (result) {
    state.loaded.delete("pulls");
    await loadPage("pulls");
  }
}

async function createIssueAction() {
  const repo = selectedRepo("#issue-create-repo");
  const title = $("#issue-create-title").value.trim();
  const body = $("#issue-create-body").value;
  const labels = csvValues("#issue-create-labels");
  const assignees = csvValues("#issue-create-assignees");
  if (!title) throw new Error("Введите заголовок задачи.");
  const result = await confirmedPost(
    "Создать Issue?",
    "GitHub создаст новую задачу в " + repo + " с указанными описанием, метками и ответственными.",
    "Создать Issue", "/api/issues/create",
    {repo, title, body, labels, assignees}, "Issue создана."
  );
  if (result) {
    $("#issue-create-title").value = "";
    $("#issue-create-body").value = "";
    $("#issue-create-labels").value = "";
    $("#issue-create-assignees").value = "";
    notify("Создана задача #" + result.number, "success");
    state.loaded.delete("issues");
    await loadPage("issues");
  }
}

async function updateIssueAction() {
  const repo = selectedRepo("#issue-edit-repo");
  const number = Number($("#issue-edit-number").value);
  if (!Number.isInteger(number) || number < 1) throw new Error("Укажите корректный номер Issue.");
  const title = $("#issue-edit-title").value.trim();
  const body = $("#issue-edit-body").value;
  const stateValue = $("#issue-edit-state").value;
  const labelsText = $("#issue-edit-labels").value.trim();
  const assigneesText = $("#issue-edit-assignees").value.trim();
  const labels = labelsText ? labelsText.split(",").map(item => item.trim()).filter(Boolean) : null;
  const assignees = assigneesText ? assigneesText.split(",").map(item => item.trim()).filter(Boolean) : null;
  const payload = {
    repo, issue_number: number,
    title: title || null, body: body.trim() ? body : null,
    state: stateValue || null, labels, assignees
  };
  if (!payload.title && payload.body === null && !payload.state && labels === null && assignees === null) {
    throw new Error("Нет изменений для сохранения.");
  }
  const result = await confirmedPost(
    "Обновить Issue?",
    "GitHub обновит метаданные задачи #" + number + ". Полные списки меток и assignees заменяются только тогда, когда поля заполнены.",
    "Обновить", "/api/issues/update", payload, "Issue обновлена."
  );
  if (result) {
    $("#issue-edit-title").value = "";
    $("#issue-edit-body").value = "";
    $("#issue-edit-state").value = "";
    $("#issue-edit-labels").value = "";
    $("#issue-edit-assignees").value = "";
    state.loaded.delete("issues");
    await loadPage("issues");
  }
}

async function commentIssueAction() {
  const repo = selectedRepo("#issue-edit-repo");
  const number = Number($("#issue-edit-number").value);
  const body = $("#issue-comment-body").value;
  if (!Number.isInteger(number) || number < 1) throw new Error("Укажите корректный номер Issue или PR.");
  const result = await confirmedPost(
    "Добавить комментарий?",
    "Комментарий будет опубликован в GitHub в открытой задаче или pull request #" + number + ".",
    "Добавить комментарий", "/api/issues/comment",
    {repo, issue_number: number, body}, "Комментарий добавлен."
  );
  if (result) $("#issue-comment-body").value = "";
}


async function createDraftReleaseAction() {
  const repo = selectedRepo("#release-repo");
  const tag = $("#release-tag").value.trim();
  const name = $("#release-name").value.trim();
  const body = $("#release-notes").value;
  const prerelease = $("#release-prerelease").checked;
  if (!tag) throw new Error("Укажите тег релиза.");
  const result = await confirmedPost(
    "Создать draft release?",
    "GitHub подготовит черновик выпуска " + tag + " в " + repo + ". Публичная публикация не выполняется.",
    "Создать draft", "/api/releases/create-draft",
    {repo, tag, name, body, prerelease}, "Draft release создан."
  );
  if (result) {
    $("#release-tag").value = "";
    $("#release-name").value = "";
    $("#release-notes").value = "";
    $("#release-prerelease").checked = false;
    state.loaded.delete("releases");
    await loadPage("releases");
  }
}

async function publishReleaseAction(item) {
  const repo = repoName(item);
  const accepted = await confirmAction(
    "Опубликовать release?",
    "Draft release " + (item.tag_name || item.name) + " в " + repo + " станет опубликованным и видимым как выпуск проекта.",
    "Опубликовать"
  );
  if (!accepted) return;
  try {
    await postAction("/api/releases/publish", {repo, release_id: String(item.id)});
    notify("Release опубликован.", "success");
    state.loaded.delete("releases");
    await loadPage("releases");
  } catch (error) { notify("Не удалось опубликовать release: " + error.message, "error"); }
}

function wire() {
  $$(".nav-item").forEach(button => button.addEventListener("click", () => showPage(button.dataset.page)));
  $$("[data-open]").forEach(button => button.addEventListener("click", () => showPage(button.dataset.open)));
  $("#refresh-button").addEventListener("click", refreshCurrent);
  $("#system-refresh").addEventListener("click", async () => { await renderSystem(); updateTime(); });
  $("#dry-run-button").addEventListener("click", runDryRun);
  $("#request-queue-button").addEventListener("click", requestAutoMerge);
  $("#repo-search").addEventListener("input", renderRepoGrid);
  $("#pull-search").addEventListener("input", renderPulls);
  $("#pull-filter").addEventListener("change", renderPulls);
  $("#pr-update").addEventListener("click", () => updatePullMetadataAction().catch(error => notify(error.message, "error")));
  $("#pr-ready").addEventListener("click", () => changePullDraftAction(true).catch(error => notify(error.message, "error")));
  $("#pr-draft").addEventListener("click", () => changePullDraftAction(false).catch(error => notify(error.message, "error")));
  $("#issue-create").addEventListener("click", () => createIssueAction().catch(error => notify(error.message, "error")));
  $("#issue-update").addEventListener("click", () => updateIssueAction().catch(error => notify(error.message, "error")));
  $("#issue-comment").addEventListener("click", () => commentIssueAction().catch(error => notify(error.message, "error")));
  $("#run-search").addEventListener("input", renderRuns);
  $("#run-filter").addEventListener("change", renderRuns);
  $("#issue-search").addEventListener("input", renderIssues);
  $("#release-search").addEventListener("input", renderReleases);
  $("#release-create").addEventListener("click", () => createDraftReleaseAction().catch(error => notify(error.message, "error")));

  $("#branch-repo").addEventListener("change", () => loadBranches(selectedRepo("#branch-repo")).catch(error => notify(error.message, "error")));
  $("#branch-search").addEventListener("input", renderBranches);
  $("#branch-refresh").addEventListener("click", () => loadBranches(selectedRepo("#branch-repo")).catch(error => notify(error.message, "error")));
  $("#branch-create").addEventListener("click", () => createBranchAction().catch(error => notify(error.message, "error")));
  $("#branch-compare").addEventListener("click", compareBranchesAction);

  $("#review-load").addEventListener("click", () => loadReviewDetails().catch(error => notify(error.message, "error")));
  $("#review-submit").addEventListener("click", () => submitReviewAction().catch(error => notify(error.message, "error")));
  $("#review-request").addEventListener("click", () => requestReviewersAction().catch(error => notify(error.message, "error")));
  $("#review-remove-request").addEventListener("click", () => removeReviewRequestsAction().catch(error => notify(error.message, "error")));

  $("#workflow-repo").addEventListener("change", async () => {
    try { const repo = selectedRepo("#workflow-repo"); await Promise.all([loadWorkflows(repo), loadBranches(repo)]); }
    catch (error) { notify(error.message, "error"); }
  });
  $("#workflow-search").addEventListener("input", renderWorkflows);
  $("#workflow-dispatch").addEventListener("click", () => dispatchWorkflowAction().catch(error => notify(error.message, "error")));
  $("#workflow-editor-load").addEventListener("click", () => loadWorkflowSource().catch(error => notify(error.message, "error")));
  $("#workflow-change-pr").addEventListener("click", () => saveWorkflowChangeAction().catch(error => notify(error.message, "error")));

  $("#access-repo").addEventListener("change", () => loadAccess(selectedRepo("#access-repo")).catch(error => notify(error.message, "error")));
  $("#access-refresh").addEventListener("click", () => loadAccess(selectedRepo("#access-repo")).catch(error => notify(error.message, "error")));
  $("#access-update").addEventListener("click", () => accessUpdateAction().catch(error => notify(error.message, "error")));
  $("#access-remove").addEventListener("click", () => accessRemoveAction().catch(error => notify(error.message, "error")));

  $("#docs-repo").addEventListener("change", () => loadDocs(selectedRepo("#docs-repo")).catch(error => notify(error.message, "error")));
  $("#docs-search").addEventListener("input", renderDocs);
  $("#docs-refresh").addEventListener("click", () => loadDocs(selectedRepo("#docs-repo")).catch(error => notify(error.message, "error")));
  $("#doc-submit").addEventListener("click", () => saveDocumentAction().catch(error => notify(error.message, "error")));

  $("#resources-refresh").addEventListener("click", () => loadAuditPage().catch(error => notify(error.message, "error")));
  $("#events-refresh").addEventListener("click", async () => {
    try { const events = await request("/api/audit/events"); renderAuditEvents(events.items || []); }
    catch (error) { notify(error.message, "error"); }
  });
  $("#audit-run").addEventListener("click", runLocalAudit);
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
