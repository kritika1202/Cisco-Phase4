import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pytest


@pytest.fixture
def api(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    project_root = str(Path(__file__).resolve().parents[1])
    env["PYTHONPATH"] = os.pathsep.join(filter(None, (project_root, env.get("PYTHONPATH"))))
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(port), "--log-level", "error"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        cwd=tmp_path,
        env=env,
    )

    def request(method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = Request(base_url + path, data=data, method=method,
                      headers={"Content-Type": "application/json"})
        try:
            response = urlopen(req, timeout=3)
        except HTTPError as exc:
            response = exc
        with response:
            return response.status, json.load(response)

    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError(f"API failed to start: {process.stderr.read().decode()}")
            try:
                request("GET", "/health")
                break
            except URLError:
                time.sleep(0.1)
        else:
            raise RuntimeError("API did not start within 10 seconds")
        yield request
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=5)
        process.stderr.close()


def test_http_workflow_preserves_state_and_maps_errors(api):
    router = {
        "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
        "ip_address": "192.168.10.1", "status": "online",
    }
    switch = {
        "device_id": "SW-102", "name": "Floor Switch", "device_type": "switch",
        "ip_address": "192.168.10.2", "status": "online",
    }
    assert api("GET", "/health") == (200, {"status": "ok"})
    assert api("GET", "/devices/summary")[1]["total_devices"] == 0
    assert api("POST", "/devices", router) == (201, router)
    assert api("POST", "/devices", switch) == (201, switch)
    assert api("POST", "/devices", router) == (409, {"detail": "Device ID already exists"})
    assert api("GET", "/devices/missing") == (404, {"detail": "Device not found"})
    assert api("GET", "/devices/missing/probe") == (404, {"detail": "Device not found"})
    assert api("PATCH", "/devices/RTR-101/status", {"status": "bad"})[0] == 422
    assert api("GET", "/devices/summary") == (200, {
        "total_devices": 2, "online_count": 2, "offline_count": 0,
        "device_types": ["router", "switch"],
    })
    for _ in range(2):
        assert api("PATCH", "/devices/RTR-101/status", {"status": "offline"})[0] == 200
    assert api("GET", "/devices/summary")[1]["offline_count"] == 1
    alerts = api("GET", "/alerts")[1]
    assert len(alerts) == 1 and alerts[0]["device_id"] == "RTR-101"
    assert api("GET", "/devices/RTR-101/probe") == (200, {
        "device_id": "RTR-101", "reachable": True, "simulated": True,
    })
    assert api("GET", "/devices/RTR-101")[1]["status"] == "offline"
    assert api("GET", "/alerts")[1] == alerts


def test_concurrent_requests_preserve_duplicate_and_alert_rules(api):
    device = {
        "device_id": "RTR-101", "name": "Branch Router", "device_type": "router",
        "ip_address": "192.168.10.1", "status": "online",
    }
    with ThreadPoolExecutor(max_workers=4) as executor:
        registrations = list(executor.map(lambda _: api("POST", "/devices", device), range(4)))
        updates = list(executor.map(
            lambda _: api("PATCH", "/devices/RTR-101/status", {"status": "offline"}),
            range(4),
        ))
    assert sorted(result[0] for result in registrations) == [201, 409, 409, 409]
    assert all(result[0] == 200 for result in updates)
    assert len(api("GET", "/alerts")[1]) == 1
