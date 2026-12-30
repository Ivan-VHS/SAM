/* Ivan-VHS Control Center shell v1.2.0.
 * Catalogue links and integration contracts are data-driven and source-attributed.
 */
const $ = (selector) => document.querySelector(selector);

const STATUS_LABELS = Object.freeze({
  primary: "ОСНОВНАЯ",
  host: "HOST-ПРИЛОЖЕНИЕ",
  partial: "ЧАСТИЧНО / ПРОТОТИП",
  docs: "КОНТРАКТ / ДОКУМЕНТАЦИЯ",
  tool: "ИНСТРУМЕНТ"
});
const OWNER_STATUS_LABELS = Object.freeze({
  implemented: "У ВЛАДЕЛЬЦА: РЕАЛИЗОВАНО",
  alpha: "У ВЛАДЕЛЬЦА: ALPHA",
  partial: "У ВЛАДЕЛЬЦА: ЧАСТИЧНО",
  not_supported: "У ВЛАДЕЛЬЦА: НЕ ПОДДЕРЖИВАЕТСЯ",
  contract: "У ВЛАДЕЛЬЦА: КОНТРАКТ"
});
const SAM_STATUS_LABELS = Object.freeze({
  implemented: "SAM: РЕАЛИЗОВАНО",
  partial: "SAM: ЧАСТИЧНО",
  contract: "SAM: КОНТРАКТ",
  planned: "SAM: СЛЕДУЮЩИЙ АДАПТЕР",
  not_supported: "SAM: НЕ ПОДКЛЮЧЕНО"
});
const ALLOWED_STATUSES = new Set(Object.keys(STATUS_LABELS));
const OWNER_STATUSES = new Set(Object.keys(OWNER_STATUS_LABELS));
const SAM_STATUSES = new Set(Object.keys(SAM_STATUS_LABELS));
const REQUIRED_LINKS = ["repo", "readme", "architecture", "actions", "releases", "security"];
const ALLOWED_SOURCE_REPOSITORIES = new Set(["Ivan-VHS/SAM", "Ivan-VHS/Reaper"]);
let catalog;
let integrations;
let activeFilter = "all";
let activeIntegrationFilter = "all";
let searchQuery = "";

function requireText(value, label) {
  if (typeof value !== "string" || value.trim() === "") {
    throw new Error(label + " must be a non-empty string");
  }
  return value;
}

function validateRelativePath(value, label) {
  requireText(value, label);
  if (value.includes("\\") || value.includes("\0") || value.startsWith("/")) {
    throw new Error(label + " must be a repository-relative path");
  }
  const segments = value.split("/");
  if (segments.some((part) => !part || part === "." || part === ".." || part.includes(":"))) {
    throw new Error(label + " contains an unsafe path segment");
  }
  return value;
}

function trustedRepositoryUrl(value, repository, label) {
  let url;
  try {
    url = new URL(requireText(value, label));
  } catch {
    throw new Error(label + " is not a valid absolute URL");
  }

  const repositoryRoot = "/" + repository;
  const path = url.pathname.replace(/\/+$/, "");
  let decodedPath;
  try {
    decodedPath = decodeURIComponent(url.pathname);
  } catch {
    throw new Error(label + " contains an invalid escaped path");
  }
  if (decodedPath.split("/").some((part) =>
    part === "." || part === ".." || part.includes("\\") || part.includes("\0")
  )) {
    throw new Error(label + " contains an unsafe URL path segment");
  }
  if (
    url.protocol !== "https:" ||
    !url.href.startsWith("https://github.com/") ||
    url.hostname !== "github.com" ||
    url.username ||
    url.password ||
    url.port ||
    url.search ||
    url.hash ||
    (path !== repositoryRoot && !path.startsWith(repositoryRoot + "/"))
  ) {
    throw new Error(label + " must be an HTTPS link inside " + repository);
  }
  return url.href;
}

