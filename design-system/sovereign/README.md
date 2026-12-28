# Sovereign UI System

This repository carries the local versioned appearance layer for the Ivan-VHS
ecosystem. It is self-contained and does not pull remote fonts or assets.

- `sovereign.tokens.json`: canonical design tokens.
- `sovereign.css`: opt-in browser theme and reusable `.sv-*` components.
- `sovereign.qss`: Qt Widgets stylesheet.
- `sovereign_tk.py`: Tk/ttk adapter.

HTML: link `sovereign.css` after the product stylesheet and add
`data-sovereign` to the outer application shell. Existing variable-driven
surfaces inherit the shared palette while workflows remain product-owned.

Qt: load `sovereign.qss` using `QApplication::setStyleSheet()`; mark primary
buttons with dynamic property `primary=true`.

Tk: add this directory to `sys.path`, import `apply_sovereign_theme`, and call
it on the existing root before product-specific named styles.

Visual contract: noir canvas, graphite surfaces, white-first hierarchy,
signal-yellow primary actions, semantic status colors, 4 px spacing scale,
44 px minimum target, visible focus, and reduced-motion support.
