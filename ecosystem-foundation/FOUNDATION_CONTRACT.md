# Foundation contract v1

- Each project profile owns its own domain map and concrete primary functions.
- One canonical owner per subsystem domain; integration uses versioned contracts and adapters.
- PCM WAV is the only built-in codec path. Other codecs remain unavailable until a real adapter passes tests.
- Analyzer scans are bounded/read-only and skip symlinks.
- Consolidation creates review proposals only; it never deletes or merges files automatically.
- Improver runs in preview mode by default; explicit apply creates backups.
- Native source rewriting requires project-native parsers/formatters and their tests.
- Observability is local, opt-in and disabled by default. No source-content capture or network export.
- Device access, host mutation, provider calls and external spend need explicit permissioned adapters.
