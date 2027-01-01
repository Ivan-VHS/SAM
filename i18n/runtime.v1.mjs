const RTL_LANGUAGES = new Set(["ar","arc","ckb","dv","fa","he","ku","ps","sd","ug","ur","yi"]);
const LEGACY_ALIASES = new Map([["zh-CN","zh-Hans"],["zh-SG","zh-Hans"],["zh-CHS","zh-Hans"],["uk-UA","uk"],["ru-RU","ru"],["pt","pt-BR"]]);

export function canonicalizeLocaleTag(input) {
  if (typeof input !== "string" || !input.trim()) return null;
  try {
    const raw = input.trim();
    const canonical = Intl.getCanonicalLocales(raw)[0];
    const alias = LEGACY_ALIASES.get(canonical) || canonical;
    return Intl.getCanonicalLocales(alias)[0] || null;
  } catch {
    return null;
  }
}

export function localeFallbackChain(locale, sourceLocale = "en") {
  const requested = canonicalizeLocaleTag(locale);
  const chain = [];
  let candidate = requested;
  while (candidate && !chain.includes(candidate)) {
    chain.push(candidate);
    const parts = candidate.split("-");
    const extensionIndex = parts.findIndex((part, index) => index > 0 && part.length === 1);
    const base = extensionIndex > 0 ? parts.slice(0, extensionIndex) : parts;
    if (base.length > 1) base.pop();
    else break;
    candidate = base.join("-");
  }
  if (sourceLocale && !chain.includes(sourceLocale)) chain.push(sourceLocale);
  return chain;
}

export function resolveLocaleMessages(locales, locale, sourceLocale = "en") {
  const resolved = {};
  for (const tag of localeFallbackChain(locale, sourceLocale).reverse()) {
    const messages = locales?.[tag]?.messages;
    if (messages && typeof messages === "object") Object.assign(resolved, messages);
  }
  return resolved;
}

export function resolveLocaleDirection(locales, locale) {
  const canonical = canonicalizeLocaleTag(locale);
  const direct = canonical && locales?.[canonical]?.direction;
  if (direct === "rtl" || direct === "ltr") return direct;
  const language = canonical?.split("-")[0] || "en";
  return RTL_LANGUAGES.has(language) ? "rtl" : "ltr";
}

export function createI18n(catalogSet, options = {}) {
  const sourceLocale = catalogSet?.sourceLocale || "en";
  const requested = options.locale || options.systemLocale || sourceLocale;
  const requestedTag = canonicalizeLocaleTag(requested) || sourceLocale;
  const messages = resolveLocaleMessages(catalogSet?.locales || {}, requestedTag, sourceLocale);
  const matchedLocale = localeFallbackChain(requestedTag, sourceLocale)
    .find((tag) => catalogSet?.locales?.[tag]) || sourceLocale;
  const direction = resolveLocaleDirection(catalogSet?.locales || {}, requestedTag);
  const t = (id, values = {}) => {
    const template = messages[id];
    if (typeof template !== "string") return id;
    return template.replace(/\{([A-Za-z0-9_]+)\}/g, (match, name) =>
      Object.prototype.hasOwnProperty.call(values, name) ? String(values[name]) : match
    );
  };
  return Object.freeze({
    locale: matchedLocale,
    requestedLocale: requestedTag,
    direction,
    t,
    formatNumber: (value, formatOptions) => new Intl.NumberFormat(matchedLocale, formatOptions).format(value),
    formatDate: (value, formatOptions) => new Intl.DateTimeFormat(matchedLocale, formatOptions).format(value),
    pluralCategory: (value) => new Intl.PluralRules(matchedLocale).select(value)
  });
}
