## Cursor Cloud specific instructions

This is a **static single-page web application** (vanilla HTML/CSS/JS, no build system, no package manager). All image compression runs client-side in the browser.

### Running the dev server

```bash
python3 -m http.server 8080
```

Then open `http://localhost:8080/` in Chrome. Any static HTTP server works (`npx serve`, `npx http-server`, etc.), but `python3 -m http.server` has zero dependencies.

### Key caveats

- **Must be served over HTTP** — Web Workers and `OffscreenCanvas.convertToBlob()` require a proper origin; `file://` will not work.
- **JSZip is loaded from CDN** (`cdnjs.cloudflare.com`) — internet access is required for the "打包下载" (batch download as ZIP) feature.
- **No lint, no tests, no build step** — there are no `package.json`, no test framework, and no linter configured. The project is plain static files served as-is.
