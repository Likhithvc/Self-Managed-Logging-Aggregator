import json
import sys
import time
from typing import List

try:
    import httpx
except Exception:
    print("httpx not installed; please install requirements.txt", file=sys.stderr)
    sys.exit(2)

BASE = "http://127.0.0.1:8000"
PATHS: List[str] = ["/health", "/alerts", "/metrics"]

def main() -> int:
    time.sleep(1.0)
    ok = True
    for p in PATHS:
        url = f"{BASE}{p}"
        try:
            r = httpx.get(url, timeout=10)
            print(f"\n=== {p} {r.status_code} ===")
            ct = r.headers.get("content-type", "")
            if "json" in ct.lower():
                print(json.dumps(r.json(), indent=2))
            else:
                text = r.text
                print(text[:1000])
            if r.status_code >= 400:
                ok = False
        except Exception as e:
            ok = False
            print(f"{p} ERROR: {e}")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
