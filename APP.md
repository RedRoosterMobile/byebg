# macOS Tauri app plan

Turn ByeByeBG's existing local FastAPI service into a signed, double-clickable macOS app. Keep the model in the user's Hugging Face cache or a user-selected local folder; do not bundle its multi-gigabyte weights.

## Target

- `ByeByeBG.app` opens a native macOS window with the existing upload, preview, and download workflow.
- The Python inference service starts only for the app, listens on a random loopback port, and is stopped when the app exits.
- The user chooses the RMBG snapshot folder on first launch. The selection is persisted by Tauri; model loading remains `local_files_only=True`.
- Development remains simple: `./run.sh` continues to run the browser version.

## Architecture

```text
Tauri window (existing index.html) -> http://127.0.0.1:<random-port>/remove-background
                                      ^
                           packaged Python sidecar (app.py)
                                      ^
                        RMBG snapshot selected by the user
```

Use Tauri 2 and its built-in sidecar process support. Do not rewrite RMBG inference in Rust or introduce a frontend framework: the current dependency-free HTML page can be served by the sidecar unchanged.

## Steps

1. **Make the Python service app-friendly.**
   - Add `PORT` support (already used by `run.sh`) and a `/health` endpoint that reports readiness after the model is loaded.
   - Let `RMBG_MODEL_PATH` be passed to the process environment; keep all validation and `local_files_only=True` behavior in `app.py`.
   - Restrict the server to `127.0.0.1` and retain in-memory uploads/results.

2. **Create the minimal Tauri shell.**
   - Initialize Tauri 2 under `src-tauri/` with a plain static frontend directory containing the existing `index.html`.
   - Configure one macOS window, a useful app name/icon, and strict capabilities that allow only the local app workflow and the sidecar.
   - Add a small Rust startup command that chooses an available loopback port, starts the sidecar, polls `/health`, then opens the UI. Shut the child down on exit.

3. **Handle first-run model selection.**
   - On launch, look for the saved model path, then the known Hugging Face snapshot path.
   - If neither validates, show a native folder picker and explain that the folder must contain `config.json` and `model.safetensors`.
   - Save only the selected path in Tauri app data; never copy, download, or bundle model weights.

4. **Package the Python sidecar.**
   - Build a standalone macOS executable from `app.py` with PyInstaller, including the Python modules required by Torch, Transformers, Pillow, FastAPI, and RMBG's trusted model code.
   - Register the architecture-specific sidecar binary in `tauri.conf.json`. Build separately for Apple Silicon and Intel unless universal packaging is proven to work with the installed Torch build.
   - Keep model weights external. Document the expected disk footprint and the required snapshot directory.

5. **Wire the UI to the running service.**
   - Replace the relative `fetch('/remove-background')` URL with the loopback base URL supplied by Tauri at startup (or inject it into the page before loading).
   - Keep browser-based preview/download. Verify that downloads land in the normal macOS Downloads location and that the file name remains `no-background.png`.

6. **Add build commands and documentation.**
   - Add `npm` scripts for Tauri development and macOS builds, plus a Python-sidecar build script.
   - Update `README.md` with prerequisites (Xcode Command Line Tools, Rust, Node, Python), development commands, model selection, and `ByeByeBG.app` installation.
   - Keep `./run.sh` and `smoke.py` as the lightweight browser/service path.

7. **Verify on macOS.**
   - Run the existing endpoint smoke test against the sidecar.
   - Launch the packaged `.app` with no saved configuration, select the model snapshot, process `fixtures/tiny.jpg`, and confirm the output is an RGBA PNG.
   - Quit and relaunch to confirm the saved path works, then test a missing model path produces a clear recovery prompt and no network download.

## Definition of done

On a Mac matching the built architecture, a user can open `ByeByeBG.app`, choose an already-downloaded RMBG snapshot once, remove a JPEG/PNG/WebP background, and download a transparent PNG. The app has no required terminal, browser server, cloud account, upload persistence, or model download.

## Explicit non-goals

- Windows/Linux packages, auto-updates, code signing/notarization, batch processing, background editing, or model download management.
- Bundling RMBG model weights in the app.
- Replacing the working Python inference implementation or adding React/Vite solely for the desktop wrapper.
