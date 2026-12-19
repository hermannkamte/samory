"""Sélection automatique du moteur + adaptateurs de sources extensibles.
Ajouter une source = déposer un fichier .py dans <SAMORY_HOME>/plugins/ exposant register(registry) — sans toucher au noyau."""
import base64, importlib.util, os, re, urllib.parse, urllib.request
from . import paths

FILE_EXT = {"archive": "zip rar 7z tar gz tgz bz2 xz iso cab", "document": "pdf doc docx xls xlsx ppt pptx odt ods txt epub csv rtf",
            "image": "jpg jpeg png gif webp bmp svg tif tiff ico heic", "audio": "mp3 flac wav aac ogg m4a opus wma",
            "video": "mp4 mkv avi mov webm flv wmv m4v ts", "software": "exe msi dmg deb rpm apk appimage pkg"}
EXT2KIND = {e: k for k, v in FILE_EXT.items() for e in v.split()}
MANIFEST_EXT = {"m3u8": "hls", "mpd": "dash", "ism": "mss"}


class Decision(dict):
    def __init__(self, engine, kind, reason, url, **kw):
        super().__init__(engine=engine, kind=kind, reason=reason, url=url, **kw)


class Registry:
    def __init__(self):
        self.adapters = []     # (priority, name, match(url)->bool, resolve(url)->Decision|str|None)

    def add(self, name, match, resolve, priority=50):
        self.adapters.append((priority, name, match, resolve))
        self.adapters.sort(key=lambda a: -a[0])

    def names(self): return [a[1] for a in self.adapters]


REGISTRY = Registry()


# ── adaptateurs cloud (liens publics partagés, aucun contournement d'accès) ──
def _gdrive(url):
    m = re.search(r"/file/d/([\w-]+)", url) or re.search(r"[?&]id=([\w-]+)", url)
    return f"https://drive.usercontent.google.com/download?id={m.group(1)}&export=download" if m else None

def _dropbox(url):
    u = urllib.parse.urlparse(url); q = dict(urllib.parse.parse_qsl(u.query)); q.pop("dl", None); q["dl"] = "1"
    return urllib.parse.urlunparse(u._replace(query=urllib.parse.urlencode(q)))

def _github(url):
    return re.sub(r"^https://github\.com/([^/]+/[^/]+)/blob/", r"https://raw.githubusercontent.com/\1/", url)

def _onedrive(url):
    b = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    return f"https://api.onedrive.com/v1.0/shares/u!{b}/root/content"

REGISTRY.add("gdrive", lambda u: re.match(r"https://(drive|docs)\.google\.com/", u) is not None and _gdrive(u) is not None,
             lambda u: Decision("aria2", "http", "Google Drive (lien public)", _gdrive(u)), 80)
REGISTRY.add("dropbox", lambda u: re.match(r"https://(www\.)?dropbox\.com/s", u) is not None,
             lambda u: Decision("aria2", "http", "Dropbox (lien partagé)", _dropbox(u)), 80)
REGISTRY.add("github-blob", lambda u: re.match(r"https://github\.com/[^/]+/[^/]+/blob/", u) is not None,
             lambda u: Decision("aria2", "http", "GitHub (fichier brut)", _github(u)), 80)
REGISTRY.add("onedrive", lambda u: re.match(r"https://(1drv\.ms|onedrive\.live\.com)/", u) is not None,
             lambda u: Decision("aria2", "http", "OneDrive (lien partagé)", _onedrive(u)), 70)


def load_plugins():
    d = paths.home() / "plugins"
    if not d.is_dir():
        return []
    loaded = []
    for f in sorted(d.glob("*.py")):
        try:
            spec = importlib.util.spec_from_file_location(f"samory_plugin_{f.stem}", f)
            m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            m.register(REGISTRY); loaded.append(f.name)
        except Exception as e:                               # un plugin défectueux ne doit pas arrêter SAMORY
            loaded.append(f"{f.name} (ERREUR: {e})")
    return loaded


_YT_EXTRACTORS = None

# Plateformes média courantes : reconnues sans dépendre du module Python yt_dlp (absent des installations Windows figées).
MEDIA_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com", "vimeo.com", "dailymotion.com", "twitter.com", "x.com", "facebook.com", "fb.watch", "instagram.com",
               "tiktok.com", "twitch.tv", "soundcloud.com", "bilibili.com", "reddit.com", "arte.tv", "france.tv", "ok.ru", "vk.com", "bandcamp.com", "mixcloud.com",
               "rumble.com", "odysee.com", "streamable.com", "pinterest.com", "linkedin.com", "ted.com", "dai.ly", "nicovideo.jp", "weibo.com", "lemonde.fr", "bfmtv.com")