function trustedIntegrationSourceUrl(value, label) {
  let url;
  try {
    url = new URL(requireText(value, label));
  } catch {
    throw new Error(label + " is not a valid absolute URL");
  }
  const decodedPath = decodeURIComponent(url.pathname);
  const segments = decodedPath.split("/");
  if (
    url.protocol !== "https:" ||
    url.hostname !== "github.com" ||
    url.username ||
    url.password ||
    url.port ||
    url.search ||
    url.hash ||
    segments.some((part) => part === "." || part === ".." || part.includes("\\") || part.includes("\0"))
  ) {
    throw new Error(label + " must be a safe HTTPS GitHub URL");
  }
  const repository = segments.slice(1, 3).join("/");
  if (!ALLOWED_SOURCE_REPOSITORIES.has(repository)) {
    throw new Error(label + " points outside the reviewed source repositories");
  }
  return url.href;
}

function validateCatalog(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("catalog root must be an object");
  }

  const repository = requireText(value.repo, "repo");
  if (!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repository)) {
    throw new Error("repo must use owner/name form");
  }
  requireText(value.product, "product");
  requireText(value.center, "center");
  requireText(value.tagline, "tagline");
  requireText(value.description, "description");

  if (!value.links || typeof value.links !== "object" || Array.isArray(value.links)) {
    throw new Error("links must be an object");
  }
  for (const key of REQUIRED_LINKS) {
    trustedRepositoryUrl(value.links[key], repository, "links." + key);
  }
  const repoUrl = new URL(value.links.repo);
  if (repoUrl.pathname.replace(/\/+$/, "") !== "/" + repository) {
    throw new Error("links.repo must point to the exact repository root");
  }

  const main = value.mainApplication;
  if (!main || typeof main !== "object" || Array.isArray(main)) {
    throw new Error("mainApplication must be an object");
  }
  requireText(main.name, "mainApplication.name");
  requireText(main.role, "mainApplication.role");
  validateRelativePath(main.path, "mainApplication.path");
  if (!ALLOWED_STATUSES.has(main.status)) {
    throw new Error("mainApplication.status is not recognized");
  }

  if (!Array.isArray(value.groups) || value.groups.length === 0) {
    throw new Error("groups must be a non-empty array");
  }
  const seenIds = new Set();
  for (const group of value.groups) {
    if (!group || typeof group !== "object" || Array.isArray(group)) {
      throw new Error("each group must be an object");
    }
    const id = requireText(group.id, "group.id");
    requireText(group.title, "group.title");
    if (!/^[a-z][a-z0-9_-]*$/.test(id) || seenIds.has(id)) {
      throw new Error("group ids must be unique lowercase identifiers");
    }
    seenIds.add(id);
    if (!Array.isArray(group.items)) {
      throw new Error("group.items must be an array");
    }
    for (const item of group.items) {
      if (!item || typeof item !== "object" || Array.isArray(item)) {
        throw new Error("each catalog item must be an object");
      }
      requireText(item.name, "item.name");
      requireText(item.detail, "item.detail");
      validateRelativePath(item.path, "item.path");
      if (!ALLOWED_STATUSES.has(item.status)) {
        throw new Error("item.status is not recognized");
      }
    }
  }
  return value;
}

