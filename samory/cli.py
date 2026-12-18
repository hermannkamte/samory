import sys
from .service import find_running, spawn_headless

def add(urls):
    c = find_running() or spawn_headless()
    if not c: print("service SAMORY indisponible", file=sys.stderr); return 1
    for u in urls:
        r = c.post("/api/add", {"url": u}); print(r.get("id") or r.get("duplicate"), r.get("engine", ""), r.get("reason", ""))
    return 0
