import os
import socket
import subprocess
import sys
import time
import urllib.request

from app.service import app


def request(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as response:
        return response.status


def start(port):
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.service:app", "--host", "127.0.0.1", "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        if process.poll() is not None:
            raise RuntimeError("Service did not start")
        try:
            if request(port) == 200:
                return process
        except OSError:
            time.sleep(0.1)
    process.terminate()
    raise RuntimeError("Service readiness timeout")


def test_tc017_actual_service_start_stop_restart_forecast_only():
    assert app.state.with_ui is False
    assert not any(any(word in route.path for word in ("vehicle", "charging", "optimizer")) for route in app.routes)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = start(port)
    process.terminate()
    assert process.wait(timeout=10) is not None
    process = start(port)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/forecast", timeout=3) as response:
            assert response.status == 200
    finally:
        process.terminate()
        process.wait(timeout=10)
