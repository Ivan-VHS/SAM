# SAM — IVHS Package Installer

This repository includes a selective installer for independently installable applications and optional component bundles.

## Open the desktop installer

```sh
python .ivhs-package-manager/installer.py
```

The selector uses Python's standard-library Tkinter. It displays packages with a verified source path or declared build target. Embedded views without their own artifact remain visible but are not falsely offered as stand-alone applications.

## Command line

```sh
python .ivhs-package-manager/installer.py list
python .ivhs-package-manager/installer.py install <package-id> --target ~/Applications/SAM
python .ivhs-package-manager/installer.py verify --target ~/Applications/SAM
python .ivhs-package-manager/installer.py remove <package-id> --target ~/Applications/SAM
```

Replace `<package-id>` with an ID shown by the `list` command.

## Installation behavior

- Copies only selected source bundles or builds the declared CMake, Cargo, or Python target into a dedicated package directory.
- Resolves declared dependencies and records installed package versions.
- Supports integrity checks and removal of package-owned directories.
- Never launches the installed application.

Native builds require the relevant toolchain and SDK. Missing dependencies cause an explicit installation failure, not a fake success.

See [catalog.json](catalog.json) for this repository's child application and component registry.
