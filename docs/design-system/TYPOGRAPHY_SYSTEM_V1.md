# IVHS Unified Typography System — UTS-30

**One cross-project type system. Exactly 30 distinct font families.**

UTS-30 consolidates the previous calligraphic shortlist and adds a small, deliberately differentiated set for interface, editorial, display and engineering work. A weight, italic style or size is not counted as a separate family.

## The 30-family register

| # | Family | Character / primary use |
|---:|---|---|
| 1 | **Inter** | Neutral neo-grotesque; stable spacing and low-noise interface texture. |
| 2 | **Manrope** | Geometric humanist; open counters and soft, controlled terminals. |
| 3 | **Ubuntu** | Humanist technical sans; warm curves and a recognisable workstation voice. |
| 4 | **IBM Plex Sans** | Industrial humanist; precise construction for engineering interfaces. |
| 5 | **Source Sans 3** | Quiet editorial humanist; comfortable long-form interface reading. |
| 6 | **Noto Sans** | Coverage-oriented neutral sans; preferred script-safe fallback candidate. |
| 7 | **PT Serif** | Newspaper-derived text serif; compact, sturdy editorial rhythm. |
| 8 | **Lora** | Warm contemporary book serif; lively curves without ornamental excess. |
| 9 | **Literata** | Purposeful reading serif; clear text colour across sustained paragraphs. |
| 10 | **Playfair Display** | High-contrast display serif; formal headline and title character. |
| 11 | **Cormorant Garamond** | Fine, dramatic old-style contrast; literary and ceremonial emphasis. |
| 12 | **Bitter** | Dense sturdy slab serif; assertive headings and durable screen reading. |
| 13 | **Zilla Slab** | Contemporary editorial slab; broad, friendly forms with a firm baseline. |
| 14 | **Oswald** | Narrow vertical display sans; compact poster hierarchy. |
| 15 | **Teko** | Tall, compressed display; emphatic numerals and vertical rhythm. |
| 16 | **Roboto Condensed** | Practical condensed grotesque; high information density without script styling. |
| 17 | **Archivo Black** | Heavy, blunt grotesque; strong silhouette for short brand headlines. |
| 18 | **Russo One** | Squared mechanical display; athletic, forward and deliberately geometric. |
| 19 | **JetBrains Mono** | Code-first monospaced face; clear punctuation and developer-oriented rhythm. |
| 20 | **IBM Plex Mono** | Technical terminal mono; restrained industrial texture for logs and metrics. |
| 21 | **Fira Code** | Programming mono with optional ligature features; ligatures must remain a preference. |
| 22 | **PT Mono** | Compact fixed-width face; tabular records and dense identifiers. |
| 23 | **Caveat** | Quick handwritten note; relaxed, legible, informal stroke. |
| 24 | **Marck Script** | Elegant connected handwriting; controlled signature-like motion. |
| 25 | **Bad Script** | Natural uneven handwriting; human warmth for brief marginalia. |
| 26 | **Lobster** | Compact retro brush script; distinctive logo wordmarks, not paragraphs. |
| 27 | **Pacifico** | Rounded surf-retro script; softer and more playful than Lobster. |
| 28 | **Comforter** | Loose expressive brush lettering; atmospheric headline accents only. |
| 29 | **Comforter Brush** | High-energy broad brush stroke; oversized poster lettering only. |
| 30 | **Miama Nueva** | Fine ornamental calligraphy; delicate, formal and spacious display use. |

Group count: 6 interface sans · 5 text serifs · 2 slab serifs · 5 display faces · 4 monospace faces · 8 handwritten / script faces.

## Shared semantic roles

| Role | Preferred family | Fallback direction |
|---|---|---|
| Interface / controls | Inter | Noto Sans → Segoe UI → Arial |
| Long body copy | Source Sans 3 | Noto Sans → Segoe UI |
| Engineering UI | IBM Plex Sans | Inter → Noto Sans |
| Editorial reading | Literata | PT Serif → Lora → Georgia |
| Display title | Archivo Black | Russo One → Inter |
| Condensed labels | Oswald | Roboto Condensed → Teko |
| Slab heading | Bitter | Zilla Slab → Georgia |
| Source code | JetBrains Mono | IBM Plex Mono → Fira Code → PT Mono → Consolas |
| Metrics / tables | IBM Plex Mono | PT Mono → Noto Sans Mono |
| Handwritten notes | Caveat | Marck Script → Bad Script → Noto Sans |
| Brand wordmark | Lobster | Pacifico → Comforter → Noto Sans |
| Brush headline | Comforter Brush | Comforter → Noto Sans |

