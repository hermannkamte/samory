"""Noyau : file d'attente, ordonnancement, moteurs, plafonds, doublons, historique. Aucune dépendance à l'interface."""
import re, os, json, threading, time, uuid, urllib.parse, pathlib
from . import __version__, browsers, config, paths, secret, security, sources, store
from .engines import ytdlp
from .engines.aria2 import Aria2Engine
from .engines.ytdlp import YtdlpEngine
from .engines.base import EngineError, which, version_of
from .netgov import Governor
from .usage import Usage

ACTIVE = ("starting", "active")
FINAL = ("done", "error", "cancelled")
PROTO = 2                 # version du protocole application <-> extension
MIN_EXT_PROTO = 1         # en dessous : extension incompatible
JAR_WAIT = 1800           # une session transmise attend au plus 30 min dans la file
ERR_KEEP = 600            # après un échec, en-têtes/identifiants ne sont gardés que 10 min (le temps d'une reprise)
PERSIST = ("id", "url", "kind", "engine", "mode", "dest", "status", "priority", "start_at", "title", "total", "done", "error",
           "created", "finished", "path", "filename", "checksum", "est_size", "reason", "key", "category", "uploaded", "elapsed", "quality", "fmt", "log", "cookies")


def url_key(url: str, mode: str = "") -> str:
    u = urllib.parse.urlparse(url.strip())
    if u.scheme == "magnet":
        q = urllib.parse.parse_qs(u.query).get("xt", [url])[0].lower()
        return "magnet:" + q
    return f"{u.scheme.lower()}://{(u.hostname or '').lower()}{':%d' % u.port if u.port else ''}{u.path.rstrip('/') or '/'}?{u.query}|{mode}"


CATS = {"video": ("mp4", "mkv", "webm", "avi", "mov", "m4v", "ts", "flv", "wmv"), "audio": ("mp3", "m4a", "opus", "flac", "wav", "aac", "ogg", "wma"),
        "archive": ("zip", "rar", "7z", "tar", "gz", "bz2", "xz", "zst", "iso"), "document": ("pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "epub", "csv", "odt"),
        "program": ("exe", "msi", "dmg", "deb", "rpm", "apk", "appimage", "msix")}
VIDEO_FMT, AUDIO_FMT = ("mp4", "mkv", "webm"), ("mp3", "m4a", "opus", "flac", "wav")


def category_of(j: dict) -> str:
    """Catégorie réelle (mode demandé, sinon extension du fichier)."""
    if j.get("mode", "").endswith("audio"): return "audio"
    if j.get("mode", "").endswith("video"): return "video"
    name = (j.get("path") or j.get("title") or urllib.parse.urlparse(j.get("url", "")).path).lower()
    ext = name.rsplit(".", 1)[-1] if "." in name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1] else ""
    for c, exts in CATS.items():
        if ext in exts: return c
    return "video" if j.get("engine") == "ytdlp" else "other"


def ffmpeg_version(p):
    return version_of([p], "-version") if p else ""


