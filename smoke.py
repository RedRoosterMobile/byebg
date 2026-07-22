"""Run a real local endpoint smoke check (requires RMBG_MODEL_PATH)."""
import io
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request

from PIL import Image

ROOT = Path(__file__).parent
if not os.environ.get("RMBG_MODEL_PATH") and (ROOT / ".env").is_file():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("RMBG_MODEL_PATH="):
            os.environ["RMBG_MODEL_PATH"] = line.split("=", 1)[1]

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]

process = subprocess.Popen([str(ROOT / ".venv/bin/python"), "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT)
try:
    deadline = time.time() + 180
    while True:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2).read()
            break
        except OSError:
            if process.poll() is not None:
                raise RuntimeError("Server stopped during startup")
            if time.time() > deadline:
                raise RuntimeError("Server did not start within 180 seconds")
            time.sleep(1)

    boundary = "ByeByeBGSmoke"
    image = (ROOT / "fixtures/tiny.jpg").read_bytes()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"tiny.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n").encode() + image + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}/remove-background", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})
    result = urllib.request.urlopen(request, timeout=180).read()
    assert result.startswith(b"\x89PNG\r\n\x1a\n")
    assert Image.open(io.BytesIO(result)).mode == "RGBA"
    print("smoke check passed")
finally:
    process.terminate()
    process.wait(timeout=10)
