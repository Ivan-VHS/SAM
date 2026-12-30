# SAM — Visual Help Atlas

> A concise operator guide for repository inventory, audit, workflow inspection, and GitHub Studio.

## At a glance

SAM is a local repository-operations workbench. It inventories repositories and inspects delivery state; each capability should be read with its implementation/roadmap status, rather than assuming every catalogued capability is already available.

## Visual reference

![SAM visual concept board](docs/uiux/concept-board.svg)

This is a **concept reference**, not a screenshot of the running desktop. For the live operator surface, start the application locally as described below.

## Operator path

```mermaid
flowchart LR
  A[Connect GitHub] --> B[Repository inventory]
  B --> C[Audit and policy inspection]
  C --> D[Dry-run and review]
  D --> E[Structured report]
  B --> F[GitHub Studio: PRs and workflows]
```

## Quick help

Start the Control Center from the repository root:

```bash
python sam_app.py
```

The local interface binds to loopback by default. For GitHub Studio setup, token scope, and upload limits, use [GitHub Studio README](github-studio/README.md). Check [Getting started](GETTING_STARTED.md), [FAQ](FAQ.md), and [Support](SUPPORT.md) for the general workflow.

## Useful links

[README](README.md) · [Getting started](GETTING_STARTED.md) · [Project Atlas](PROJECT_ATLAS.md) · [GitHub Studio](github-studio/README.md) · [FAQ](FAQ.md) · [Support](SUPPORT.md)