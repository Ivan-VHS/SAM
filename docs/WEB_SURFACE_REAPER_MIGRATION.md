# HTML to Reaper semantic migration

Each HTML route has a `.rpr` semantic scene under `web-surfaces/`. Scenes preserve page identity, headings, accessible control labels, focus order and action/capability descriptors. The manifest maps routes to modules with Git blob provenance.

**Compatibility boundary:** HTML remains until a verified renderer/exporter reproduces visual, interaction and accessibility behavior. The scene files capture Reaper-owned semantics; they do not claim that the current browser backend runs all legacy application scripts.
Inventory: 4 HTML paths, 4 unique source blobs.
