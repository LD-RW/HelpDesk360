# Maintain the handbook

The source of the handbook is the Markdown under docs/. The navigation tree and extensions live in mkdocs.yml. See [ADR 0005](adr/0005-handbook.md) for the design. Readers need only [the normal startup command](getting-started/launch.md). The URL is https://localhost:8443/docs/ before and after login.

## Build with Docker

At the repository root, with Docker running, check the documentation alone with

```bash
docker build -f ops/gateway.Dockerfile --target handbook .
```

The Python stage installs ops/docs.txt and uses the locally packaged Mermaid renderer from the Node stage. A strict documentation build blocks the image on missing links. Run `ops/up` to rebuild and serve the complete gateway. The deployed files do not need an external search provider or a diagram CDN.

## Preview with live reload

Use a POSIX terminal, or Ubuntu inside WSL on Windows. Install Python 3.13, uv and Node 24 with npm for this optional workflow. From the repository root run

```bash
npm ci --prefix web
uv venv --python 3.13 .docs-env
uv pip sync --python .docs-env/bin/python ops/docs.txt
.docs-env/bin/mkdocs build --strict
.docs-env/bin/mkdocs serve
```

The HTML build goes to the ignored site/ directory. Open http://127.0.0.1:8001/ to preview changes without the application. Stop with Ctrl+C. The local application links still require ops/up. A missing renderer error means the web packages have not been installed. If the port is occupied, use `.docs-env/bin/mkdocs serve -a 127.0.0.1:8002`.

## Edit and review

1. Make changes in Markdown. Use relative links to other Markdown files. Place new pages in the navigation in mkdocs.yml. A subdirectory README.md becomes that section's index.
2. Keep installation, user, API and operations instructions consistent. Write commands from the project root and mark OS-specific shells. Never include secrets, actual ticket content or personal details.
3. Use fenced mermaid blocks for diagrams. The template loads the local renderer on diagram pages. The hook in ops/handbook/assets.py copies the installed browser bundle. The documentation-specific NGINX policy allows the theme's inline initialization only on the static documentation path.
4. Rebuild in strict mode, open the relevant pages on a desktop and a phone-width window, test search and inspect diagram rendering. Check the generated app links under /docs/. Do not commit site/, .docs-env/ or node_modules/.
5. When changing dependencies, edit ops/docs.in, regenerate ops/docs.txt with `uv pip compile --python .docs-env/bin/python ops/docs.in --output-file ops/docs.txt` and review the lock changes. The JavaScript diagram library and application font are locked in web/package-lock.json.

## Maintenance window

The pinned Material theme prints an end-of-life notice for 5 May 2027. Plan a supported theme update or replacement before then. Keep the Markdown sources and verify navigation, search, local diagrams, mobile layouts and the gateway policy again after any theme change.