function validateIntegrations(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("integrations root must be an object");
  }
  if (value.schema !== "sam.knowledge-bridge.v1") {
    throw new Error("integrations schema is not supported");
  }
  requireText(value.title, "integrations.title");
  requireText(value.summary, "integrations.summary");
  requireText(value.intro, "integrations.intro");
  if (!Array.isArray(value.systems) || value.systems.length !== 2) {
    throw new Error("integrations must define MEMENTO and Ynifed");
  }

  const ids = new Set();
  for (const system of value.systems) {
    requireText(system.id, "system.id");
    requireText(system.name, "system.name");
    requireText(system.role, "system.role");
    requireText(system.summary, "system.summary");
    if (!["memento", "ynifed"].includes(system.id) || ids.has(system.id)) {
      throw new Error("integration system ids must be unique MEMENTO / Ynifed identifiers");
    }
    ids.add(system.id);
    if (!OWNER_STATUSES.has(system.ownerStatus) || !SAM_STATUSES.has(system.samStatus)) {
      throw new Error("integration maturity state is not recognized");
    }
    if (!Array.isArray(system.capabilities) || system.capabilities.length === 0) {
      throw new Error("each integration system must expose capabilities");
    }
    const capabilityIds = new Set();
    for (const capability of system.capabilities) {
      requireText(capability.id, "capability.id");
      requireText(capability.title, "capability.title");
      requireText(capability.detail, "capability.detail");
      if (capabilityIds.has(capability.id)) {
        throw new Error("capability ids must be unique within each system");
      }
      capabilityIds.add(capability.id);
      if (!OWNER_STATUSES.has(capability.ownerStatus) || !SAM_STATUSES.has(capability.samStatus)) {
        throw new Error("capability maturity state is not recognized");
      }
    }
    if (!Array.isArray(system.sourceLinks) || system.sourceLinks.length === 0) {
      throw new Error("each system must include source links");
    }
    for (const source of system.sourceLinks) {
      requireText(source.label, "source.label");
      trustedIntegrationSourceUrl(source.url, "source.url");
    }
  }

  if (!Array.isArray(value.flows) || value.flows.length < 3) {
    throw new Error("integration workflow must contain at least three steps");
  }
  for (const step of value.flows) {
    requireText(step.title, "flow.title");
    requireText(step.owner, "flow.owner");
    requireText(step.detail, "flow.detail");
  }
  if (!Array.isArray(value.boundaries) || value.boundaries.length === 0) {
    throw new Error("integration safety boundaries are required");
  }
  for (const boundary of value.boundaries) requireText(boundary, "integration boundary");
  return value;
}

function pathUrl(path) {
  validateRelativePath(path, "catalog path");
  const file = /\.[\w-]+$/.test(path) || path === "CMakeLists.txt" || path === "Makefile";
  const kind = file ? "blob" : "tree";
  const encodedPath = path.split("/").map(encodeURIComponent).join("/");
  return catalog.links.repo + "/" + kind + "/main/" + encodedPath;
}

function addLink(root, url, label) {
  const link = document.createElement("a");
  link.textContent = label;
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  root.append(link);
}

function renderFilters() {
  const root = $("#filters");
  root.replaceChildren();
  const groups = [{ id: "all", title: "ВСЕ СЛОИ" }, ...catalog.groups];

  for (const group of groups) {
    const button = document.createElement("button");
    button.className = "filter" + (activeFilter === group.id ? " active" : "");
    button.textContent = group.title.toUpperCase();
    button.type = "button";
    button.setAttribute("aria-pressed", String(activeFilter === group.id));
    button.addEventListener("click", () => {
      activeFilter = group.id;
      renderFilters();
      renderCards();
    });
    root.append(button);
  }
}

function renderCards() {
  const root = $("#cards");
  root.replaceChildren();
  let visibleCount = 0;

  for (const group of catalog.groups) {
    if (activeFilter !== "all" && activeFilter !== group.id) continue;
    for (const item of group.items) {
      const searchable = (group.title + " " + item.name + " " + item.detail + " " + item.path).toLowerCase();
      if (searchQuery && !searchable.includes(searchQuery)) continue;

      const card = document.createElement("article");
      card.className = "card";
      const top = document.createElement("div");
      top.className = "cardTop";

      const category = document.createElement("span");
      category.className = "category";
      category.textContent = group.title.toUpperCase();

      const status = document.createElement("span");
      status.className = "pill";
      status.textContent = STATUS_LABELS[item.status];
      top.append(category, status);

      const title = document.createElement("h3");
      title.textContent = item.name;
      const detail = document.createElement("p");
      detail.textContent = item.detail;
      card.append(top, title, detail);

      const bottom = document.createElement("div");
      bottom.className = "cardBottom";
      const path = document.createElement("code");
      path.textContent = item.path;
      bottom.append(path);
      addLink(bottom, pathUrl(item.path), "ОТКРЫТЬ ↗");
      card.append(bottom);
      root.append(card);
      visibleCount += 1;
    }
  }

  const totalCount = catalog.groups.reduce((sum, group) => sum + group.items.length, 0);
  $("#count").textContent = visibleCount + " / " + totalCount + " COMPONENTS";
  $("#empty").hidden = visibleCount !== 0;
}

