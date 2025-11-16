import os
import sys
import time
import json
import subprocess
from typing import Optional

try:
    import httpx
except Exception:
    print("httpx not installed; please install requirements.txt", file=sys.stderr)
    sys.exit(2)

HOST = os.environ.get("APP_HOST", "127.0.0.1")
PORT = int(os.environ.get("APP_PORT", "8000"))
BASE = f"http://{HOST}:{PORT}"


def wait_for_server(timeout: float = 30.0) -> bool:
    start = time.time()
    last_err: Optional[Exception] = None
    while time.time() - start < timeout:
        try:
            r = httpx.get(f"{BASE}/health", timeout=2)
            if r.status_code == 200:
                return True
        except Exception as e:
            last_err = e
        time.sleep(0.5)
    if last_err:
        print(f"Server not ready: {last_err}", file=sys.stderr)
    return False


def print_endpoint(path: str) -> bool:
    url = f"{BASE}{path}"
    try:
        r = httpx.get(url, timeout=10)
        print(f"\n=== {path} {r.status_code} ===")
        ct = r.headers.get("content-type", "")
        if "json" in ct.lower():
            print(json.dumps(r.json(), indent=2))
        else:
            print(r.text[:2000])
        return r.status_code < 400
    except Exception as e:
        print(f"{path} ERROR: {e}")
        return False


def main() -> int:
    # Start server subprocess
    cmd = [sys.executable, "-m", "src.main"]
    print("Starting server:", " ".join(cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    # Stream a few lines to confirm startup
    ready = False
    start_time = time.time()
    while time.time() - start_time < 5.0 and proc.poll() is None:
        line = proc.stdout.readline()
        if not line:
            break
        print(line.rstrip())
        if "Uvicorn running on" in line:
            ready = True
            break

    # Wait for readiness on /health
    if not wait_for_server(30.0):
        print("Server failed to become ready within timeout", file=sys.stderr)
        try:
            proc.terminate()
        except Exception:
            pass
        return 1

    ok = True
    ok &= print_endpoint("/health")
    ok &= print_endpoint("/alerts")
    ok &= print_endpoint("/metrics")

    # Stop server
    try:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    except Exception:
        pass

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
