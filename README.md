# ByeByeBG

A local, single-image background remover using BRIA RMBG-2.0. Images are held in memory only and the server never downloads model weights.

## Setup

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.lock
cp .env.example .env
./run.sh
```

Set `RMBG_MODEL_PATH` in `.env` to the **snapshot directory** that contains `config.json` and `model.safetensors`, not the Hugging Face cache repository directory. The supplied example points at the existing local model. The app starts at http://127.0.0.1:8000.

To confirm the local endpoint with the fixture image after setup:

```bash
.venv/bin/python smoke.py
```

The smoke check starts a temporary local server, posts `fixtures/tiny.jpg`, and asserts the result is a PNG with an alpha channel.
