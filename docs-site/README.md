# Documentation Website

An interactive, self-contained docs site for the Blockchain Transaction
Intelligence project. It covers the problem statement, solution, architecture
(HLD/LLD with diagrams), core logic (rules, risk scoring, reconciliation), data
model, API reference, the full setup guide, and a versioned changelog.

## View it

It's a static site with **no build step**.

- **Quickest:** open `docs-site/index.html` directly in your browser.
- **Recommended (for clean routing + diagrams):** serve the folder:

  ```powershell
  # Python (any OS)
  cd docs-site
  python -m http.server 4173
  # then open http://localhost:4173
  ```

  ```powershell
  # or Node
  npx serve docs-site
  ```

> Diagrams are rendered client-side with Mermaid via CDN, so an internet
> connection is needed the first time for the diagram library to load.

## Keep it in sync with the project

This site is versioned with the codebase using **semantic versioning**. When the
project changes, update one file — [assets/version.js](assets/version.js):

1. Bump `DOCS_VERSION`:
   - **MAJOR** — breaking architecture change (e.g. new blockchain network or data model)
  - **MINOR** — new feature/capability (e.g. audience-profile investigation)
   - **PATCH** — fixes, docs, small tweaks
2. Prepend a new entry to `DOCS_CHANGELOG` (newest first).

The header version badge and the **Changelog** page update automatically.

Content lives in [index.html](index.html) as clearly-labelled `<section>` blocks
(one per sidebar item), styled by [assets/styles.css](assets/styles.css) with
interactivity in [assets/app.js](assets/app.js).

## Structure

| File                 | Purpose                                         |
| -------------------- | ----------------------------------------------- |
| `index.html`         | All content sections + Mermaid diagrams         |
| `assets/styles.css`  | Design system (dark/light, layout, components)  |
| `assets/app.js`      | Routing, theme, search, copy, changelog render  |
| `assets/version.js`  | **Single source of truth** for version + log    |
