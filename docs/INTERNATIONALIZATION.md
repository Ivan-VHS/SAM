# Internationalization

The product ships a shared interface catalog for 15 locales:

- `en` — English
- `uk` — Українська
- `ru` — Русский
- `zh-Hans` — 简体中文
- `es` — Español
- `fr` — Français
- `de` — Deutsch
- `pt-BR` — Português (Brasil)
- `ja` — 日本語
- `ko` — 한국어
- `ar` — العربية
- `hi` — हिन्दी
- `tr` — Türkçe
- `it` — Italiano
- `pl` — Polski

English (`en`) is the immutable source catalog. Locale tags follow BCP 47. The locale runtime resolves an exact tag first, then parent tags, then English; it obtains date, number and plural behavior from the platform `Intl` implementation. The Arabic pack declares RTL direction; all layouts must use logical start/end constraints and preserve bidi isolation for interpolated values.

## Use the runtime

Import `createI18n` from `i18n/runtime.v1.mjs`, load `i18n/catalogs.v1.json`, and pass the explicit user preference or system locale:

```js
const i18n = createI18n(catalogSet, { locale: userPreference, systemLocale: navigator.language });
document.documentElement.lang = i18n.locale;
document.documentElement.dir = i18n.direction;
saveButton.textContent = i18n.t("common.action.save");
```

Use stable message IDs, not inline translations. Never localize protocol keys, file formats, command names, diagnostic codes, serialized numbers, source identifiers or user-authored content. Format numbers and dates with the runtime's `formatNumber` and `formatDate` functions. Do not concatenate sentence fragments; use complete message IDs and named placeholders.

## Coverage and release gate

The catalog currently gives complete key parity for the shared application shell. It is **not evidence that every feature screen has been extracted or wired to these keys**. Each product surface must move visible literals into this catalog, add domain-specific IDs, and run UI tests for language switching, font fallback, text expansion, keyboard/IME input, screen-reader names and RTL layout.

All non-English entries are marked `machine-draft`. They must receive native-speaker review before a release may claim professionally verified translation. The validator enforces identical key sets, NFC text, matching placeholders, locale metadata and truthful review states.
