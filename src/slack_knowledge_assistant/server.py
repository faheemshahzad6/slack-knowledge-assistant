"""Start and stop a local mlx_lm.server for one run."""

from __future__ import annotations

import subprocess
import sys
import time
from contextlib import contextmanager

import httpx


@contextmanager
def mlx_server(model: str, port: int):
    proc = subprocess.Popen([sys.executable, "-m", "mlx_lm", "server", "--model", model, "--port", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(600):
            try:
                if httpx.get(f"http://127.0.0.1:{port}/v1/models", timeout=2).status_code == 200:
                    break
            except httpx.TransportError:
                pass
            if proc.poll() is not None:
                raise RuntimeError("mlx_lm server exited")
            time.sleep(1)
        yield f"http://127.0.0.1:{port}"
    finally:
        proc.terminate()
        proc.wait(timeout=30)