function renderCatalog() {
  document.title = catalog.center + " · " + catalog.product;
  $("#product").textContent = catalog.product.toUpperCase();
  $("#title").textContent = catalog.center;
  $("#tag").textContent = catalog.tagline;
  $("#desc").textContent = catalog.description;
  $("#repoName").textContent = catalog.repo + " / MAIN";

  $("#mainName").textContent = catalog.mainApplication.name;
  $("#mainRole").textContent = catalog.mainApplication.role;
  $("#mainPath").textContent = catalog.mainApplication.path;
  $("#mainStatus").textContent = STATUS_LABELS[catalog.mainApplication.status];
  $("#mainLink").href = pathUrl(catalog.mainApplication.path);

  $("#repo").href = catalog.links.repo;
  $("#actions").href = catalog.links.actions;
  $("#releases").href = catalog.links.releases;
  $("#footRepo").textContent = catalog.repo;

  const total = catalog.groups.reduce((sum, group) => sum + group.items.length, 0);
  const apps = catalog.groups.find((group) => group.id === "apps")?.items.length || 0;
  for (const [value, label] of [
    [catalog.groups.length, "PROGRAM LAYERS"],
    [total, "CATALOGUE ENTRIES"],
    [apps + 1, "APP ENTRY POINTS"],
    [integrations.systems.length, "BRIDGED SYSTEMS"]
  ]) {
    const stat = document.createElement("div");
    stat.className = "stat";
    const number = document.createElement("b");
    number.textContent = String(value);
    const caption = document.createElement("span");
    caption.textContent = label;
    stat.append(number, caption);
    $("#stats").append(stat);
  }

  renderFilters();
  renderCards();
  for (const [label, url] of [
    ["README", catalog.links.readme],
    ["ARCHITECTURE", catalog.links.architecture],
    ["SECURITY", catalog.links.security]
  ]) {
    addLink($("#quickLinks"), url, label + " ↗");
  }
  $("#q").addEventListener("input", (event) => {
    searchQuery = event.target.value.trim().toLowerCase();
    renderCards();
  });
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      $("#q").focus();
    }
    if (event.key === "/" && document.activeElement !== $("#q")) {
      event.preventDefault();
      $("#q").focus();
    }
    if (event.key === "Escape") {
      $("#q").value = "";
      searchQuery = "";
      renderCards();
    }
  });
}

function appendStatus(root, text, kind) {
  const status = document.createElement("span");
  status.className = "integrationStatus " + kind;
  status.textContent = text;
  root.append(status);
}

function renderIntegrationTabs() {
  const root = $("#integrationTabs");
  root.replaceChildren();
  const tabs = [
    { id: "all", title: "ОБЕ СИСТЕМЫ" },
    ...integrations.systems.map((system) => ({ id: system.id, title: system.name.toUpperCase() }))
  ];
  for (const tab of tabs) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "integrationTab" + (activeIntegrationFilter === tab.id ? " active" : "");
    button.textContent = tab.title;
    button.setAttribute("aria-pressed", String(activeIntegrationFilter === tab.id));
    button.addEventListener("click", () => {
      activeIntegrationFilter = tab.id;
      renderIntegrationTabs();
      renderIntegrationSystems();
    });
    root.append(button);
  }
}

