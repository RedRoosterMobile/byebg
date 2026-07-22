"""Local-only background removal server."""
from contextlib import asynccontextmanager
from io import BytesIO
import os
from pathlib import Path

# ponytail: torchvision deformable convolution falls back to CPU on MPS; remove when MPS supports it.
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
import numpy as np
from PIL import Image, UnidentifiedImageError
import torch
from transformers import AutoModelForImageSegmentation

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000
MODEL_INPUT_SIZE = (1024, 1024)
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


def model_path() -> Path:
    path = os.environ.get("RMBG_MODEL_PATH")
    if not path:
        raise RuntimeError("RMBG_MODEL_PATH is not set. Copy .env.example to .env or export it.")
    folder = Path(path).expanduser()
    if not folder.is_dir():
        raise RuntimeError(f"RMBG_MODEL_PATH is not a directory: {folder}")
    missing = [name for name in ("config.json", "model.safetensors") if not (folder / name).is_file()]
    if missing:
        raise RuntimeError(f"RMBG_MODEL_PATH must be a model snapshot; missing {', '.join(missing)} in {folder}")
    return folder


def load_model(path: Path):
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    try:
        model = AutoModelForImageSegmentation.from_pretrained(
            str(path), local_files_only=True, trust_remote_code=True
        ).to(device).eval()
    except Exception as exc:
        raise RuntimeError(f"Could not load local RMBG model from {path}: {exc}") from exc
    return model, device


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model, app.state.device = load_model(model_path())
    yield


app = FastAPI(title="ByeByeBG", lifespan=lifespan)


def remove_background(image: Image.Image) -> Image.Image:
    source = image.convert("RGB")
    resized = source.resize(MODEL_INPUT_SIZE, Image.Resampling.LANCZOS)
    tensor = torch.from_numpy(np.asarray(resized).copy()).permute(2, 0, 1).float().div(255).unsqueeze(0)
    with torch.inference_mode():
        prediction = app.state.model(tensor.to(app.state.device))[-1].sigmoid()[0, 0].cpu()
    alpha = Image.fromarray((prediction.numpy() * 255).clip(0, 255).astype("uint8"), "L")
    alpha = alpha.resize(source.size, Image.Resampling.LANCZOS)
    source.putalpha(alpha)
    return source


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/remove-background")
async def remove_background_endpoint(file: UploadFile = File(...)):
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image is larger than 20 MB.")
    try:
        with Image.open(BytesIO(data)) as opened:
            if opened.format not in ALLOWED_FORMATS:
                raise HTTPException(415, "Use a PNG, JPEG, or WebP image.")
            if opened.width * opened.height > MAX_PIXELS:
                raise HTTPException(413, "Image has too many pixels.")
            image = opened.copy()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise HTTPException(415, "Use a valid PNG, JPEG, or WebP image.")

    output = BytesIO()
    remove_background(image).save(output, "PNG")
    output.seek(0)
    return StreamingResponse(output, media_type="image/png", headers={"Content-Disposition": 'attachment; filename="no-background.png"'})
