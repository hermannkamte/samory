"""Protection des secrets stockés (identifiants proxy). Windows : DPAPI (lié au compte Windows de l'utilisateur, aucun mot de passe maître,
rien à saisir). Ailleurs : pas de chiffrement fiable sans trousseau -> valeur laissée telle quelle, fichier en mode 0600."""
import base64, os

PREFIX = "dpapi:"


def _blob(data: bytes):
    import ctypes
    from ctypes import wintypes
    class B(ctypes.Structure): _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]
    return B, B(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_char)))


def _call(fn: str, data: bytes) -> bytes:
    import ctypes
    B, inp = _blob(data); out = B()
    f = getattr(ctypes.windll.crypt32, fn)
    if fn == "CryptProtectData": ok = f(ctypes.byref(inp), "SAMORY", None, None, None, 0, ctypes.byref(out))
    else: ok = f(ctypes.byref(inp), None, None, None, None, 0, ctypes.byref(out))
    if not ok: raise OSError("DPAPI indisponible")
    try: return ctypes.string_at(out.pbData, out.cbData)
    finally: ctypes.windll.kernel32.LocalFree(out.pbData)


def protect(s: str) -> str:
    if not s or s.startswith(PREFIX) or os.name != "nt": return s
    try: return PREFIX + base64.b64encode(_call("CryptProtectData", s.encode("utf-8"))).decode("ascii")
    except Exception: return s            # jamais de perte du réglage : repli en clair plutôt que de casser l'enregistrement


def unprotect(s: str) -> str:
    if not s or not s.startswith(PREFIX): return s
    if os.name != "nt": return ""
    try: return _call("CryptUnprotectData", base64.b64decode(s[len(PREFIX):])).decode("utf-8")
    except Exception: return ""           # autre compte/machine : le mot de passe est à ressaisir, jamais de plantage
