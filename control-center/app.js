const $ = (selector, root = document) => root.querySelector(selector);
const escapeHTML = value => String(value == null ? "" : value).replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));
const NAV = [
  { id: "home", icon: "⌂", label: "Главная", hint: "Сводка продукта" },
  { id: "workspace", icon: "▦", label: "Рабочее пространство", hint: "Каталог и системы" },
  { id: "inspector", icon: "⌖", label: "Инспектор", hint: "Карточка компонента" },
  { id: "analytics", icon: "◌", label: "Аналитика", hint: "Состав каталога" },
  { id: "inventory", icon: "▤", label: "Таблица инвентаря", hint: "Полный реестр" },
  { id: "saved", icon: "☆", label: "Избранное", hint: "Сохранённые элементы" },
  { id: "settings", icon: "⚙", label: "Настройки", hint: "Вид и поведение" }
];
const PAGE_META = Object.fromEntries(NAV.map(item => [item.id, item]));
const STATUS = {
  primary: { label: "Основной", className: "status-primary", note: "Основной слой каталога" },
  host: { label: "Host-приложение", className: "status-host", note: "Приложение для host-среды" },
  partial: { label: "Частично", className: "status-partial", note: "Частичная реализация / прототип" },
  docs: { label: "Документация", className: "status-docs", note: "Контракт или описание" },
  tool: { label: "Инструмент", className: "status-tool", note: "Инженерный инструмент" }
};
const STATUS_ORDER = ["primary", "host", "partial", "docs", "tool"];
const STATUS_COLORS = {
  primary: "var(--accent)", host: "var(--good)", partial: "var(--warn)",
  docs: "var(--muted-strong)", tool: "var(--info)"
};

let catalog = null;
let page = "home";
let selectedKey = "";
let groupFilter = "all";
let workspaceQuery = "";
let inventoryQuery = "";
let sortKey = "name";
let sortDirection = 1;
let viewMode = "grid";
let onboardingStep = 0;
let preferences = { theme: "dark", density: "comfortable", reduceMotion: false };
let favorites = [];
let storeKey = "";