function renderIntegrationSystems() {
  const root = $("#integrationSystems");
  root.replaceChildren();
  const selected = integrations.systems.filter((system) =>
    activeIntegrationFilter === "all" || activeIntegrationFilter === system.id
  );

  for (const system of selected) {
    const card = document.createElement("article");
    card.className = "integrationCard " + system.id;
    const header = document.createElement("div");
    header.className = "integrationCardHead";
    const identity = document.createElement("div");
    const eyebrow = document.createElement("p");
    eyebrow.className = "integrationEyebrow";
    eyebrow.textContent = system.role;
    const title = document.createElement("h3");
    title.textContent = system.name;
    const summary = document.createElement("p");
    summary.className = "integrationCardSummary";
    summary.textContent = system.summary;
    identity.append(eyebrow, title, summary);

    const maturity = document.createElement("div");
    maturity.className = "integrationMaturity";
    appendStatus(maturity, OWNER_STATUS_LABELS[system.ownerStatus], "owner");
    appendStatus(maturity, SAM_STATUS_LABELS[system.samStatus], "sam");
    header.append(identity, maturity);
    card.append(header);

    const featureHeading = document.createElement("p");
    featureHeading.className = "integrationSubhead";
    featureHeading.textContent = "ВОЗМОЖНОСТИ";
    card.append(featureHeading);

    const features = document.createElement("div");
    features.className = "integrationCapabilities";
    for (const capability of system.capabilities) {
      const item = document.createElement("article");
      item.className = "integrationCapability";
      const top = document.createElement("div");
      top.className = "integrationCapabilityTop";
      const name = document.createElement("h4");
      name.textContent = capability.title;
      top.append(name);
      const states = document.createElement("div");
      states.className = "integrationCapabilityStates";
      appendStatus(states, OWNER_STATUS_LABELS[capability.ownerStatus], "owner");
      appendStatus(states, SAM_STATUS_LABELS[capability.samStatus], "sam");
      const detail = document.createElement("p");
      detail.textContent = capability.detail;
      item.append(top, states, detail);
      features.append(item);
    }
    card.append(features);

    const sources = document.createElement("div");
    sources.className = "integrationSources";
    const sourceLabel = document.createElement("span");
    sourceLabel.textContent = "ИСТОЧНИКИ";
    sources.append(sourceLabel);
    for (const source of system.sourceLinks) {
      addLink(sources, source.url, source.label + " ↗");
    }
    card.append(sources);
    root.append(card);
  }
}

function renderIntegrationFlow() {
  const root = $("#integrationFlow");
  root.replaceChildren();
  for (const [index, step] of integrations.flows.entries()) {
    const item = document.createElement("li");
    item.className = "integrationFlowStep";
    const number = document.createElement("span");
    number.className = "integrationFlowNumber";
    number.textContent = String(index + 1).padStart(2, "0");
    const owner = document.createElement("span");
    owner.className = "integrationFlowOwner";
    owner.textContent = step.owner;
    const title = document.createElement("h4");
    title.textContent = step.title;
    const detail = document.createElement("p");
    detail.textContent = step.detail;
    item.append(number, owner, title, detail);
    root.append(item);
  }
}

function renderIntegrationBoundaries() {
  const root = $("#integrationBoundaries");
  root.replaceChildren();
  const heading = document.createElement("h3");
  heading.textContent = "Границы интеграции";
  const note = document.createElement("p");
  note.className = "integrationBoundaryIntro";
  note.textContent = "Статусы владельцев и уровень подключения к SAM показываются раздельно. Каталог возможностей не равен готовому end-to-end адаптеру.";
  const list = document.createElement("ul");
  for (const boundary of integrations.boundaries) {
    const item = document.createElement("li");
    item.textContent = boundary;
    list.append(item);
  }
  root.append(heading, note, list);
}

function renderIntegrations() {
  $("#integrationSummary").textContent = integrations.summary;
  $("#integrationIntro").textContent = integrations.intro;
  renderIntegrationTabs();
  renderIntegrationSystems();
  renderIntegrationFlow();
  renderIntegrationBoundaries();
}

async function loadJson(path) {
  const response = await fetch(path, {
    cache: "no-store",
    headers: { Accept: "application/json" }
  });
  if (!response.ok) throw new Error(path + " · HTTP " + response.status);
  return response.json();
}

async function start() {
  try {
    const [catalogData, integrationData] = await Promise.all([
      loadJson("./catalog.json"),
      loadJson("./integrations.json")
    ]);
    catalog = validateCatalog(catalogData);
    integrations = validateIntegrations(integrationData);
    renderIntegrations();
    renderCatalog();
  } catch (error) {
    $("#title").textContent = "Каталог не загружен";
    $("#desc").textContent = "Проверь control-center/catalog.json и control-center/integrations.json. " + error.message;
  }
}

start();