class Manager:
    def __init__(self, cfg: dict | None = None, poll=1.0):
        self.cfg = cfg or config.load()
        self.poll = poll
        self.engines = {"aria2": Aria2Engine(self.cfg), "ytdlp": YtdlpEngine(self.cfg)}
        self.gov = Governor(self.cfg)
        self.usage = Usage()
        self.lock = threading.RLock()
        self.qpath, self.hpath, self.spath = paths.file("queue.json"), paths.file("history.json"), paths.file("secrets.json")
        self.jobs: dict[str, dict] = {j["id"]: j for j in store.read(self.qpath, [])}
        self.handles: dict[str, str] = {}          # job id -> handle moteur (volatile)
        self.base: dict[str, int] = {}             # job id -> (octets déjà comptés) pour la consommation réelle
        self.queue_paused = False
        self.stop_evt = threading.Event()
        self.thread = None
        self.dirty = False
        self.plugins = sources.load_plugins()
        for j in self.jobs.values():               # reprise après arrêt : ce qui tournait redevient « en file » (reprise sans retransfert)
            if j["status"] in ACTIVE:
                j["status"] = "queued"; j["reason"] = "reprise après redémarrage"
            j.setdefault("speed", 0); j.setdefault("conns", 0); j.setdefault("eta", None)
            if j.get("cookies") and j["status"] != "done": j["cookies"] = ""      # accord donné avant la mise à jour : périmé, nouvel essai sans session
        self.ext_seen = {}
        self.sweep_sessions(startup=True)          # reste d'un arrêt brutal : fichiers de session et secrets périmés supprimés dès le démarrage

    # ── cycle de vie ────────────────────────────────────────────────────
    def start(self):
        if self.thread: return
        self.thread = threading.Thread(target=self._loop, name="samory-manager", daemon=True)
        self.thread.start()

    def shutdown(self):
        self.stop_evt.set()
        if self.thread: self.thread.join(5)
        with self.lock:
            for jid, j in self.jobs.items():
                if j["status"] in ACTIVE:
                    h = self.handles.get(jid)
                    if h and j["engine"] == "ytdlp": self.engines["ytdlp"].stop(h)
                    j["status"] = "queued"; j["reason"] = "interrompu à la fermeture"
            self._persist(force=True)
        for e in self.engines.values():
            if hasattr(e, "shutdown"): e.shutdown()
        self.usage.flush()

    def reload_config(self, cfg: dict):
        self.cfg.clear(); self.cfg.update(cfg)
        for e in self.engines.values(): e.cfg = self.cfg
        if self.engines["aria2"].proc:
            self.engines["aria2"].set_limit(config.effective(self.cfg)["speed_limit_kbps"])

    # ── commandes ───────────────────────────────────────────────────────
    def duplicate_of(self, url: str) -> dict:
        """Doublon éventuel (sans accès réseau : le routage se fait sans sonde) : {"duplicate": "déjà dans la file"|"déjà téléchargé", ...} ou {}."""
        d = sources.route(url, probe=False, proxy=self.cfg.get("proxy", ""))
        key = url_key(d["url"], "video" if d["engine"] == "ytdlp" else "file")
        with self.lock:
            for j in self.jobs.values():
                if j["key"] == key and j["status"] not in FINAL: return {"duplicate": "déjà dans la file", "title": j.get("title") or "", "status": j["status"]}
        if self.cfg.get("skip_duplicates"):
            for h in store.read(self.hpath, []):
                if h.get("key") == key and h.get("path") and os.path.isfile(h["path"]): return {"duplicate": "déjà téléchargé", "path": h["path"], "title": h.get("title") or ""}
        return {}

    def add(self, url, mode="auto", dest_sub=None, priority=0, start_at=None, headers=None, auth=None,
            filename=None, checksum=None, force=False, local_file=None, engine=None, quality=None, fmt=None, cookies=None, jar=None, title=None) -> dict:
        url = security.check_url(url)
        headers = security.check_headers(headers)
        dest = security.check_dest(self.cfg["output_dir"], dest_sub)
        if filename: filename = security.safe_filename(filename)
        if checksum and not str(checksum).lower().startswith(("sha-1=", "sha-256=", "sha-512=", "md5=")):
            raise security.Rejected("checksum attendu au format sha-256=<hex>")
        try: cookies = browsers.valid_spec(cookies)
        except ValueError as ex: raise security.Rejected(str(ex))
        jar = security.check_jar(jar, url)
        title = re.sub(r"[\x00-\x1f]", " ", str(title or "")).strip()[:150]      # nom d'affichage (titre de la page) : jamais un nom de fichier
        quality = int(quality) if quality not in (None, "", "best", 0) else None
        if quality is not None and not 120 <= quality <= 4320: raise security.Rejected("résolution invalide")
        fmt = (fmt or "").lower() or None
        if fmt and fmt not in VIDEO_FMT + AUDIO_FMT: raise security.Rejected("format inconnu")
        d = sources.route(url, headers, probe=mode == "auto", proxy=self.cfg.get("proxy", ""), mode=mode)
        url = d["url"]
        eng = engine or d["engine"]
        if eng not in self.engines: raise security.Rejected("moteur inconnu")
        m = mode if mode != "auto" else ("video" if eng == "ytdlp" else "file")
        key = url_key(url, f"{m}:{quality or 0}:{fmt or '-'}" if (quality or fmt) else m)
        with self.lock:
            for j in self.jobs.values():
                if j["key"] == key and j["status"] not in FINAL:
                    return {**self.view(j), "duplicate": "déjà dans la file"}
            if self.cfg.get("skip_duplicates") and not force:
                for h in store.read(self.hpath, []):
                    if h.get("key") == key and h.get("path") and os.path.isfile(h["path"]):
                        return {"id": None, "duplicate": "déjà téléchargé", "path": h["path"], "title": h.get("title"), "status": "done"}
            j = {"id": uuid.uuid4().hex[:10], "url": url, "kind": d["kind"], "engine": eng, "mode": m, "dest": dest,
                 "status": "scheduled" if start_at and start_at > time.time() else "queued", "priority": int(priority),
                 "start_at": start_at, "title": filename or title, "total": 0, "done": 0, "error": "", "created": time.time(), "finished": None,
                 "path": "", "filename": filename, "checksum": checksum, "est_size": (d.get("probe") or {}).get("size"), "reason": d["reason"],
                 "key": key, "category": d.get("category", ""), "quality": quality, "fmt": fmt, "cookies": cookies, "log": [], "uploaded": 0, "elapsed": 0, "speed": 0, "conns": 0, "eta": None}
            if local_file: j["local_file"] = local_file
            self.jobs[j["id"]] = j
            self._log(j, "Ajouté — " + d["reason"])
            if headers or auth or jar:
                store.update(self.spath, {}, lambda s: (s.update({j["id"]: {"headers": headers, "auth": auth or {}, **({"jar": secret.protect(json.dumps(jar)), "jar_exp": time.time() + JAR_WAIT} if jar else {})}}), s)[1], private=True)
            if jar: self._log(j, f"Session du navigateur transmise par l'extension ({len(jar)} cookies, ce site uniquement)")
            self.dirty = True
            self._persist(force=True)
            return self.view(j)

    def _log(self, j, text):
        j.setdefault("log", []).append([round(time.time()), security.redact(str(text))[:900]]); del j["log"][:-60]

    def _get(self, jid):
        j = self.jobs.get(jid)
        if not j: raise KeyError(jid)
        return j

    def pause(self, jid):
        with self.lock:
            j = self._get(jid); h = self.handles.get(jid)
            if j["status"] in ("queued", "scheduled"): j["status"] = "paused"
            elif j["status"] in ACTIVE and h:
                if j["engine"] == "aria2": self.engines["aria2"].pause(h)
                else: self.engines["ytdlp"].stop(h)
                j["status"] = "paused"; j["speed"] = 0
            self.dirty = True

    def sessions_pending(self):
        """Tâches vidéo en échec faute de connexion, pas encore essayées avec la session de l'extension."""
        with self.lock:
            return [{"id": j["id"], "url": j["url"]} for j in self.jobs.values()
                    if j["status"] == "error" and j["engine"] == "ytdlp" and not j.get("jar_tried") and ytdlp.classify(j.get("error")) in ("auth", "cookies")]

    def attach_session(self, jid, jar):
        """Session du site transmise par l'extension (API cookies, accord de l'utilisateur) : un seul nouvel essai, jamais de boucle."""
        with self.lock:
            j = self._get(jid); jar = security.check_jar(jar, j["url"])
            if not jar: raise security.Rejected("aucun cookie reçu pour ce site")
            j["jar_tried"] = True; j["cookies"] = ""
            store.update(self.spath, {}, lambda s: (s.setdefault(jid, {}).update({"jar": secret.protect(json.dumps(jar)), "jar_exp": time.time() + JAR_WAIT}), s)[1], private=True)
            self._log(j, f"Session du navigateur transmise par l'extension ({len(jar)} cookies, ce site uniquement)")
        self.resume(jid)

    def sweep_sessions(self, startup=False):
        """Supprime les données de session devenues inutiles : tâche terminée/annulée/disparue, délai dépassé, fichiers temporaires orphelins."""
        now = time.time(); ck = paths.home() / "ck"
        def fn(sec):
            for jid in list(sec):
                e, j = sec[jid], self.jobs.get(jid)
                if not isinstance(e, dict) or j is None or j["status"] in ("done", "cancelled"): sec.pop(jid, None); continue
                if e.get("jar") and e.get("jar_exp", 0) and e["jar_exp"] < now: e.pop("jar", None); e.pop("jar_exp", None)
                if e.get("exp") and e["exp"] < now: sec.pop(jid, None)
            return sec
        with self.lock: store.update(self.spath, {}, fn, private=True)
        if ck.is_dir():
            for f in ck.iterdir():
                try:
                    if startup or now - f.stat().st_mtime > 3600: f.unlink()
                except OSError: pass

    def revoke_sessions(self):
        """Révocation immédiate : toutes les sessions transmises par l'extension sont effacées ; les tâches concernées pourront redemander."""
        def fn(sec):
            n = 0
            for e in sec.values():
                if isinstance(e, dict) and "jar" in e: e.pop("jar", None); e.pop("jar_exp", None); n += 1
                if isinstance(e, dict) and isinstance(e.get("headers"), dict): e["headers"] = {k: v for k, v in e["headers"].items() if k.lower() != "cookie"}
            self._revoked = n; return sec
        with self.lock:
            store.update(self.spath, {}, fn, private=True)
            for j in self.jobs.values(): j["jar_tried"] = False
        self.sweep_sessions(startup=True)
        return {"revoked": getattr(self, "_revoked", 0)}

    def resume(self, jid, cookies=None):
        """cookies : navigateur[:profil] choisi explicitement par l'utilisateur pour CE téléchargement (consentement) ; None = inchangé."""
        with self.lock:
            j = self._get(jid)
            if cookies is not None: j["cookies"] = browsers.valid_spec(cookies)
            if j["status"] != "paused" and not (j["status"] in ("error", "cancelled")): return
            h = self.handles.get(jid)
            if j["status"] == "paused" and h and j["engine"] == "aria2":
                self.engines["aria2"].resume(h); j["status"] = "active"
            else:
                j["status"] = "queued"; j["error"] = ""; j["reason"] = "reprise demandée"
                if h and j["engine"] == "aria2": self.engines["aria2"].cancel(h)
                self.handles.pop(jid, None)
            self.dirty = True

    def cancel(self, jid, delete_partial=False):
        with self.lock:
            j = self._get(jid); h = self.handles.pop(jid, None)
            if h: self.engines[j["engine"]].cancel(h)
            j["status"] = "cancelled"; j["speed"] = 0; j["finished"] = time.time()
            self._drop_secrets(jid); self.dirty = True

    def remove(self, jid, delete_file=False):
        with self.lock:
            j = self._get(jid)
            if j["status"] in ACTIVE + ("paused",): self.cancel(jid)
            if delete_file: self.delete_file(j)
            self.jobs.pop(jid, None); self._drop_secrets(jid); self.dirty = True

    def delete_file(self, j):
        """Supprime le fichier téléchargé (et ses restes) — uniquement s'il est dans le dossier de destination du téléchargement."""
        p = j.get("path")
        if not p: return False
        real, root = pathlib.Path(p).resolve(), pathlib.Path(j["dest"]).resolve()
        if root not in real.parents: raise security.Rejected("fichier hors du dossier de destination")
        for f in (real, pathlib.Path(str(real) + ".aria2"), pathlib.Path(str(real) + ".part")):
            try: f.unlink()
            except OSError: pass
        return True

    def target(self, jid, what):
        """Chemin à ouvrir (fichier ou dossier) pour un téléchargement ; limité au dossier de destination."""
        j = self._get(jid); dest = pathlib.Path(j["dest"]).resolve()
        if what == "folder":
            p = pathlib.Path(j["path"]).resolve().parent if j.get("path") and os.path.exists(j["path"]) else dest
        else:
            p = pathlib.Path(j.get("path") or "").resolve()
            if not (j.get("path") and p.is_file()): raise security.Rejected("fichier introuvable")
        if dest != p and dest not in p.parents: raise security.Rejected("chemin hors du dossier de destination")
        return str(p)

    def set_priority(self, jid, p):
        with self.lock: self._get(jid)["priority"] = int(p); self.dirty = True

    def schedule(self, jid, start_at):
        with self.lock:
            j = self._get(jid); j["start_at"] = start_at
            if j["status"] in ("queued", "scheduled"): j["status"] = "scheduled" if start_at and start_at > time.time() else "queued"
            self.dirty = True

    def clear_finished(self):
        with self.lock:
            for jid in [i for i, j in self.jobs.items() if j["status"] in FINAL]: self.jobs.pop(jid)
            self.dirty = True

    def set_queue_paused(self, v: bool): self.queue_paused = bool(v)

    def _expire_secrets(self, jid, drop_jar):
        """Après un échec : la session déjà essayée est effacée tout de suite ; le reste n'est gardé que le temps d'une reprise (10 min)."""
        def fn(sec):
            e = sec.get(jid)
            if isinstance(e, dict):
                if drop_jar: e.pop("jar", None); e.pop("jar_exp", None)
                e["exp"] = time.time() + ERR_KEEP
            return sec
        store.update(self.spath, {}, fn, private=True)

    def _drop_secrets(self, jid):
        store.update(self.spath, {}, lambda s: (s.pop(jid, None), s)[1], private=True)      # retourner le dictionnaire entier : retourner la valeur retirée remplaçait TOUT le fichier (secrets des autres téléchargements perdus)

    # ── boucle ──────────────────────────────────────────────────────────
    def _loop(self):
        n = 0
        while not self.stop_evt.wait(self.poll):
            try:
                self.tick(); n += 1
                if n % 2 == 0: self._persist(); self.usage.flush()
                if n % 30 == 0: self.sweep_sessions()
            except Exception as e:                      # la boucle ne doit jamais mourir
                self.last_error = security.redact(str(e))

    def tick(self):
        with self.lock:
            eff = config.effective(self.cfg)
            total_speed = 0
            for jid, j in list(self.jobs.items()):
                if j["status"] in ACTIVE and jid in self.handles:
                    self._poll(j, eff); total_speed += j.get("speed", 0)
            self.usage.sample(total_speed)
            caps = self.usage.caps(self.cfg)
            capped = caps["daily_exceeded"] or caps["monthly_exceeded"]
            now = time.time()
            if capped:
                for jid, j in self.jobs.items():
                    if j["status"] in ACTIVE and jid in self.handles:
                        self.pause(jid); j["status"] = "paused"; j["reason"] = "plafond de consommation atteint"; j["cap"] = True
            else:
                for jid, j in self.jobs.items():
                    if j.get("cap") and j["status"] == "paused":
                        j["cap"] = False; self.resume(jid)
            for j in self.jobs.values():
                if j["status"] == "scheduled" and j.get("start_at") and j["start_at"] <= now: j["status"] = "queued"
            if self.queue_paused or capped: return
            free = eff["max_concurrent"] - sum(1 for j in self.jobs.values() if j["status"] in ACTIVE)
            if free <= 0: return
            ready = sorted((j for j in self.jobs.values() if j["status"] == "queued"), key=lambda j: (-j["priority"], j["created"]))
            for j in ready[:free]:
                est = j.get("est_size") or 0
                if est and self.cfg.get("daily_cap_mb") and caps["today"] + est > caps["daily_cap"]:
                    j["reason"] = "dépasserait le plafond journalier (estimation préalable)"; continue
                ok, why = self.gov.admit(j)
                if not ok: j["reason"] = why; continue
                j["status"] = "starting"; j["reason"] = ""
                threading.Thread(target=self._launch, args=(j["id"],), daemon=True).start()

    def _launch(self, jid):
        with self.lock:
            j = self.jobs.get(jid); eff = config.effective(self.cfg)
            if not j or j["status"] != "starting": return
            job = dict(j); job.update(store.read(self.spath, {}).get(jid, {}))
            if isinstance(job.get("jar"), str):
                try: job["jar"] = json.loads(secret.unprotect(job["jar"]) or "[]")
                except ValueError: job["jar"] = []
        try:
            os.makedirs(job["dest"], exist_ok=True)
            if job["engine"] == "aria2" and job["kind"] == "http":     # taille/nom réels + détection « déjà présent » (économie de données)
                p = sources.probe_head(job["url"], job.get("headers"), proxy=self.cfg.get("proxy", ""))
                if p:
                    with self.lock: j["est_size"] = p["size"] or j.get("est_size")
                    name = job.get("filename") or (p["name"] and security.safe_filename(p["name"]))
                    if name and not job.get("filename"): job["filename"] = name          # nom du Content-Disposition (Unicode) imposé à aria2
                    if name and p["size"]:
                        f = os.path.join(job["dest"], name)
                        if os.path.isfile(f) and os.path.getsize(f) == p["size"] and not os.path.exists(f + ".aria2"):
                            with self.lock: self._finish(j, {"path": f, "total": p["size"], "done": p["size"], "name": name}, already=True)
                            return
            with self.lock: j["phase"] = "analyse"; j["detail"] = "Préparation…"
            eng = self.engines[job["engine"]]
            if not eng.available():
                raise EngineError(f"moteur {job['engine']} indisponible")
            h = eng.start(job, eff)
            with self.lock:
                if hasattr(eng, "cmdline"): self._log(j, "Commande : " + eng.cmdline(h)[:700])      # comparable à une exécution directe du moteur
                if j["status"] != "starting":          # annulé pendant le lancement
                    eng.cancel(h); return
                self.handles[jid] = h; j["status"] = "active"; self.base[jid] = j.get("done", 0); j["_t0"] = time.time()
        except Exception as e:
            with self.lock:
                j["status"] = "error"; j["error"] = security.redact(str(e))[:200]; j["finished"] = time.time(); self._log(j, "Erreur : " + j["error"])
            if st.get("raw"): self._log(j, "Sortie d'origine du moteur : " + st["raw"])

    def _poll(self, j, eff):
        jid = j["id"]; eng = self.engines[j["engine"]]
        st = eng.status(self.handles[jid])
        if st.get("followed") and st["state"] == "done":     # torrent / magnet / metalink : la vraie charge suit
            eng.forget(self.handles[jid]); self.handles[jid] = st["followed"]; self.base[jid] = 0
            st = eng.status(self.handles[jid])
        j["speed"], j["conns"], j["eta"] = st["speed"], st["conns"], st["eta"]
        ph = st.get("phase") or ("telechargement" if st["speed"] or st["done"] else "connexion")
        if ph != j.get("phase"): self._log(j, {"analyse": "Analyse du lien", "connexion": "Connexion au serveur", "telechargement": "Téléchargement", "fusion": "Fusion FFmpeg", "conversion": "Conversion"}.get(ph, ph))
        j["phase"] = ph; j["detail"] = st.get("detail", ""); j["bitmap"] = st.get("bitmap")
        if st["total"]: j["total"] = st["total"]
        if st["name"]: j["title"] = st["name"]
        delta = max(0, st["done"] - self.base.get(jid, 0))
        up = st.get("uploaded", 0)
        if delta or up - j.get("uploaded", 0) > 0:
            inc = delta + max(0, up - j.get("uploaded", 0))
            self.usage.add(inc); self.gov.record(j, delta, max(0, up - j.get("uploaded", 0)))
        self.base[jid] = max(self.base.get(jid, 0), st["done"]); j["done"] = max(j["done"], st["done"]) if j["engine"] == "aria2" else st["done"]
        j["uploaded"] = up
        self.dirty = True
        if st["state"] == "done": self._finish(j, st)
        elif st["state"] == "error":
            j["status"] = "error"; j["error"] = ytdlp.MSG_RETRIED if (j.get("jar_tried") and ytdlp.classify(st["error"]) == "auth") else st["error"]; j["finished"] = time.time(); j["speed"] = 0; j["phase"] = "erreur"; self._log(j, "Erreur : " + j["error"])
            if st.get("raw"): self._log(j, "Sortie d'origine du moteur : " + st["raw"])
            eng.forget(self.handles.pop(jid, "")); self._expire_secrets(jid, bool(j.get("jar_tried")))      # secrets conservés : une reprise (nouvelle session, nouvel essai) en a besoin ; retirés à la fin, à l'annulation ou à la suppression
        elif st["state"] == "paused" and j["status"] == "active": j["status"] = "paused"

    def _finish(self, j, st, already=False):
        jid = j["id"]; h = self.handles.pop(jid, None)
        if h: self.engines[j["engine"]].forget(h)
        path = st.get("path") or os.path.join(j["dest"], st.get("name", ""))
        problem = ""
        try:
            real = pathlib.Path(path).resolve(); root = pathlib.Path(j["dest"]).resolve()
            if root != real and root not in real.parents: problem = "fichier hors du dossier de destination"
        except OSError: pass
        j.update(status="error" if problem else "done", error=problem, path=path, finished=time.time(), speed=0, eta=None, conns=0)
        if st.get("total"): j["total"] = j["done"] = st["total"]
        if already: j["reason"] = "déjà présent : aucun octet retransféré"
        self._log(j, "Terminé — " + (j["reason"] if already else os.path.basename(path)))
        self._drop_secrets(jid)
        if not problem:
            entry = {"id": jid, "url": j["url"], "key": j["key"], "mode": j["mode"], "engine": j["engine"], "title": j["title"] or os.path.basename(path),
                     "path": path, "size": j["total"], "time": time.strftime("%Y-%m-%d %H:%M"), "already": already}
            store.update(self.hpath, [], lambda h: ([entry] + h)[:500])
        self.dirty = True

    # ── lecture ─────────────────────────────────────────────────────────
    def view(self, j) -> dict:
        v = {k: j.get(k) for k in PERSIST + ("speed", "conns", "eta", "phase", "detail", "bitmap")}
        v["cat"] = category_of(j)
        v["err_kind"] = ytdlp.classify(j.get("error")) if j.get("status") == "error" else ""
        v["avg_speed"] = (j["done"] / max(1, time.time() - (j.get("_t0") or time.time()) )) if j["status"] in ACTIVE and j.get("_t0") else 0
        v["remaining"] = max(0, (j["total"] or 0) - (j["done"] or 0)) if j["total"] else None
        return v

    def state(self) -> dict:
        with self.lock:
            eff = config.effective(self.cfg); jobs = [self.view(j) for j in self.jobs.values()]
            jobs.sort(key=lambda v: (-(v["priority"] or 0), v["created"]))
            c = self.usage.caps(self.cfg)
            return {"version": __version__, "jobs": jobs, "queue_paused": self.queue_paused, "effective": eff, "caps": c,
                    "speed": sum(v["speed"] or 0 for v in jobs), "avg_speed": self.usage.avg_speed(60),
                    "series": [round(s) for _, s in self.usage.samples], "hours24": self.usage.last_24h(),
                    "peak": max([x for _, x in self.usage.samples] or [0]), "series_secs": round(self.usage.samples[-1][0] - self.usage.samples[0][0]) if len(self.usage.samples) > 1 else 0,
                    "counts": {k: sum(1 for v in jobs if v["status"] in grp) for k, grp in
                               {"active": ACTIVE, "queued": ("queued", "scheduled"), "paused": ("paused",), "done": ("done",), "failed": ("error", "cancelled")}.items()},
                    "engines": {n: {"available": e.available(), "version": getattr(e, "version", "")} for n, e in self.engines.items()},
                    "ffmpeg": bool(self.engines["ytdlp"].ffmpeg), "ffmpeg_version": ffmpeg_version(self.engines["ytdlp"].ffmpeg), "deno": bool(which("deno", self.cfg.get("deno_path", ""))), "governor": self.gov.view(), "plugins": self.plugins,
                    "adapters": sources.REGISTRY.names()}

    def history(self): return store.read(self.hpath, [])

    def clear_history(self): store.write(self.hpath, [])

    def _persist(self, force=False):
        if not (self.dirty or force): return
        with self.lock:
            store.write(self.qpath, [{k: j.get(k) for k in PERSIST} for j in self.jobs.values()]); self.dirty = False
