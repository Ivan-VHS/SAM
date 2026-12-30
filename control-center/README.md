# SAM Control Center — native migration

The supported desktop entry point is now the native Tk/ttk application:

```sh
python sam_app.py
```

The launcher reads the same application-facing status model from
`sam.actuator.service.build_overview` and invokes the canonical
`tools/samctl.py` command set. It does not start an HTTP server, serve this
directory, or launch a browser.

## Native operator surface

The current native window includes:
- application, architecture, configuration and event-ledger status;
- the registered control-plane module catalogue;
- recent local event records;
- bounded local verification, audit, doctor, fleet dry-run and validation
  commands with their output shown in the window.

The GUI deliberately does not expose direct GitHub write operations. SAM's
existing policy gate and GitHub adapter remain the only approved remote
actuation path.

## Migration boundary

The files in this directory that implement the former browser surface are
legacy compatibility material during the feature-parity migration. They are
not used by `python sam_app.py`. Do not add new application behavior here.
Move any remaining browser-only capability into a native application module,
preserve its contract and tests, then remove the superseded web asset in the
same reviewed change.

Catalogues and versioned data may remain as data sources; HTML, CSS and
JavaScript must not become runtime dependencies of the desktop application.

## Verification

From the repository root:

```sh
python -m unittest tests.test_application_entrypoint tests.test_sam_app
python control-center/validate.py
```
