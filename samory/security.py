"""Validation des entrées : schémas d'URL, noms de fichiers, chemins de destination, en-têtes. Aucun shell n'est jamais utilisé."""
import os, re, pathlib, urllib.parse

ALLOWED_SCHEMES = {"http", "https", "ftp", "ftps", "sftp", "magnet"}
_HEADER_BAD = re.compile(r"[\r\n\x00]")
_WIN_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
MAX_URL = 8192


class Rejected(ValueError):
    pass


def check_url(url: str) -> str:
    url = (url or "").strip()
    if not url or len(url) > MAX_URL or _HEADER_BAD.search(url):
        raise Rejected("URL vide, trop longue ou contenant des caractères de contrôle")
    if url.startswith("-"):
        raise Rejected("URL ressemblant à une option")
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise Rejected(f"schéma non autorisé : {scheme or '(aucun)'}")
    if scheme != "magnet" and not urllib.parse.urlparse(url).hostname:
        raise Rejected("hôte manquant")
    return url


def check_headers(headers: dict | None) -> dict:
    out = {}
    for k, v in (headers or {}).items():
        k, v = str(k).strip(), str(v)
        if not re.fullmatch(r"[A-Za-z0-9-]{1,64}", k) or _HEADER_BAD.search(v) or len(v) > 8192:
            raise Rejected(f"en-tête refusé : {k[:30]}")
        if k.lower() in ("host", "content-length", "transfer-encoding"):
            continue
        out[k] = v
    return out


def safe_filename(name: str, fallback="download") -> str:
    name = urllib.parse.unquote(name or "").replace("\\", "/").split("/")[-1]
    name = re.sub(r'[<>:"|?*\x00-\x1f]', "_", name).strip(" .")
    if not name or name in (".", "..") or name.split(".")[0].upper() in _WIN_RESERVED:
        name = fallback if not name else "_" + name
    return name[:200]


def check_dest(base: str, sub: str | None = None) -> str:
    """Retourne un dossier absolu ; `sub` (relatif) ne peut pas sortir de `base`."""
    root = pathlib.Path(os.path.expanduser(base)).resolve()
    if sub:
        target = (root / sub).resolve()
        if root != target and root not in target.parents:
            raise Rejected("destination hors du dossier de téléchargement")
        root = target
    return str(root)


def redact(s: str) -> str:
    """Masque secrets usuels dans un texte destiné aux journaux."""
    s = re.sub(r"(?i)(cookie|authorization|rpc-secret|token|password)([=: ]+)[^\s&]+", r"\1\2***", s)
    s = re.sub(r"(?i)\b(access_token|passwd|api[_-]?key|signature|sessionid|session_id|sig)(=|:\s?)[^\s&]+", r"\1\2***", s)      # variantes courantes (paramètres d'URL signés) : « = » ou « : » obligatoire
    return re.sub(r"(?i)(://[^/:@\s]+:)[^@\s]+@", r"\1***@", s)


MAX_JAR = 400
_CK_BAD = re.compile(r"[\t\r\n\x00]")


def check_jar(jar, url: str) -> list:
    """Cookies fournis par l'extension (API officielle `cookies`, accord explicite de l'utilisateur pour ce site).
    Limités au site visé : un cookie d'un autre domaine est refusé. Jamais journalisés."""
    if not jar: return []
    if not isinstance(jar, list) or len(jar) > MAX_JAR: raise Rejected("cookies refusés : format ou nombre invalide")
    host = (urllib.parse.urlparse(url).hostname or "").lower(); parts = host.split(".")
    base = ".".join(parts[-2:]) if len(parts) >= 2 else host
    out = []
    for c in jar:
        if not isinstance(c, dict): raise Rejected("cookies refusés : entrée invalide")
        d, n, v, path = (str(c.get(k, "")) for k in ("domain", "name", "value", "path"))
        dd = d.lstrip(".").lower()
        if not dd or not n or any(_CK_BAD.search(x) for x in (d, n, v, path)) or len(v) > 4096 or len(n) > 256:
            raise Rejected("cookies refusés : champ invalide")
        if not (host == dd or host.endswith("." + dd) or dd == base or dd.endswith("." + base)):
            raise Rejected("cookies refusés : domaine étranger au site demandé")
        try: exp = int(c.get("exp") or 0)
        except (TypeError, ValueError): exp = 0
        out.append({"domain": d, "path": path or "/", "secure": bool(c.get("secure")), "http": bool(c.get("http")), "exp": max(exp, 0), "name": n, "value": v})
    return out


def netscape(jar: list) -> str:
    """Format Netscape lu par yt-dlp (--cookies)."""
    lines = ["# Netscape HTTP Cookie File"]
    for c in jar:
        lines.append("\t".join([("#HttpOnly_" if c["http"] else "") + c["domain"], "TRUE" if c["domain"].startswith(".") else "FALSE", c["path"],
                                "TRUE" if c["secure"] else "FALSE", str(c["exp"]), c["name"], c["value"]]))
    return "\n".join(lines) + "\n"
