## Cursor Cloud specific instructions

This is a **static web app** (vanilla HTML/CSS/JS, no build system, no package manager, no backend).

### Running the dev server

```bash
python3 -m http.server 8080
```

Then open `http://localhost:8080/` in a browser. Web Workers require HTTP serving — `file://` protocol will not work.

### Key notes

- No lint, test, or build tooling exists in the project. No `package.json`, no `node_modules`.
- JSZip is loaded from CDN (`cdnjs.cloudflare.com`) at runtime — internet access is required for the "batch download as ZIP" feature.
- Image compression runs client-side via Canvas API and Web Workers (`compressWorker.js` uses `OffscreenCanvas`).
- All source files are in the repository root: `index.html`, `script.js`, `compressWorker.js`, `background.js`, `style.css`.
