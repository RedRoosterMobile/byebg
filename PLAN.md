# ByeByeBG plan

A standalone, local web app that accepts one image and returns a transparent PNG using BRIA RMBG-2.0.

## Scope

- One page: upload/drop an image, remove its background, preview and download the PNG.
- Local-only server. No accounts, database, stored uploads, queue, or cloud deployment.
- A separate Python virtual environment and dependency manifest; it does not import code from `trellis-mac`.
- The model is loaded from a user-configured local folder. It must never download weights unless the user explicitly chooses to.

## Existing model

Use this already-downloaded snapshot:

```text
/Users/thomasranker/.cache/huggingface/hub/models--briaai--RMBG-2.0/snapshots/5df4c9c76d8170882c34f6986e848ee07fd0ba43
```

The app will read it from `RMBG_MODEL_PATH`. A Hugging Face cache *repository* directory is not sufficient; point to the `snapshots/<revision>` directory containing `config.json` and `model.safetensors`.

## Implementation steps

1. Create an isolated `.venv` and a minimal `pyproject.toml` for `torch`, `transformers`, Pillow, FastAPI, and Uvicorn.
   - Pin tested versions in a lock file.
   - Do not install TRELLIS, DINOv3, or any 3D dependencies.

2. Add `.env.example`:

   ```dotenv
   RMBG_MODEL_PATH=/Users/thomasranker/.cache/huggingface/hub/models--briaai--RMBG-2.0/snapshots/5df4c9c76d8170882c34f6986e848ee07fd0ba43
   ```

   At startup, validate that directory and fail clearly if `config.json` or the weights are missing. Load with Transformers in local-only mode, so a typo cannot trigger a download. Prefer MPS on Apple Silicon, otherwise CPU.

3. Add one `POST /remove-background` endpoint.
   - Accept PNG, JPEG, and WebP only.
   - Reject oversized uploads before decoding.
   - Run RMBG once, resize its alpha mask to the source dimensions, and attach it as the source image's alpha channel.
   - Return a PNG directly; retain nothing on disk.

4. Add a dependency-free single-page UI served by the same app.
   - File picker/drop zone, submit button, working/error state, transparent checkerboard preview, and download link.
   - Browser-side preview only; no frontend build system.

5. Add `run.sh` to start the isolated app and a short README with setup, model-path configuration, and the local URL.

6. Add one runnable smoke check using a small fixture image: call the endpoint and assert the response is a PNG with an alpha channel.

## Definition of done

With `RMBG_MODEL_PATH` set to the snapshot above, `./run.sh` opens a local web app; uploading a JPEG returns a downloadable transparent PNG. No package or model weight is downloaded, and no file persists after the response.

## Later only if needed

Add batch jobs, manual mask editing, persistent storage, authentication, rate limiting, or cloud/GPU deployment only when this stops being a personal local tool.