The machine-readable source of truth is [typography-v1.json](typography-v1.json). The CSS, Qt and native C files are adapters, not competing catalogs.

## Adoption by project

- **DAK / Mora:** Inter for navigation and controls; Archivo Black only for short product display; JetBrains Mono for system identifiers and terminal text. Preserve Mora's own palette and surfaces.
- **Reaper:** Inter for Studio chrome, Source Sans 3 for documentation, JetBrains Mono for source/editor/debugger, and Literata only for editorial content.
- **Pytyliki:** Inter / IBM Plex Sans for controls; JetBrains Mono or IBM Plex Mono for diagnostics, addresses and measurements. Decorative faces never enter the diagnostic core.
- **OPlague:** Inter for controls and reports; IBM Plex Mono for evidence identifiers and machine output. Read-only and safety states stay explicit.
- **VentuSample:** Inter for controls; IBM Plex Mono for parameter values; Lobster or Comforter Brush only for a short brand/display surface. Audio measurements remain in a legible UI or mono face.
- **Kaskad:** Literata / PT Serif for research reading; IBM Plex Mono for identifiers and formulas where fixed-width alignment helps. Mathematical notation and proof status remain semantically separate.
- **Ynifed:** Inter for Workbench UI; IBM Plex Mono for schema identifiers and query traces; editorial faces are optional and must not style code or validation output.
- **MEMENTO:** Inter for tasks and navigation; IBM Plex Mono for record IDs and timestamps. Keep due dates and status labels readable at all densities.
- **SAM:** Inter for dashboards; IBM Plex Mono for native diagnostics and telemetry. Typography must not imply live data when a view is only illustrative.

Projects may choose a different preferred family from the same 30 where domain needs justify it. They must not add a thirty-first family without revising the shared catalog and schema.

## Platform adapters

- `typography-v1.css`: CSS variables, semantic role selectors and one class per family. The existing `ivhs-color-system-v1.css` imports it locally.
- `typography-v1.qss`: optional Qt Widgets mapping. Set the dynamic property `typographyRole` to `code`, `data`, `display`, `editorial`, `condensed` or `script` as needed.
- `typography-v1.h`: C/C++ family constants and semantic role enum for native host font APIs.
- `typography-v1.schema.json`: validation contract; the family array must contain exactly 30 entries.

## Glyph coverage, licensing and packaging

The eight preserved calligraphic families were explicitly marked as Cyrillic-capable in the earlier project documentation: Caveat, Marck Script, Bad Script, Lobster, Pacifico, Comforter, Comforter Brush and Miama Nueva. For every other exact font file, verify Cyrillic and Ukrainian glyph coverage before packaging. Fallback must remain available per glyph; never force a Latin-only face onto Ukrainian or Russian text.

The seven older Latin-only display scripts are consolidated rather than kept as separate slots:

| Retired slot | Consolidated into |
|---|---|
| Great Vibes | Miama Nueva |
| Alex Brush | Marck Script |
| Allura | Marck Script |
| Pinyon Script | Miama Nueva |
| Italianno | Miama Nueva |
| Parisienne | Marck Script |
| Herr Von Muellerhoff | Comforter Brush |

**Binary status:** no TTF, OTF or WOFF/WOFF2 assets are bundled in the repositories at this stage. UTS-30 is a real, usable family catalog with local-host resolution and native/CSS adapters; it does not claim that 30 new custom font binaries have been drawn or compiled. Browser code makes no remote font request. Before shipping any binary, obtain the exact upstream file, verify its license and glyph coverage, and preserve its original license/copyright notice.

## Rules that keep the system coherent

1. UI controls, body copy, code, metrics and decorative display are different semantic roles; never use one expressive face everywhere.
2. Code, logs, measurements, IDs and tabular figures stay monospaced or tabular.
3. Script and brush families are restricted to short display or annotation content, never forms, navigation, tables or dense paragraphs.
4. The host-installed face is preferred; if unavailable, the platform fallback must keep the interface readable.
5. No runtime Google Fonts request, CDN, network dependency or implicit font installation is allowed.
6. Respect OS text scaling, high-DPI rendering, keyboard focus and contrast. Font choice never replaces accessible sizing or contrast checks.