def _is_media_host(url: str) -> bool:
    h = (urllib.parse.urlparse(url).hostname or "").lower()
    return any(h == d or h.endswith("." + d) for d in MEDIA_HOSTS)


def _ytdlp_matches(url: str) -> bool:
    global _YT_EXTRACTORS
    if _is_media_host(url): return True
    try:
        if _YT_EXTRACTORS is None:
            from yt_dlp.extractor import gen_extractor_classes
            _YT_EXTRACTORS = [e for e in gen_extractor_classes() if e.IE_NAME != "generic"]
        return any(e.suitable(url) for e in _YT_EXTRACTORS)
    except Exception:
        return False


def probe_head(url: str, headers: dict | None = None, timeout=8, proxy: str = ""):
    """HEAD (repli GET Range 0-0) : content-type, taille, Accept-Ranges, nom. Retourne None si inaccessible."""
    for method, extra in (("HEAD", {}), ("GET", {"Range": "bytes=0-0"})):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": "Samory/4", **(headers or {}), **extra})
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}) if proxy else urllib.request.ProxyHandler())
            with opener.open(req, timeout=timeout) as r:
                cl = r.headers.get("Content-Range", "").split("/")[-1] or r.headers.get("Content-Length")
                cd = r.headers.get("Content-Disposition", "")
                m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', cd)
                return {"type": (r.headers.get("Content-Type") or "").split(";")[0].strip().lower(),
                        "size": int(cl) if cl and cl.isdigit() else None, "ranges": r.headers.get("Accept-Ranges", "").lower() == "bytes" or r.status == 206,
                        "name": urllib.parse.unquote(m.group(1)) if m else None, "final": r.geturl()}
        except Exception:
            continue
    return None


def route(url: str, headers: dict | None = None, probe=True, proxy: str = "", mode: str = "auto") -> Decision:
    for _, name, match, resolve in REGISTRY.adapters:
        try:
            if match(url):
                d = resolve(url)
                if isinstance(d, Decision):
                    return d
                if isinstance(d, str):
                    url = d
        except Exception:
            continue
    u = urllib.parse.urlparse(url)
    scheme, path = u.scheme.lower(), u.path.lower()
    ext = path.rsplit(".", 1)[-1] if "." in path.rsplit("/", 1)[-1] else ""
    if scheme == "magnet":
        return Decision("aria2", "magnet", "lien magnet (BitTorrent)", url)
    if ext == "torrent":
        return Decision("aria2", "torrent", "fichier .torrent", url)
    if ext in ("metalink", "meta4"):
        return Decision("aria2", "metalink", "Metalink", url)
    if scheme in ("ftp", "ftps", "sftp"):
        return Decision("aria2", "http", f"{scheme.upper()} (aria2)", url)
    if mode in ("audio", "video", "playlist_audio", "playlist_video"):      # choix explicite de l'utilisateur : jamais aria2 (il enregistrerait la page HTML)
        return Decision("ytdlp", "media", f"mode {mode} demandé (yt-dlp)", url)
    if ext in MANIFEST_EXT:
        return Decision("ytdlp", "media", f"flux {MANIFEST_EXT[ext].upper()} (yt-dlp + FFmpeg)", url, manifest=MANIFEST_EXT[ext])
    if _ytdlp_matches(url):
        return Decision("ytdlp", "media", "plateforme multimédia reconnue (yt-dlp)", url)
    if ext in EXT2KIND:
        return Decision("aria2", "http", f"fichier direct ({EXT2KIND[ext]})", url, category=EXT2KIND[ext])
    if probe:
        p = probe_head(url, headers, proxy=proxy)
        if p:
            t = p["type"]
            if t in ("application/vnd.apple.mpegurl", "application/x-mpegurl", "audio/mpegurl"):
                return Decision("ytdlp", "media", "manifeste HLS détecté par type MIME", url, manifest="hls")
            if t == "application/dash+xml":
                return Decision("ytdlp", "media", "manifeste DASH détecté par type MIME", url, manifest="dash")
            if t == "application/x-bittorrent":
                return Decision("aria2", "torrent", "torrent détecté par type MIME", url)
            if t in ("text/html", "application/xhtml+xml"):
                return Decision("ytdlp", "media", "page web : recherche de média (yt-dlp générique)", url, probe=p)
            return Decision("aria2", "http", f"fichier ({t or 'type inconnu'})", url, probe=p)
    return Decision("aria2", "http", "HTTP(S) par défaut", url)
