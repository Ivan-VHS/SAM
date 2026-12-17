/* Ivan-VHS Control Center shell v1.1.0.
 * Keep catalog.json and product entry points repository-local.
 */
const $ = (selector) => document.querySelector(selector);

const STATUS_LABELS = Object.freeze({
  primary: "ОСНОВНАЯ",
  host: "HOST-ПРИЛОЖЕНИЕ",
  partial: "ЧАСТИЧНО / ПРОТОТИП",
  docs: "КОНТРАКТ / ДОКУМЕНТАЦИЯ",
  tool: "ИНСТРУМЕНТ"
});
const ALLOWED_STATUSES = new Set(Object.keys(STATUS_LABELS));
const REQUIRED_LINKS = ["repo", "readme", "architecture", "actions", "releases", "security"];
let catalog;
let activeFilter = "all";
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

function validateCatalog(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("catalog root must be an object");
  }

  const product = requireText(value.product, "product");
  const repository = requireText(value.repo, "repo");
  if (!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repository)) {
    throw new Error("repo must use owner/name form");
  }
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
    [apps + 1, "APP ENTRY POINTS"]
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

async function start() {
  try {
    const response = await fetch("./catalog.json", {
      cache: "no-store",
      headers: { Accept: "application/json" }
    });
    if (!response.ok) throw new Error("HTTP " + response.status);
    catalog = validateCatalog(await response.json());
    renderCatalog();
  } catch (error) {
    $("#title").textContent = "Каталог не загружен";
    $("#desc").textContent = "Проверь control-center/catalog.json и пути приложений. " + error.message;
  }
}

start();
