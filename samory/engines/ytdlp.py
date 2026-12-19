"""yt-dlp (+ FFmpeg) pour les sources multimédias. Pause = arrêt du processus ; reprise = relance (yt-dlp reprend les .part).
Aucun --exec, aucun fichier de configuration utilisateur (--ignore-config), URL passée après « -- »."""
import os, subprocess, sys, threading, time, shutil, json
from .. import browsers, security
from .base import EngineError, Status, which, popen, version_of

PREFIX = "SAMORY"


def _resolve(configured: str):
    p = which("yt-dlp", configured)
    if p:
        return [p]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        return None


def to_float(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0


# Phases lisibles par l'utilisateur, déduites de la sortie de yt-dlp
PHASES = (("[Merger]", "fusion"), ("[ExtractAudio]", "conversion"), ("[VideoConvertor]", "conversion"), ("[FixupM3u8]", "fusion"), ("[ffmpeg]", "fusion"),
          ("[download] Destination", "telechargement"), ("[hlsnative]", "connexion"), ("[info]", "connexion"), ("Downloading webpage", "analyse"),
          ("Extracting URL", "analyse"), ("Downloading", "analyse"))
STALL_SECONDS = 120        # aucune sortie de yt-dlp pendant ce délai => erreur explicite (jamais de blocage silencieux)


def _env():
    e = dict(os.environ)
    e.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")       # Unicode de bout en bout, même avec un code page Windows (cp1252)
    return e


MSG_AUTH = "La plateforme demande une connexion (« confirmez que vous n'êtes pas un robot » ou compte requis). En option, sans fermer le navigateur : connectez-vous dans le navigateur, ouvrez la page de la vidéo, cliquez sur l'extension SAMORY puis « Télécharger cette vidéo » (autorisation du site demandée une fois)."
MSG_DENIED = "La plateforme demande une connexion (accès refusé 401/403). En option, sans fermer le navigateur : connectez-vous dans le navigateur, puis autorisez le site dans l'extension SAMORY (bandeau « Session requise »)."
MSG_RETRIED = "La session transmise par l'extension n'a pas suffi (compte non connecté, vérification supplémentaire du site ou contenu non accessible avec ce compte). Aucun nouvel essai automatique : connectez-vous au site dans le navigateur, puis relancez manuellement."
_COOKIES = "Impossible de lire la session du navigateur choisi"
MSG_COOKIES = _COOKIES + " (navigateur ouvert, ou cookies protégés par le navigateur). En option, sans le fermer : envoyez la vidéo depuis l'extension SAMORY (bouton « Télécharger cette vidéo »)."
MSG_COOKIES_LOCKED = _COOKIES + " : le navigateur est ouvert et verrouille ses données. En option, sans le fermer : envoyez la vidéo depuis l'extension SAMORY (bouton « Télécharger cette vidéo »)."
MSG_COOKIES_PROTECTED = _COOKIES + " : ce navigateur chiffre ses cookies pour les autres applications (protection de Chrome/Edge récents). Ce n'est pas contourné : envoyez la vidéo depuis l'extension SAMORY (la session est transmise avec votre accord, par l'API officielle des extensions)."
MSG_COOKIES_PROFILE = _COOKIES + " : profil ou navigateur introuvable. Choisissez un profil existant dans la liste, puis relancez."


def classify(msg: str) -> str:
    """Famille d'erreur pour l'interface : « auth » (connexion requise) ou « cookies » (lecture de la session impossible)."""
    return "cookies" if (msg or "").startswith(_COOKIES) else "auth" if (msg or "").startswith((MSG_AUTH[:40], MSG_DENIED[:40], MSG_RETRIED[:40])) else ""


def hint(msg: str, cmd=None, deno=None) -> str:
    """Traduit les erreurs fréquentes en cause exploitable."""
    m = msg.lower()
    if "failed to decrypt" in m or "dpapi" in m or "app-bound" in m or ("v20" in m and "cookie" in m) or "cannot decrypt" in m or "unsupported cookie" in m:
        return MSG_COOKIES_PROTECTED          # n'exige pas le mot « cookie » : yt-dlp écrit « Failed to decrypt with DPAPI »
    if "could not copy" in m or "database is locked" in m or "being used by another process" in m or ("permission denied" in m and "cookie" in m):
        return MSG_COOKIES_LOCKED
    if ("could not find" in m or ("profile" in m and "not found" in m) or "does not exist" in m) and ("cookie" in m or "profile" in m or "browser" in m):
        return MSG_COOKIES_PROFILE
    if "sign in to confirm" in m or "not a bot" in m or "confirm your age" in m or ("sign in" in m and "cookies" in m) or "login required" in m or "private video" in m:
        return MSG_AUTH
    if "cookie" in m and ("cookies-from-browser" in m or "from browser" in m or "extracting cookies" in m):
        return MSG_COOKIES
    if "http error 401" in m or "http error 403" in m:
        return MSG_DENIED
    if "requested format is not available" in m or "no video formats" in m:
        return msg + (" — runtime JavaScript manquant (deno)." if not deno else " — la plateforme n'expose pas ce format ou exige une connexion.")
    if "unsupported url" in m: return msg + " — lien non pris en charge par yt-dlp."
    if "audio codec" in m and "ffprobe" in m: return msg + " — la source ne contient pas de piste audio exploitable (choisissez le mode Vidéo)."
    if "drm" in m: return msg + " — contenu protégé par DRM : non pris en charge."
    if "ffmpeg" in m and ("not found" in m or "not installed" in m): return msg + " — FFmpeg introuvable."
    return msg


class _Run:
    def __init__(self, proc):
        self.proc, self.st = proc, Status("active", phase="analyse", detail="Analyse du lien…")
        self.last_out = time.time()
        self.title = ""; self.log = []; self.path = ""; self.stopped = False
        self.cum = 0; self.last = 0; self.prev_total = 0; self.last_total = 0
        self.t0 = time.time()


class YtdlpEngine:
    name = "ytdlp"

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.cmd = _resolve(cfg.get("ytdlp_path", ""))
        self.ffmpeg = which("ffmpeg", cfg.get("ffmpeg_path", ""))
        self.runs: dict[str, _Run] = {}
        self._n = 0
        self._lock = threading.Lock()

    def available(self) -> bool:
        return bool(self.cmd)

    @property
    def version(self) -> str:
        return version_of(self.cmd) if self.cmd else ""

    def build(self, job: dict, eff: dict) -> list:
        mode = job.get("mode", "video")
        out = job["dest"]
        pl = mode.startswith("playlist")
        audio = mode in ("audio", "playlist_audio")
        c = list(self.cmd) + ["--ignore-config", "--encoding", "utf-8", "--socket-timeout", "20", "--newline", "--continue", "--no-mtime", "--windows-filenames",
                              "--progress-template", f"download:{PREFIX}P %(progress.downloaded_bytes)s %(progress.total_bytes)s %(progress.total_bytes_estimate)s %(progress.speed)s %(progress.eta)s",
                              "--print", f"before_dl:{PREFIX}T %(title)s", "--print", f"after_move:{PREFIX}F %(filepath)s", "--no-simulate",
                              "--retries", "5", "--fragment-retries", "10",
                              "--yes-playlist" if pl else "--no-playlist"]
        if self.ffmpeg:
            c += ["--ffmpeg-location", self.ffmpeg]
        js = which("deno", self.cfg.get("deno_path", ""))      # YouTube & co exigent un runtime JavaScript pour déchiffrer les liens
        if js:
            c += ["--js-runtimes", f"deno:{js}"]
        if audio:
            af = job.get("fmt") if job.get("fmt") in ("mp3", "m4a", "opus", "flac", "wav") else "mp3"
            c += ["-f", "bestaudio/best", "-x", "--audio-format", af, "--audio-quality", "0" if not eff["economy"] else "5"]
        else:
            h = job.get("quality") or (480 if eff["economy"] else None)
            fmt = f"bv*[height<={h}]+ba/b[height<={h}]/b" if h else "bv*+ba/b"
            vf = job.get("fmt") if job.get("fmt") in ("mp4", "mkv", "webm") else "mp4"
            c += ["-f", fmt, "--merge-output-format", vf]
        tmpl = "%(playlist_index)s - %(title).150B.%(ext)s" if pl else "%(title).150B.%(ext)s"
        c += ["--no-allow-unplayable-formats", "-o", os.path.join(out, tmpl)]      # DRM : jamais contourné ni enregistré
        if eff["speed_limit_kbps"]:
            c += ["--limit-rate", f"{eff['speed_limit_kbps']}K"]
        if self.cfg.get("proxy"):
            c += ["--proxy", self.cfg["proxy"]]
        if job.get("_cf"): c += ["--cookies", job["_cf"]]      # session fournie par l'extension : aucune lecture de la base du navigateur, navigateur ouvert possible
        try: cb = "" if job.get("_cf") else browsers.valid_spec(job.get("cookies"))      # uniquement si l'utilisateur l'a demandé pour CETTE tâche ; aucun réglage global
        except ValueError: cb = ""
        if cb: c += ["--cookies-from-browser", cb]
        for k, v in security.check_headers(job.get("headers")).items():
            c += ["--add-headers", f"{k}:{v}"]
        auth = job.get("auth") or {}
        if auth.get("user"):
            c += ["--username", auth["user"], "--password", auth.get("password", "")]
        return c + ["--", job["url"]]

    def start(self, job: dict, eff: dict) -> str:
        if not self.cmd:
            raise EngineError("yt-dlp introuvable")
        os.makedirs(job["dest"], exist_ok=True)
        cf = ""
        if job.get("jar"):
            import tempfile
            from .. import paths
            ck = paths.home() / "ck"; ck.mkdir(exist_ok=True)
            fd, cf = tempfile.mkstemp(prefix="ck-", suffix=".txt", dir=str(ck))      # dossier dédié (0600) : balayé au démarrage même après un arrêt brutal ; supprimé dès la fin de yt-dlp
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f: f.write(security.netscape(job["jar"]))
            job = {**job, "_cf": cf}
        try:
            proc = popen(self.build(job, eff), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", bufsize=1, stdin=subprocess.DEVNULL, env=_env())
        except BaseException:
            if cf:
                try: os.remove(cf)
                except OSError: pass
            raise
        with self._lock:
            self._n += 1; h = f"yt{self._n}"
            run = self.runs[h] = _Run(proc); run.cf = cf; run.cmdline = security.redact(" ".join(a for a in proc.args if isinstance(a, str)) if isinstance(proc.args, list) else str(proc.args))
        threading.Thread(target=self._read, args=(run,), daemon=True).start()
        return h

    def _read(self, run: _Run):
        for line in run.proc.stdout:
            line = line.strip(); run.last_out = time.time()
            if line and not line.startswith(PREFIX):
                for key, ph in PHASES:
                    if key in line: run.st["phase"] = ph; break
                run.st["detail"] = security.redact(line)[:160]
            if line.startswith(PREFIX + "P "):
                run.st["phase"] = "telechargement"
                p = line.split()[1:]
                done, tot, est, spd, eta = (p + ["NA"] * 5)[:5]
                total = to_float(tot) or to_float(est); d = to_float(done)
                if d >= run.last: run.cum += d - run.last
                else:                                   # nouveau flux (ex. audio après vidéo) : le compteur yt-dlp repart de zéro
                    run.prev_total += run.last_total or run.last; run.cum += d
                run.last, run.last_total = d, total or d
                run.st.update(done=int(run.cum), total=int(run.prev_total + (total or d)), speed=int(to_float(spd)),
                              eta=int(to_float(eta)) if to_float(eta) else None, conns=1)
            elif line.startswith(PREFIX + "T "):
                run.title = line[len(PREFIX) + 2:]; run.st["name"] = run.title; run.st["phase"] = "connexion"; run.st["detail"] = "Métadonnées reçues : " + run.title[:80]
            elif line.startswith(PREFIX + "F "):
                run.path = line[len(PREFIX) + 2:]
            elif line:
                run.log.append(line); run.log = run.log[-15:]
        run.proc.wait()
        if getattr(run, "cf", ""):
            try: os.remove(run.cf)
            except OSError: pass

    def status(self, h: str) -> Status:
        run = self.runs.get(h)
        if not run:
            return Status("error", error="processus inconnu")
        rc = run.proc.poll()
        st = run.st
        if rc is None and time.time() - run.last_out > STALL_SECONDS and not run.stopped:     # blocage : on le dit, on ne l'avale pas
            run.stopped = True; run.proc.kill()
            st["state"] = "error"; st["error"] = f"yt-dlp ne répond plus depuis {STALL_SECONDS} s (phase : {st.get('phase')}). Dernière ligne : {st.get('detail')}"[:300]
            return st
        if rc is None:
            st["state"] = "active"
        elif run.stopped and st.get("error"):
            st["state"] = "error"
        elif run.stopped:
            st["state"] = "paused"
        elif rc == 0:
            st["state"] = "done"; st["path"] = run.path
            try:
                size = os.path.getsize(run.path) if run.path else 0
                st["done"] = max(st["done"], size); st["total"] = max(st["total"], st["done"])
            except OSError: pass
        else:
            errs = [l for l in run.log if "ERROR" in l] or run.log
            st["state"] = "error"; st["phase"] = "erreur"
            st["error"] = security.redact(hint(errs[-1] if errs else f"code {rc}", self.cmd, which("deno", self.cfg.get("deno_path", ""))))[:500]
            st["raw"] = security.redact(" | ".join(run.log[-6:]))[:900]       # sortie d'origine du moteur, consultable dans le journal
        return st

    def stop(self, h: str):
        run = self.runs.get(h)
        if run and run.proc.poll() is None:
            run.stopped = True
            run.proc.terminate()
            try: run.proc.wait(5)
            except Exception: run.proc.kill()

    pause = stop
    cancel = stop

    def cmdline(self, h): return getattr(self.runs.get(h), "cmdline", "")

    def forget(self, h): self.runs.pop(h, None)

    def shutdown(self):
        for h in list(self.runs): self.stop(h)

    def formats(self, url: str, timeout=60, cookies="") -> dict:
        """Résolutions et formats réellement proposés par la source (métadonnées seulement, rien n'est téléchargé)."""
        if not self.cmd: raise security.Rejected("yt-dlp introuvable")
        args = list(self.cmd) + ["--ignore-config", "--encoding", "utf-8", "--no-playlist", "-J", "--skip-download", "--socket-timeout", "20"]
        js = which("deno", self.cfg.get("deno_path", ""))
        if js: args += ["--js-runtimes", f"deno:{js}"]
        if self.cfg.get("proxy"): args += ["--proxy", self.cfg["proxy"]]
        try: cb = browsers.valid_spec(cookies)
        except ValueError: cb = ""
        if cb: args += ["--cookies-from-browser", cb]
        r = subprocess.run(args + ["--", url], capture_output=True, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env=_env())
        if r.returncode != 0:
            err = (r.stderr.decode("utf-8", "replace").strip().splitlines() or ["échec de l'analyse"])[-1]
            raise security.Rejected(security.redact(hint(err, self.cmd, js))[:500])
        j = json.loads(r.stdout.decode("utf-8", "replace"))
        fs = j.get("formats") or []
        heights = sorted({f["height"] for f in fs if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)
        return {"title": j.get("title"), "duration": j.get("duration"), "extractor": j.get("extractor_key"), "heights": heights,
                "has_audio": any(f.get("acodec") not in (None, "none") for f in fs), "playlist": j.get("_type") == "playlist",
                "size": j.get("filesize") or j.get("filesize_approx")}

    def probe(self, url: str, timeout=40) -> dict | None:
        """Estimation préalable (métadonnées seulement, aucun média téléchargé)."""
        if not self.cmd: return None
        try:
            r = subprocess.run(self.cmd + ["--ignore-config", "--no-playlist", "-J", "--skip-download", "--", url],
                               capture_output=True, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env=_env())
            if r.returncode != 0: return None
            j = json.loads(r.stdout.decode("utf-8", "replace"))
            return {"title": j.get("title"), "size": j.get("filesize") or j.get("filesize_approx"), "duration": j.get("duration"),
                    "extractor": j.get("extractor_key")}
        except Exception:
            return None
