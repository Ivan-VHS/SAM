# SAM GitHub Studio

SAM GitHub Studio is a static browser workbench for day-to-day GitHub repository operations. It complements Gatehouse: Gatehouse owns merge eligibility and the safe auto-merge request; Studio owns repository browsing, file delivery, pull-request visibility and workflow inspection.

## Launch

Open this folder through a static host (GitHub Pages works) or serve the repository root locally:

~~~sh
python -m http.server 8080
~~~

Visit http://localhost:8080/github-studio/.

## Connect safely

Create a fine-grained personal access token restricted to the repositories you intend to operate on. Use only:
- Metadata: read-only
- Contents: read and write
- Pull requests: read-only
- Actions: read-only

For writes under .github/workflows, GitHub also requires Workflows: write. Do not grant administration or secrets permissions to this Studio slice.

Paste the token into the connection form. The token is held in JavaScript memory only; it is not written to localStorage, sessionStorage, cookies, IndexedDB, or a repository file. Disconnect or reload to discard it.

For a multi-user or public production deployment, use a reviewed GitHub App authorization flow and a trusted backend rather than asking users to paste tokens into a shared host.

## File delivery

### Regular repository files
Select a repository and branch, choose files or a folder, select the destination and commit message, then upload. Uploads are sequential. Existing paths are not replaced unless overwrite is explicitly enabled; Studio reads the current blob SHA before updating.

Regular repository uploads have a conservative 25 MiB per-file cap. GitHub warns on large Git objects above 50 MiB, blocks regular Git files above 100 MiB, and recommends Git LFS for larger working-tree assets. See https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github.

### Release binaries
Choose Draft Release assets and provide a new tag. Studio creates a draft release and uploads the selected files as raw binary assets. An existing tag is not reused; the draft remains unpublished for human inspection.

For large files that are continuously edited inside the working tree, configure Git LFS and use a native Git client. Release assets are suited to distributable archives, installers, builds and media bundles.

## Safety boundaries
- No merge, force-push, branch-protection, ruleset, secret or repository-administration operation is exposed.
- Credential-like filenames (.env, .npmrc, private keys and certificate bundles) are blocked.
- Small text/config files receive a basic secret-pattern scan. This is a convenience check, not a full secret scanner.
- Repository paths reject traversal segments and encoded traversal.
- Existing files require explicit overwrite consent and a fresh blob SHA.
- Release uploads create draft releases only; publishing remains a separate GitHub action.
- The browser app talks directly to GitHub APIs. The host origin, browser extensions and device remain part of the trust boundary.

## Catalogue
capabilities.json contains exactly 500 distinct capability records in 20 groups of 25. "available" marks workflows exposed by this version of Studio; "proposed" marks a roadmap idea, not a claimed implementation.

Run repository-root checks:
~~~sh
node --test github-studio/core.test.mjs
node github-studio/validate-capabilities.mjs
~~~