function readStorage(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch (_) { return fallback; }
}
function writeStorage(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch (_) { /* Private browsing may disable storage. */ }
}
function items() {
  if (!catalog) return [];
  return catalog.groups.flatMap(group => (group.items || []).map(item => ({
    ...item, groupId: group.id, groupTitle: group.title,
    key: group.id + "::" + item.path
  })));
}
function findItem(key) { return items().find(item => item.key === key) || null; }
function statusInfo(status) { return STATUS[status] || { label: "В каталоге", className: "status-docs", note: "Статус не указан" }; }
function statusPill(status) {
  const info = statusInfo(status);
  return '<span class="status-pill ' + info.className + '"><i></i>' + escapeHTML(info.label) + '</span>';
}
function isFile(path) {
  return /\.[a-z0-9][a-z0-9._-]*$/i.test(path) || path === "CMakeLists.txt" || path === "Makefile";
}
function pathUrl(path) {
  const kind = isFile(path) ? "blob" : "tree";
  const encoded = String(path).split("/").map(encodeURIComponent).join("/");
  return catalog.links.repo + "/" + kind + "/main/" + encoded;
}
function setPage(nextPage, updateHash = true) {
  if (!PAGE_META[nextPage]) return;
  page = nextPage;
  closeDialog();
  if (updateHash && location.hash !== "#" + nextPage) history.replaceState(null, "", "#" + nextPage);
  $("#sidebar").classList.remove("open");
  $("#workspace-popover").hidden = true;
  $("#more-menu").hidden = true;
  render();
}
function totalByStatus(status) { return items().filter(item => item.status === status).length; }
function groupTotal(group) { return (group.items || []).length; }
function toast(message, type = "normal") {
  const stack = $("#toast-stack");
  const node = document.createElement("div");
  node.className = "toast " + (type === "success" ? "toast-success" : "");
  node.innerHTML = '<span class="toast-mark">' + (type === "success" ? "✓" : "•") + '</span><span>' + escapeHTML(message) + '</span>';
  stack.append(node);
  window.setTimeout(() => node.remove(), 3200);
}
function applyPreferences() {
  document.documentElement.dataset.theme = preferences.theme === "light" ? "light" : "dark";
  document.body.classList.toggle("dense", preferences.density === "compact");
  document.body.classList.toggle("reduce-motion", !!preferences.reduceMotion);
}
function persistPreferences() { writeStorage(storeKey + ".preferences", preferences); }
function renderSidebar() {
  $("#brand-product").textContent = catalog.product.toUpperCase();
  $("#sidebar-repo").href = catalog.links.repo;
  $("#side-nav").innerHTML = NAV.map(item =>
    '<button class="nav-link ' + (page === item.id ? "active" : "") + '" type="button" data-page="' + item.id + '" ' +
    (page === item.id ? 'aria-current="page"' : "") + '><span class="nav-icon">' + item.icon +
    '</span><span class="nav-copy"><b>' + item.label + '</b><small>' + item.hint + '</small></span>' +
    (item.id === "saved" && favorites.length ? '<em>' + favorites.length + '</em>' : '') + '</button>'
  ).join("");
  const total = items().length;
  $("#sidebar-status").innerHTML =
    '<div class="sidebar-status-head"><span class="pulse"></span><span>КАТАЛОГ ЗАГРУЖЕН</span></div>' +
    '<strong>' + total + ' <small>элементов</small></strong>' +
    '<span class="sidebar-status-note">Локальная сводка · без CI-подключения</span>';
}
function render() {
  if (!catalog) return;
  renderSidebar();
  const meta = PAGE_META[page] || PAGE_META.home;
  $("#breadcrumbs").textContent = "WORKSPACE / " + meta.label.toUpperCase();
  $("#top-context").textContent = catalog.product + " · " + meta.hint;
  $("#screen").innerHTML = ({
    home: renderHome,
    workspace: renderWorkspace,
    inspector: renderInspector,
    analytics: renderAnalytics,
    inventory: renderInventory,
    saved: renderSaved,
    settings: renderSettings
  }[page] || renderHome)();
  if (page === "workspace") renderWorkspaceResults();
  if (page === "inventory") renderInventoryRows();
}
function sectionHeading(eyebrow, title, text, extra = "") {
  return '<div class="page-heading"><div><p class="eyebrow">' + escapeHTML(eyebrow) +
    '</p><h1>' + escapeHTML(title) + '</h1><p class="page-description">' + escapeHTML(text) +
    '</p></div>' + extra + '</div>';
}
function statCard(icon, value, label, foot) {
  return '<article class="metric-card"><div class="metric-top"><span class="metric-icon">' + icon +
    '</span><span class="metric-label">' + escapeHTML(label) + '</span></div><strong>' +
    escapeHTML(value) + '</strong><small>' + escapeHTML(foot) + '</small></article>';
}
function distribution() {
  const total = items().length || 1;
  return STATUS_ORDER.map(status => ({ status, count: totalByStatus(status), pct: Math.round(totalByStatus(status) / total * 100) }));
}
function barRows(rows, labelKey, valueKey, maxValue) {
  return rows.map(row => {
    const width = Math.round((row[valueKey] / (maxValue || 1)) * 100);
    return '<div class="bar-row"><div class="bar-label"><span>' + escapeHTML(row[labelKey]) +
      '</span><b>' + row[valueKey] + '</b></div><div class="bar-track"><span style="width:' + width +
      '%"></span></div></div>';
  }).join("");
}
function statusBars() {
  const rows = distribution().filter(row => row.count > 0);
  return rows.map(row => '<div class="status-line"><div class="status-line-name"><i style="background:' +
    STATUS_COLORS[row.status] + '"></i><span>' + escapeHTML(statusInfo(row.status).label) +
    '</span><b>' + row.count + '</b></div><div class="status-line-track"><span style="width:' + row.pct +
    '%;background:' + STATUS_COLORS[row.status] + '"></span></div></div>').join("");
}
function renderHome() {
  const all = items();
  const apps = (catalog.groups.find(group => group.id === "apps") || { items: [] }).items.length;
  const focus = catalog.mainApplication;
  const firstItems = all.slice(0, 4);
  const groupRows = catalog.groups.map(group => ({ label: group.title, count: groupTotal(group) }));
  return '<section class="hero-panel">' +
    '<div class="hero-copy"><p class="eyebrow"><span class="live-dot"></span> PRODUCT WORKSPACE <span class="eyebrow-divider">/</span> ' +
    escapeHTML(catalog.repo) + '</p><p class="hero-kicker">' + escapeHTML(catalog.product) + '</p>' +
    '<h1>' + escapeHTML(catalog.center) + '</h1><p class="hero-tagline">' + escapeHTML(catalog.tagline) +
    '</p><p class="hero-description">' + escapeHTML(catalog.description) + '</p>' +
    '<div class="hero-actions"><button class="button-primary" type="button" data-action="open-primary">Открыть главное приложение <span>↗</span></button>' +
    '<button class="button-secondary" type="button" data-page="workspace">Исследовать системы <span>→</span></button></div></div>' +
    '<div class="hero-art" aria-hidden="true"><div class="art-orbit orbit-one"></div><div class="art-orbit orbit-two"></div>' +
    '<div class="art-core"><span>V</span></div><div class="art-caption">IVHS<br>PRODUCT SYSTEM</div><div class="art-axis"></div></div>' +
    '<div class="hero-index"><span>01</span><span>PRODUCT OVERVIEW</span><span>LOCAL SNAPSHOT</span></div></section>' +
    '<div class="metric-grid">' +
    statCard("▦", String(all.length), "Элементов каталога", "По данным control-center/catalog.json") +
    statCard("⌘", String(catalog.groups.length), "Системных слоёв", "Группы и домены продукта") +
    statCard("◈", String(apps), "Приложений", "В разделе системных приложений") +
    statCard("☆", String(favorites.length), "Избранное", "Сохранено в этом браузере") +
    '</div>' +
    '<div class="home-grid">' +
    '<section class="surface-panel primary-panel"><div class="panel-head"><div><p class="eyebrow">PRIMARY APPLICATION</p><h2>' +
    escapeHTML(focus.name) + '</h2></div>' + statusPill(focus.status) + '</div><p class="panel-description">' +
    escapeHTML(focus.role) + '</p><div class="path-row"><span>ENTRY POINT</span><code>' + escapeHTML(focus.path) +
    '</code><button type="button" class="mini-action" data-action="copy-primary" title="Скопировать путь">⧉</button></div>' +
    '<div class="panel-foot"><span class="muted-caption">Роль и статус взяты из каталога проекта</span><button type="button" class="text-action" data-action="open-primary">Открыть точку входа ↗</button></div></section>' +
    '<section class="surface-panel composition-panel"><div class="panel-head"><div><p class="eyebrow">CATALOGUE COMPOSITION</p><h2>Состав системы</h2></div><span class="panel-index">A / 01</span></div>' +
    '<div class="composition-total"><strong>' + all.length + '</strong><span>учтённых компонентов</span></div>' +
    '<div class="status-bars">' + statusBars() + '</div><p class="chart-note">Распределение статусов каталога. Не является оценкой готовности или live-статусом CI.</p></section>' +
    '</div>' +
    '<div class="lower-grid"><section class="surface-panel"><div class="panel-head"><div><p class="eyebrow">SYSTEM MAP</p><h2>Рабочие области</h2></div><button class="text-action" type="button" data-page="workspace">Весь каталог →</button></div>' +
    '<div class="domain-list">' + groupRows.map((row, index) => '<button class="domain-row" type="button" data-page="workspace" data-group="' +
      escapeHTML(catalog.groups[index].id) + '"><span class="domain-number">0' + (index + 1) +
      '</span><span class="domain-name">' + escapeHTML(row.label) + '</span><span class="domain-count">' +
      row.count + ' ITEMS</span><span class="domain-arrow">↗</span></button>').join("") + '</div></section>' +
    '<section class="surface-panel quick-panel"><div class="panel-head"><div><p class="eyebrow">ENGINEERING DESK</p><h2>Быстрый доступ</h2></div><span class="panel-index">B / 02</span></div>' +
    '<div class="quick-links"><a href="' + escapeHTML(catalog.links.readme) + '" target="_blank" rel="noreferrer"><span>01</span><b>README</b><i>↗</i></a>' +
    '<a href="' + escapeHTML(catalog.links.architecture) + '" target="_blank" rel="noreferrer"><span>02</span><b>Архитектура</b><i>↗</i></a>' +
    '<a href="' + escapeHTML(catalog.links.actions) + '" target="_blank" rel="noreferrer"><span>03</span><b>CI / Actions</b><i>↗</i></a>' +
    '<a href="' + escapeHTML(catalog.links.security) + '" target="_blank" rel="noreferrer"><span>04</span><b>Безопасность</b><i>↗</i></a></div></section></div>' +
    '<section class="surface-panel recently-panel"><div class="panel-head"><div><p class="eyebrow">PICK UP WHERE YOU LEFT OFF</p><h2>Изучить компоненты</h2></div><button class="text-action" type="button" data-page="workspace">Открыть workspace →</button></div>' +
    '<div class="recent-grid">' + firstItems.map(item => componentCard(item)).join("") + '</div></section>';
}
function componentCard(item) {
  return '<article class="component-card"><div class="component-card-top"><span class="component-group">' +
    escapeHTML(item.groupTitle) + '</span>' + statusPill(item.status) + '</div><h3>' + escapeHTML(item.name) +
    '</h3><p>' + escapeHTML(item.detail) + '</p><div class="component-card-bottom"><code>' +
    escapeHTML(item.path) + '</code><button type="button" data-inspect="' + escapeHTML(item.key) +
    '" aria-label="Открыть инспектор компонента">↗</button></div></article>';
}
function renderWorkspace() {
  const groupButtons = [{ id: "all", title: "Все" }].concat(catalog.groups.map(group => ({ id: group.id, title: group.title })));
  return sectionHeading("SYSTEM MAP / WORKSPACE", "Рабочее пространство", "Каталог приложений, систем, фреймворков и инженерных слоёв. Выберите компонент, чтобы открыть его инспектор.",
    '<button class="button-secondary" type="button" data-action="quick-actions">Быстрые действия <span>⌘</span></button>') +
    '<div class="workspace-toolbar"><label class="search-field"><span>⌕</span><input id="catalog-search" type="search" value="' +
    escapeHTML(workspaceQuery) + '" placeholder="Найти приложение, модуль или путь…" autocomplete="off"><kbd>/</kbd></label>' +
    '<div class="view-switch"><button type="button" data-action="view-grid" class="' + (viewMode === "grid" ? "active" : "") + '" aria-label="Карточки">▦</button>' +
    '<button type="button" data-action="view-list" class="' + (viewMode === "list" ? "active" : "") + '" aria-label="Список">☷</button></div></div>' +
    '<div class="filter-row" id="group-filters">' + groupButtons.map(group =>
      '<button class="filter-chip ' + (groupFilter === group.id ? "active" : "") + '" type="button" data-group="' +
      escapeHTML(group.id) + '">' + escapeHTML(group.title) + '</button>'
    ).join("") + '</div><div class="results-line"><span id="workspace-count"></span><span>Нажмите на карточку, чтобы посмотреть детали</span></div>' +
    '<div class="component-grid ' + (viewMode === "list" ? "list-mode" : "") + '" id="workspace-results"></div>';
}
function renderWorkspaceResults() {
  const root = $("#workspace-results");
  if (!root) return;
  const query = workspaceQuery.trim().toLowerCase();
  const list = items().filter(item => (groupFilter === "all" || item.groupId === groupFilter) &&
    (!query || [item.name, item.detail, item.path, item.groupTitle].join(" ").toLowerCase().includes(query)));
  root.classList.toggle("list-mode", viewMode === "list");
  root.innerHTML = list.length ? list.map(item => componentCard(item)).join("") :
    '<div class="empty-state"><div class="empty-visual">⌕</div><p class="eyebrow">NO MATCHING COMPONENTS</p><h2>Ничего не найдено</h2><p>Измените запрос или выберите другой системный слой.</p><button class="button-secondary" type="button" data-action="clear-workspace-search">Сбросить фильтры</button></div>';
  $("#workspace-count").textContent = list.length + " ИЗ " + items().length + " КОМПОНЕНТОВ";
}
function renderInspector() {
  const all = items();
  const selected = findItem(selectedKey) || all[0] || null;
  if (!selected) return '<div class="empty-state"><div class="empty-visual">⌖</div><h2>Инспектор пока пуст</h2><p>В каталоге нет элементов для анализа.</p></div>';
  selectedKey = selected.key;
  const others = all.filter(item => item.key !== selected.key).slice(0, 8);
  return sectionHeading("COMPONENT INSPECTOR / DETAIL VIEW", "Инспектор", "Проверяйте назначение, путь, слой и статус выбранного элемента. Инспектор показывает сведения из каталога, а не выполняет компонент.",
    '<button class="button-secondary" type="button" data-page="workspace">← К каталогу</button>') +
    '<div class="inspector-layout"><aside class="inspector-rail"><p class="eyebrow">COMPONENT SELECTION</p><div class="inspector-choices">' +
    all.map(item => '<button type="button" class="inspector-choice ' + (item.key === selected.key ? "active" : "") +
      '" data-inspect="' + escapeHTML(item.key) + '"><span>' + escapeHTML(item.name) + '</span><small>' +
      escapeHTML(item.groupTitle) + '</small></button>').join("") + '</div></aside>' +
    '<section class="surface-panel inspector-main"><div class="inspector-top"><span class="component-group">' +
    escapeHTML(selected.groupTitle) + '</span>' + statusPill(selected.status) + '</div><p class="inspector-overline">SELECTED COMPONENT</p>' +
    '<h2>' + escapeHTML(selected.name) + '</h2><p class="inspector-description">' + escapeHTML(selected.detail) + '</p>' +
    '<div class="inspector-field"><label>REPOSITORY PATH</label><div class="path-field"><code>' +
    escapeHTML(selected.path) + '</code><button type="button" data-action="copy-selected" title="Скопировать путь">⧉</button></div></div>' +
    '<div class="inspector-facts"><div><label>СИСТЕМНЫЙ СЛОЙ</label><strong>' + escapeHTML(selected.groupTitle) +
    '</strong></div><div><label>ТИП ЗАПИСИ</label><strong>' + (isFile(selected.path) ? "Файл / точка входа" : "Каталог / подсистема") +
    '</strong></div><div><label>КАТАЛОЖНЫЙ СТАТУС</label><strong>' + escapeHTML(statusInfo(selected.status).label) +
    '</strong></div><div><label>ИСТОЧНИК</label><strong>control-center/catalog.json</strong></div></div>' +
    '<div class="inspector-actions"><a class="button-primary link-button" href="' + escapeHTML(pathUrl(selected.path)) +
    '" target="_blank" rel="noreferrer">Открыть в GitHub ↗</a><button class="button-secondary" type="button" data-action="save-selected">' +
    (favorites.includes(selected.key) ? "★ В избранном" : "☆ Сохранить в избранное") + '</button></div>' +
    '<p class="inspector-note">Сведения отражают описание и статус, заданные в каталоге проекта. Они не подтверждают успешную сборку, запуск или производственную готовность.</p></section>' +
    '<aside class="inspector-related"><p class="eyebrow">RELATED COMPONENTS</p><h3>В этом каталоге</h3>' +
    (others.length ? others.map(item => '<button class="related-item" type="button" data-inspect="' + escapeHTML(item.key) +
      '"><span>' + escapeHTML(item.name) + '</span><small>' + escapeHTML(item.groupTitle) + '</small><i>↗</i></button>').join("") :
      '<p class="muted-copy">Связанных элементов пока нет.</p>') + '</aside></div>';
}
function chartGradient() {
  const rows = distribution().filter(row => row.count > 0);
  let cursor = 0;
  const parts = rows.map(row => {
    const start = cursor;
    cursor += row.count / Math.max(items().length, 1) * 100;
    return STATUS_COLORS[row.status] + " " + start + "% " + cursor + "%";
  });
  return parts.length ? "conic-gradient(" + parts.join(",") + ")" : "conic-gradient(var(--border) 0 100%)";
}
function renderAnalytics() {
  const groups = catalog.groups.map(group => ({ label: group.title, count: groupTotal(group) }));
  const maxGroup = Math.max(1, ...groups.map(row => row.count));
  const statusTotal = items().length;
  return sectionHeading("CATALOGUE INTELLIGENCE / SNAPSHOT", "Аналитика", "Структура проекта в разрезе групп и объявленных статусов. Все значения рассчитаны из каталога на текущей странице; временные ряды CI и runtime-телеметрия не подключены.") +
    '<div class="analytics-grid"><section class="surface-panel chart-panel"><div class="panel-head"><div><p class="eyebrow">LAYER DISTRIBUTION</p><h2>Компоненты по слоям</h2></div><span class="panel-index">01</span></div>' +
    '<div class="layer-chart">' + barRows(groups, "label", "count", maxGroup) + '</div><p class="chart-note">Количество записей в каждой каталожной группе.</p></section>' +
    '<section class="surface-panel chart-panel"><div class="panel-head"><div><p class="eyebrow">STATUS MIX</p><h2>Состав статусов</h2></div><span class="panel-index">02</span></div>' +
    '<div class="donut-layout"><div class="donut" style="background:' + chartGradient() + '"><div><strong>' + statusTotal +
    '</strong><small>ITEMS</small></div></div><div class="donut-legend">' + distribution().filter(row => row.count > 0).map(row =>
      '<div><i style="background:' + STATUS_COLORS[row.status] + '"></i><span>' + escapeHTML(statusInfo(row.status).label) +
      '</span><b>' + row.count + '</b></div>').join("") + '</div></div><p class="chart-note">Статусы — описательные метки каталога, а не автоматический аудит качества.</p></section></div>' +
    '<section class="surface-panel analytics-summary"><div><p class="eyebrow">PROJECT SNAPSHOT</p><h2>Сводные показатели</h2><p>Срез по текущему составу каталога.</p></div>' +
    '<div class="summary-stats"><div><strong>' + catalog.groups.length + '</strong><span>Групп</span></div><div><strong>' + statusTotal +
    '</strong><span>Компонентов</span></div><div><strong>' + totalByStatus("partial") + '</strong><span>Частичных записей</span></div><div><strong>' +
    favorites.length + '</strong><span>Локальных закладок</span></div></div></section>' +
    '<div class="notice-strip"><span>i</span><p><b>Корректная интерпретация:</b> панель анализирует каталог, который хранится в Git. Она не подменяет CI, тестовые отчёты, runtime-профили или независимый release-аудит.</p></div>';
}
function renderInventory() {
  return sectionHeading("SYSTEM INVENTORY / TABLE VIEW", "Таблица инвентаря", "Полный реестр элементов с сортировкой, поиском и экспортом CSV. Изменения таблицы не меняют исходные файлы репозитория.",
    '<button class="button-primary" type="button" data-action="export-csv">Экспорт CSV <span>↓</span></button>') +
    '<div class="inventory-toolbar"><label class="search-field"><span>⌕</span><input id="inventory-search" type="search" value="' +
    escapeHTML(inventoryQuery) + '" placeholder="Фильтр по имени, слою, пути или статусу…"></label><span id="inventory-count" class="muted-caption"></span></div>' +
    '<div class="table-wrap"><table class="inventory-table"><thead><tr><th><button data-sort="name">КОМПОНЕНТ ↕</button></th><th><button data-sort="groupTitle">СЛОЙ ↕</button></th><th><button data-sort="status">СТАТУС ↕</button></th><th><button data-sort="path">ПУТЬ ↕</button></th><th></th></tr></thead><tbody id="inventory-rows"></tbody></table></div>' +
    '<p class="table-footnote">Источник: ' + escapeHTML(catalog.repo) + ' · control-center/catalog.json</p>';
}
function renderInventoryRows() {
  const root = $("#inventory-rows");
  if (!root) return;
  const query = inventoryQuery.trim().toLowerCase();
  const result = items().filter(item => [item.name, item.groupTitle, item.path, statusInfo(item.status).label, item.detail].join(" ").toLowerCase().includes(query));
  result.sort((a, b) => String(a[sortKey] || "").localeCompare(String(b[sortKey] || ""), "ru") * sortDirection);
  root.innerHTML = result.length ? result.map(item =>
    '<tr><td><button class="table-name" type="button" data-inspect="' + escapeHTML(item.key) + '">' +
    escapeHTML(item.name) + '<small>' + escapeHTML(item.detail) + '</small></button></td><td>' +
    escapeHTML(item.groupTitle) + '</td><td>' + statusPill(item.status) + '</td><td><code>' +
    escapeHTML(item.path) + '</code></td><td><button class="table-open" type="button" data-inspect="' +
    escapeHTML(item.key) + '" aria-label="Инспектировать">↗</button></td></tr>'
  ).join("") : '<tr><td colspan="5"><div class="table-empty"><span>⌕</span><b>Совпадений нет</b><small>Попробуйте другой запрос.</small></div></td></tr>';
  $("#inventory-count").textContent = result.length + " / " + items().length + " ЗАПИСЕЙ";
}
function renderSaved() {
  const saved = favorites.map(findItem).filter(Boolean);
  return sectionHeading("PERSONAL COLLECTION / LOCAL ONLY", "Избранное", "Сохранённые элементы доступны в этом браузере и не изменяют репозиторий.") +
    (saved.length ? '<div class="saved-toolbar"><span class="muted-caption">' + saved.length +
      ' СОХРАНЁННЫХ ЭЛЕМЕНТОВ</span><button class="text-action" type="button" data-action="clear-favorites">Очистить список</button></div>' +
      '<div class="component-grid">' + saved.map(item => componentCard(item)).join("") + '</div>' :
      '<div class="empty-state saved-empty"><div class="empty-visual">☆</div><p class="eyebrow">YOUR COLLECTION</p><h2>Здесь пока пусто</h2><p>Сохраняйте важные приложения, контракты и подсистемы из рабочего пространства.</p><button class="button-primary" type="button" data-page="workspace">Открыть каталог <span>→</span></button></div>');
}
function settingRow(title, description, control) {
  return '<div class="setting-row"><div><b>' + escapeHTML(title) + '</b><p>' + escapeHTML(description) +
    '</p></div>' + control + '</div>';
}
function renderSettings() {
  return sectionHeading("WORKSPACE PREFERENCES / LOCAL", "Настройки", "Персональные параметры интерфейса сохраняются локально в этом браузере. Палитра продукта и содержимое репозитория не изменяются.") +
    '<div class="settings-layout"><section class="surface-panel settings-panel"><div class="panel-head"><div><p class="eyebrow">APPEARANCE</p><h2>Внешний вид</h2></div><span class="panel-index">01</span></div>' +
    settingRow("Цветовая тема", "Тёмная или светлая версия при сохранении фирменного акцента IVHS.", '<div class="segmented"><button type="button" data-setting="theme" data-value="dark" class="' +
      (preferences.theme === "dark" ? "active" : "") + '">Тёмная</button><button type="button" data-setting="theme" data-value="light" class="' +
      (preferences.theme === "light" ? "active" : "") + '">Светлая</button></div>') +
    settingRow("Плотность интерфейса", "Компактная таблица или просторные карточки.", '<div class="segmented"><button type="button" data-setting="density" data-value="comfortable" class="' +
      (preferences.density === "comfortable" ? "active" : "") + '">Свободная</button><button type="button" data-setting="density" data-value="compact" class="' +
      (preferences.density === "compact" ? "active" : "") + '">Компактная</button></div>') +
    settingRow("Уменьшить движение", "Отключить декоративные переходы и анимации.", '<button type="button" class="toggle ' +
      (preferences.reduceMotion ? "on" : "") + '" data-setting="reduceMotion" data-value="' + (!preferences.reduceMotion) +
      '" role="switch" aria-checked="' + preferences.reduceMotion + '"><i></i></button>') +
    '</section><section class="surface-panel settings-panel"><div class="panel-head"><div><p class="eyebrow">WORKSPACE DATA</p><h2>Данные рабочего пространства</h2></div><span class="panel-index">02</span></div>' +
    settingRow("Знакомство с интерфейсом", "Повторить короткий onboarding с обзором основных экранов.", '<button class="button-secondary small-button" type="button" data-action="onboarding-restart">Запустить заново ↗</button>') +
    settingRow("Локальные закладки", "Экспортировать или очистить список избранного.", '<div class="setting-actions"><button class="button-secondary small-button" type="button" data-action="export-favorites">Экспорт JSON ↓</button><button class="button-quiet small-button" type="button" data-action="clear-favorites">Очистить</button></div>') +
    settingRow("Исходные материалы", "Открыть каталог, документацию и настройки репозитория.", '<a class="text-action" href="' + escapeHTML(catalog.links.repo) +
    '" target="_blank" rel="noreferrer">GitHub ↗</a>') +
    '</section><section class="surface-panel settings-panel settings-about"><div class="panel-head"><div><p class="eyebrow">ABOUT THIS SURFACE</p><h2>О рабочем пространстве</h2></div><span class="panel-index">03</span></div>' +
    '<div class="about-grid"><div><label>ПРОДУКТ</label><strong>' + escapeHTML(catalog.product) + '</strong></div><div><label>РЕПОЗИТОРИЙ</label><strong>' +
    escapeHTML(catalog.repo) + '</strong></div><div><label>СХЕМА КАТАЛОГА</label><strong>' + escapeHTML(catalog.schema || "ivhs.control-center") +
    '</strong></div><div><label>РЕЖИМ ДАННЫХ</label><strong>STATIC CATALOGUE</strong></div></div></section></div>';
}
function renderCommandResults(query) {
  const root = $("#command-results");
  if (!root) return;
  const q = String(query || "").trim().toLowerCase();
  const pages = NAV.filter(item => !q || (item.label + " " + item.hint).toLowerCase().includes(q));
  const found = items().filter(item => !q || [item.name, item.path, item.detail, item.groupTitle].join(" ").toLowerCase().includes(q)).slice(0, 7);
  root.innerHTML = (pages.length ? '<p class="command-section-label">ЭКРАНЫ</p>' + pages.map(item =>
    '<button class="command-result" type="button" data-page="' + item.id + '"><span class="command-result-icon">' + item.icon +
    '</span><span><b>' + escapeHTML(item.label) + '</b><small>' + escapeHTML(item.hint) + '</small></span><kbd>↵</kbd></button>'
  ).join("") : "") + (found.length ? '<p class="command-section-label">КОМПОНЕНТЫ</p>' + found.map(item =>
    '<button class="command-result" type="button" data-inspect="' + escapeHTML(item.key) + '"><span class="command-result-icon">⌖</span><span><b>' +
    escapeHTML(item.name) + '</b><small>' + escapeHTML(item.path) + '</small></span><kbd>↵</kbd></button>'
  ).join("") : "") + ((!pages.length && !found.length) ? '<div class="command-empty">Ничего не найдено. Попробуйте другое название.</div>' : "");
}
function showDialog(title, content, size = "") {
  const root = $("#modal-root");
  root.innerHTML = '<div class="modal-backdrop" data-action="backdrop-close"><section class="modal ' + size +
    '" role="dialog" aria-modal="true" aria-labelledby="modal-title"><header class="modal-header"><div><p class="eyebrow">IVHS WORKSPACE</p><h2 id="modal-title">' +
    escapeHTML(title) + '</h2></div><button type="button" class="modal-close" data-action="close-modal" aria-label="Закрыть">×</button></header>' +
    '<div class="modal-content">' + content + '</div></section></div>';
  const focusTarget = $("input", root) || $("button", root);
  if (focusTarget) focusTarget.focus();
}
function closeDialog() { $("#modal-root").innerHTML = ""; }
function openCommand() {
  showDialog("Поиск и команды", '<label class="command-search"><span>⌕</span><input id="command-search" type="search" placeholder="Экран, приложение, путь или действие…" autocomplete="off"><kbd>ESC</kbd></label><div id="command-results" class="command-results"></div>', "command-modal");
  renderCommandResults("");
}
function openQuickActions() {
  const focus = catalog.mainApplication;
  showDialog("Быстрые действия", '<div class="action-list">' +
    '<a class="action-row" href="' + escapeHTML(pathUrl(focus.path)) + '" target="_blank" rel="noreferrer"><span>↗</span><span><b>Открыть главное приложение</b><small>' + escapeHTML(focus.path) + '</small></span></a>' +
    '<a class="action-row" href="' + escapeHTML(catalog.links.readme) + '" target="_blank" rel="noreferrer"><span>▤</span><span><b>Открыть README</b><small>Описание и быстрый старт</small></span></a>' +
    '<a class="action-row" href="' + escapeHTML(catalog.links.architecture) + '" target="_blank" rel="noreferrer"><span>⌘</span><span><b>Архитектура проекта</b><small>Слои, границы и контракты</small></span></a>' +
    '<a class="action-row" href="' + escapeHTML(catalog.links.actions) + '" target="_blank" rel="noreferrer"><span>⚙</span><span><b>GitHub Actions</b><small>Фактические запуски CI</small></span></a>' +
    '</div>', "command-modal");
}
function onboardingContent() {
  const steps = [
    { title: "Добро пожаловать в " + catalog.product, text: "Это рабочая поверхность продукта. Главная панель собирает назначение проекта, основное приложение и состав каталога в одном месте.", icon: "V", label: "01 / OVERVIEW" },
    { title: "Исследуйте рабочее пространство", text: "Каталог разбит на реальные группы из control-center/catalog.json. Ищите по названию и пути, переключайте карточки и список, открывайте инспектор выбранной записи.", icon: "▦", label: "02 / WORKSPACE" },
    { title: "Проверяйте детали и сохраняйте важное", text: "Инспектор показывает назначение, статус и путь компонента. Закладки, тема и плотность интерфейса хранятся локально. CI и runtime-показатели открываются в исходном GitHub, а не имитируются здесь.", icon: "⌖", label: "03 / INSPECTOR" }
  ];
  const step = steps[onboardingStep];
  return '<div class="onboarding-art"><span>' + step.icon + '</span><i></i><i></i></div><p class="eyebrow">' +
    step.label + '</p><h3 class="onboarding-title">' + escapeHTML(step.title) + '</h3><p class="onboarding-text">' +
    escapeHTML(step.text) + '</p><div class="onboarding-progress">' + steps.map((_, index) =>
      '<span class="' + (index <= onboardingStep ? "done" : "") + '"></span>').join("") + '</div>' +
    '<div class="modal-actions"><button type="button" class="button-quiet" data-action="onboarding-skip">Пропустить</button><div>' +
    (onboardingStep > 0 ? '<button type="button" class="button-secondary" data-action="onboarding-back">Назад</button>' : '') +
    '<button type="button" class="button-primary" data-action="onboarding-next">' +
    (onboardingStep === steps.length - 1 ? "Начать работу" : "Далее") + ' <span>→</span></button></div></div>';
}
function openOnboarding() {
  onboardingStep = 0;
  showDialog("Знакомство с интерфейсом", onboardingContent(), "onboarding-modal");
}
function finishOnboarding() {
  writeStorage(storeKey + ".onboarding", true);
  closeDialog();
  toast("Знакомство завершено. Рабочее пространство готово.", "success");
}
function copyText(value) {
  const text = String(value || "");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => toast("Путь скопирован", "success")).catch(() => fallbackCopy(text));
  } else fallbackCopy(text);
}
function fallbackCopy(text) {
  const field = document.createElement("textarea");
  field.value = text;
  field.setAttribute("readonly", "");
  field.style.position = "fixed";
  field.style.opacity = "0";
  document.body.append(field);
  field.select();
  try { document.execCommand("copy"); toast("Путь скопирован", "success"); }
  catch (_) { toast("Не удалось скопировать автоматически", "normal"); }
  field.remove();
}
function toggleFavorite(key) {
  if (!key) return;
  favorites = favorites.includes(key) ? favorites.filter(value => value !== key) : favorites.concat(key);
  writeStorage(storeKey + ".favorites", favorites);
  renderSidebar();
  if (page === "saved" || page === "inspector") render();
  toast(favorites.includes(key) ? "Добавлено в избранное" : "Удалено из избранного", "success");
}
function downloadFile(name, content, type) {
  const blob = new Blob([content], { type: type || "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
function exportCsv() {
  const rows = [["Name", "Group", "Status", "Path", "Description"], ...items().map(item =>
    [item.name, item.groupTitle, statusInfo(item.status).label, item.path, item.detail])];
  const csv = "\uFEFF" + rows.map(row => row.map(value => '"' + String(value || "").replace(/"/g, '""') + '"').join(",")).join("\r\n");
  downloadFile(catalog.product.toLowerCase() + "-inventory.csv", csv, "text/csv;charset=utf-8");
  toast("CSV сформирован из каталога", "success");
}
function exportFavorites() {
  const data = favorites.map(findItem).filter(Boolean).map(item => ({
    name: item.name, group: item.groupTitle, status: item.status, path: item.path, detail: item.detail
  }));
  downloadFile(catalog.product.toLowerCase() + "-favorites.json", JSON.stringify(data, null, 2), "application/json;charset=utf-8");
  toast("Избранное экспортировано", "success");
}
function clearFavoritesDialog() {
  showDialog("Очистить избранное?", '<p class="dialog-copy">Будут удалены локальные закладки этого рабочего пространства. Файлы репозитория и каталог проекта не затрагиваются.</p><div class="modal-actions"><button class="button-quiet" type="button" data-action="close-modal">Отмена</button><button class="button-primary" type="button" data-action="confirm-clear-favorites">Очистить список</button></div>');
}
function handleAction(action, element) {
  if (action === "command") return openCommand();
  if (action === "help") return openQuickActions();
  if (action === "quick-actions") return openQuickActions();
  if (action === "close-modal") return closeDialog();
  if (action === "backdrop-close" && element.classList.contains("modal-backdrop")) return closeDialog();
  if (action === "more-menu") {
    const menu = $("#more-menu");
    menu.hidden = !menu.hidden;
    $("#more-trigger").setAttribute("aria-expanded", String(!menu.hidden));
    return;
  }
  if (action === "toggle-sidebar") return $("#sidebar").classList.toggle("open");
  if (action === "theme") {
    preferences.theme = preferences.theme === "dark" ? "light" : "dark";
    persistPreferences(); applyPreferences(); if (page === "settings") render();
    toast("Тема: " + (preferences.theme === "dark" ? "тёмная" : "светлая"), "success"); return;
  }
  if (action === "view-grid" || action === "view-list") {
    viewMode = action === "view-grid" ? "grid" : "list";
    render();
    return;
  }
  if (action === "clear-workspace-search") { workspaceQuery = ""; groupFilter = "all"; render(); return; }
  if (action === "open-primary") { window.open(pathUrl(catalog.mainApplication.path), "_blank", "noopener"); return; }
  if (action === "copy-primary") { copyText(catalog.mainApplication.path); return; }
  if (action === "copy-selected") { const item = findItem(selectedKey); if (item) copyText(item.path); return; }
  if (action === "save-selected") { return toggleFavorite(selectedKey); }
  if (action === "clear-favorites") return clearFavoritesDialog();
  if (action === "confirm-clear-favorites") {
    favorites = []; writeStorage(storeKey + ".favorites", favorites); closeDialog(); render(); toast("Избранное очищено", "success"); return;
  }
  if (action === "export-csv") return exportCsv();
  if (action === "export-favorites") return exportFavorites();
  if (action === "onboarding-restart") { $("#more-menu").hidden = true; return openOnboarding(); }
  if (action === "onboarding-skip") return finishOnboarding();
  if (action === "onboarding-back") { onboardingStep = Math.max(0, onboardingStep - 1); showDialog("Знакомство с интерфейсом", onboardingContent(), "onboarding-modal"); return; }
  if (action === "onboarding-next") {
    if (onboardingStep >= 2) return finishOnboarding();
    onboardingStep += 1; showDialog("Знакомство с интерфейсом", onboardingContent(), "onboarding-modal"); return;
  }
  if (action === "workspace-menu") {
    const popover = $("#workspace-popover"); popover.hidden = !popover.hidden;
    $("#workspace-switch").setAttribute("aria-expanded", String(!popover.hidden)); return;
  }
}
document.addEventListener("click", event => {
  const pageButton = event.target.closest("[data-page]");
  if (pageButton) {
    const selectedGroup = pageButton.getAttribute("data-group");
    if (selectedGroup && pageButton.getAttribute("data-page") === "workspace") {
      groupFilter = selectedGroup; workspaceQuery = ""; setPage("workspace"); renderWorkspaceResults(); return;
    }
    setPage(pageButton.getAttribute("data-page")); return;
  }
  const groupButton = event.target.closest("[data-group]");
  if (groupButton && $("#group-filters") && $("#group-filters").contains(groupButton)) {
    groupFilter = groupButton.getAttribute("data-group");
    $("#group-filters").querySelectorAll("[data-group]").forEach(button => button.classList.toggle("active", button === groupButton));
    renderWorkspaceResults(); return;
  }
  const inspectorButton = event.target.closest("[data-inspect]");
  if (inspectorButton) { selectedKey = inspectorButton.getAttribute("data-inspect"); setPage("inspector"); return; }
  const sortButton = event.target.closest("[data-sort]");
  if (sortButton) {
    const key = sortButton.getAttribute("data-sort");
    sortDirection = sortKey === key ? sortDirection * -1 : 1;
    sortKey = key; renderInventoryRows(); return;
  }
  const settingButton = event.target.closest("[data-setting]");
  if (settingButton) {
    const key = settingButton.getAttribute("data-setting");
    const raw = settingButton.getAttribute("data-value");
    preferences[key] = key === "reduceMotion" ? raw === "true" : raw;
    persistPreferences(); applyPreferences(); render(); toast("Настройка сохранена", "success"); return;
  }
  const actionButton = event.target.closest("[data-action]");
  if (actionButton) {
    const action = actionButton.getAttribute("data-action");
    if (action === "backdrop-close" && event.target !== actionButton) return;
    handleAction(action, actionButton);
    return;
  }
  if (!event.target.closest("#more-menu") && !event.target.closest("#more-trigger")) $("#more-menu").hidden = true;
  if (!event.target.closest("#workspace-popover") && !event.target.closest("#workspace-switch")) $("#workspace-popover").hidden = true;
});
document.addEventListener("input", event => {
  if (event.target.id === "catalog-search") { workspaceQuery = event.target.value; renderWorkspaceResults(); }
  if (event.target.id === "inventory-search") { inventoryQuery = event.target.value; renderInventoryRows(); }
  if (event.target.id === "command-search") renderCommandResults(event.target.value);
});
document.addEventListener("click", event => {
  if (event.target.closest("#workspace-switch")) handleAction("workspace-menu");
});
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault(); openCommand(); return;
  }
  if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
    if (page === "workspace" || page === "inventory") {
      event.preventDefault();
      const input = page === "workspace" ? $("#catalog-search") : $("#inventory-search");
      if (input) input.focus();
    } else { event.preventDefault(); openCommand(); }
  }
  if (event.key === "Escape") {
    if ($("#modal-root").innerHTML) closeDialog();
    $("#more-menu").hidden = true;
    $("#workspace-popover").hidden = true;
    $("#sidebar").classList.remove("open");
  }
});
window.addEventListener("hashchange", () => {
  const next = location.hash.replace("#", "");
  if (PAGE_META[next] && next !== page) setPage(next, false);
});
async function start() {
  try {
    const response = await fetch("./catalog.json", { cache: "no-store" });
    if (!response.ok) throw new Error("HTTP " + response.status);
    catalog = await response.json();
    if (!catalog || !Array.isArray(catalog.groups) || !catalog.links || !catalog.mainApplication) {
      throw new Error("Некорректная структура catalog.json");
    }
    storeKey = "ivhs.workspace." + String(catalog.product || "product").toLowerCase().replace(/[^a-z0-9_-]/g, "-");
    preferences = Object.assign(preferences, readStorage(storeKey + ".preferences", {}));
    favorites = readStorage(storeKey + ".favorites", []);
    if (!Array.isArray(favorites)) favorites = [];
    const initialPage = location.hash.replace("#", "");
    page = PAGE_META[initialPage] ? initialPage : "home";
    $("#top-repo").href = catalog.links.repo;
    $("#menu-actions").href = catalog.links.actions;
    $("#menu-releases").href = catalog.links.releases;
    $("#footer-readme").href = catalog.links.readme;
    $("#footer-security").href = catalog.links.security;
    $("#footer-product").textContent = catalog.repo + " · STATIC CATALOGUE";
    document.title = catalog.product + " · " + catalog.center;
    applyPreferences();
    render();
    if (!readStorage(storeKey + ".onboarding", false)) openOnboarding();
  } catch (error) {
    $("#screen").innerHTML = '<div class="error-state"><div class="empty-visual">!</div><p class="eyebrow">WORKSPACE BOOT FAILURE</p><h1>Не удалось загрузить каталог</h1><p>' +
      escapeHTML(error.message) + '</p><p class="muted-copy">Откройте эту папку через HTTP-сервер, например: <code>python -m http.server 8080</code>.</p><a class="button-secondary link-button" href="../README.md">Открыть README ↗</a></div>';
  }
}
start();