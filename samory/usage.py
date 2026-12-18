"""Consommation réelle (octets mesurés sur les transferts), par heure ; plafonds journalier/mensuel."""
import time, threading
from . import paths, store

FILE = "usage.json"
KEEP_DAYS = 120


class Usage:
    def __init__(self):
        self.path = paths.file(FILE)
        self.data = store.read(self.path, {"hours": {}})
        self.lock = threading.Lock()
        self.dirty = False
        self.samples = []             # (t, octets/s) — courbe temps réel, données réelles uniquement

    @staticmethod
    def _h(t=None): return time.strftime("%Y-%m-%dT%H", time.localtime(t or time.time()))

    def add(self, nbytes: int):
        if nbytes <= 0: return
        with self.lock:
            h = self._h(); self.data["hours"][h] = self.data["hours"].get(h, 0) + int(nbytes); self.dirty = True

    def sample(self, bps: int):
        now = time.time()
        self.samples.append((now, bps))
        cut = now - 600
        while self.samples and self.samples[0][0] < cut: self.samples.pop(0)

    def today(self) -> int:
        p = time.strftime("%Y-%m-%d")
        return sum(v for k, v in self.data["hours"].items() if k.startswith(p))

    def month(self) -> int:
        p = time.strftime("%Y-%m")
        return sum(v for k, v in self.data["hours"].items() if k.startswith(p))

    def last_24h(self) -> list:
        now = time.time()
        return [self.data["hours"].get(self._h(now - i * 3600), 0) for i in range(23, -1, -1)]

    def avg_speed(self, window=60) -> float:
        cut = time.time() - window
        v = [s for t, s in self.samples if t >= cut]
        return sum(v) / len(v) if v else 0.0

    def flush(self):
        with self.lock:
            if not self.dirty: return
            keep = sorted(self.data["hours"])[-KEEP_DAYS * 24:]
            self.data["hours"] = {k: self.data["hours"][k] for k in keep}
            store.write(self.path, self.data); self.dirty = False

    def caps(self, cfg) -> dict:
        d, m = cfg.get("daily_cap_mb", 0) * 1048576, cfg.get("monthly_cap_mb", 0) * 1048576
        t, mo = self.today(), self.month()
        return {"today": t, "month": mo, "daily_cap": d, "monthly_cap": m,
                "daily_exceeded": bool(d and t >= d), "monthly_exceeded": bool(m and mo >= m)}
