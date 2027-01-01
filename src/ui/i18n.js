(() => {
  "use strict";
  const catalogUrl = "../../i18n/catalogs.v1.json";
  const aliases = new Map([["zh-CN","zh-Hans"],["zh-SG","zh-Hans"],["uk-UA","uk"],["ru-RU","ru"]]);
  const rtl = new Set(["ar","fa","he","ur","ps","sd","ug","yi"]);
  const normalize = value => {
    try {
      const canonical = Intl.getCanonicalLocales(String(value || "").trim())[0];
      return aliases.get(canonical) || canonical;
    } catch { return "en"; }
  };
  const sourceToId = new Map();
  let catalog = null;
  let current = "en";
  let observer = null;
  const localizeNode = node => {
    if (!catalog || !node) return;
    const visit = target => {
      if (target.nodeType === Node.TEXT_NODE) {
        if (target.parentElement?.closest("script,style,code,pre,textarea")) return;
        const original = target.__samI18nSource ?? target.nodeValue ?? "";
        if (target.__samI18nSource === undefined) target.__samI18nSource = original;
        const trimmed = original.trim();
        const id = sourceToId.get(trimmed);
        if (!id) return;
        const translated = get(id);
        if (translated && translated !== trimmed) {
          const leading = original.match(/^\\s*/)?.[0] || "";
          const trailing = original.match(/\\s*$/)?.[0] || "";
          target.nodeValue = leading + translated + trailing;
        } else {
          target.nodeValue = original;
        }
        return;
      }
      if (target.nodeType !== Node.ELEMENT_NODE) return;
      const element = target;
      for (const attr of ["title","placeholder","aria-label"]) {
        const sourceAttr = "data-sam-i18n-" + attr;
        if (element.hasAttribute(attr)) {
          const original = element.getAttribute(sourceAttr) ?? element.getAttribute(attr);
          if (!element.hasAttribute(sourceAttr)) element.setAttribute(sourceAttr, original);
          const id = sourceToId.get(original.trim());
          if (id) element.setAttribute(attr, get(id));
        }
      }
      for (const child of element.childNodes) visit(child);
    };
    visit(node);
  };
  const get = id => {
    const selected = catalog?.locales?.[current]?.messages?.[id];
    const source = catalog?.locales?.en?.messages?.[id];
    return typeof selected === "string" && selected.trim() ? selected : (source || id);
  };
  const apply = locale => {
    current = catalog?.locales?.[locale] ? locale : "en";
    const bundle = catalog.locales[current];
    document.documentElement.lang = current;
    document.documentElement.dir = bundle.direction || (rtl.has(current.split("-")[0]) ? "rtl" : "ltr");
    document.documentElement.style.direction = document.documentElement.dir;
    if (document.body) localizeNode(document.body);
    const selector = document.getElementById("localeSelect");
    if (selector && selector.value !== current) selector.value = current;
    try { localStorage.setItem("sam.locale", current); } catch {}
    window.samI18n = Object.freeze({
      locale: current,
      direction: document.documentElement.dir,
      t: get,
      number: (value, options) => new Intl.NumberFormat(current, options).format(value),
      date: (value, options) => new Intl.DateTimeFormat(current, options).format(value),
      plural: value => new Intl.PluralRules(current).select(value)
    });
    document.dispatchEvent(new CustomEvent("sam:locale-changed", {detail:{locale:current,direction:document.documentElement.dir}}));
  };
  const start = async () => {
    try {
      const response = await fetch(catalogUrl, {cache:"no-cache"});
      if (!response.ok) throw new Error("Localization catalog unavailable.");
      catalog = await response.json();
      for (const [id, text] of Object.entries(catalog.locales.en.messages || {})) {
        if (typeof text === "string") sourceToId.set(text.trim(), id);
      }
      const selector = document.getElementById("localeSelect");
      if (selector) {
        for (const [tag, bundle] of Object.entries(catalog.locales)) {
          const option = document.createElement("option");
          option.value = tag;
          option.textContent = bundle.name || tag;
          selector.append(option);
        }
        selector.addEventListener("change", () => apply(normalize(selector.value)));
      }
      let preferred = "en";
      try { preferred = normalize(localStorage.getItem("sam.locale") || navigator.language || "en"); } catch {}
      if (!catalog.locales[preferred]) {
        const parent = preferred.split("-")[0];
        preferred = catalog.locales[parent] ? parent : "en";
      }
      apply(preferred);
      observer = new MutationObserver(records => {
        for (const record of records) {
          for (const node of record.addedNodes) localizeNode(node);
          if (record.type === "characterData") {
            const parent = record.target.parentElement;
            if (parent) localizeNode(parent);
          }
        }
      });
      observer.observe(document.body, {childList:true,subtree:true,characterData:true});
    } catch (error) {
      console.error("[SAM i18n]", error);
      const selector = document.getElementById("localeSelect");
      if (selector) selector.remove();
    }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, {once:true});
  else start();
})();
