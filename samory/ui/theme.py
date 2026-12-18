"""Design tokens HKA (source : hka-core command_center_ui/app.css — Super Controller) + accent fonctionnel Samory.
Mêmes noms de tokens que le Super Controller ; Light / Dark / Auto (préférence Windows en lecture seule, sinon horaires 7–19)."""
import datetime, sys

LIGHT = dict(bg="#F3F3F1", surface="#FFFFFF", surface2="#F8F8F6", sunken="#EFEFEC", ink="#0D0D0F", ink2="#2B2B30", muted="#6C6C72", faint="#A3A3A9",
             line="#E5E5E1", line2="#D6D6D1", hover="#F2F2EF", select="#EBEBE7", side="#0D0D0F", side2="#17171A", side_ink="#F4F4F3", side_muted="#8C8C93", side_line="#222226",
             ok="#1D7A4C", ok_soft="#E6F2EB", warn="#9C5800", warn_soft="#F8EEDD", bad="#B3232F", bad_soft="#F8E5E6", accent="#7C614C", accent_ink="#FFFFFF", chart="#7C614C")
DARK = dict(bg="#09090A", surface="#121214", surface2="#17171A", sunken="#0E0E10", ink="#F4F4F3", ink2="#D9D9DC", muted="#9A9AA1", faint="#66666D",
            line="#242428", line2="#313136", hover="#1A1A1D", select="#222226", side="#050506", side2="#121214", side_ink="#F4F4F3", side_muted="#8C8C93", side_line="#1C1C20",
            ok="#5BC48D", ok_soft="#12261B", warn="#E7A54B", warn_soft="#2A1E0C", bad="#F07A82", bad_soft="#2C1214", accent="#BDA18A", accent_ink="#0D0D0F", chart="#BDA18A")
RADIUS, RADIUS_S = 14, 9
SPACE = (4, 8, 12, 16, 24, 32)


def windows_prefers_light():
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return bool(winreg.QueryValueEx(k, "AppsUseLightTheme")[0])        # lecture seule, aucune modification du registre
    except OSError:
        return None


def resolve(setting: str, hour=None) -> str:
    if setting in ("light", "dark"):
        return setting
    w = windows_prefers_light()
    if w is not None:
        return "light" if w else "dark"
    h = datetime.datetime.now().hour if hour is None else hour
    return "light" if 7 <= h < 19 else "dark"


def palette(setting: str) -> dict:
    return dict(LIGHT if resolve(setting) == "light" else DARK)


def font_family(root) -> str:
    import tkinter.font as tkf
    have = set(tkf.families(root))
    for f in ("Segoe UI Variable Text", "Segoe UI", "Inter", "DejaVu Sans", "Helvetica", "Arial"):
        if f in have: return f
    return "TkDefaultFont"


def mono_family(root) -> str:
    import tkinter.font as tkf
    have = set(tkf.families(root))
    for f in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Courier"):
        if f in have: return f
    return "TkFixedFont"


def human(n, unit="B") -> str:
    if n is None: return "—"
    n = float(n)
    for u, d in (("Go", 1 << 30), ("Mo", 1 << 20), ("Ko", 1 << 10)):
        if abs(n) >= d: return f"{n / d:.2f} {u}" if u == "Go" else f"{n / d:.1f} {u}"
    return f"{int(n)} o"


def dur(s) -> str:
    if s is None: return "—"
    s = int(s)
    return f"{s // 3600}h{(s % 3600) // 60:02d}" if s >= 3600 else f"{s // 60}m{s % 60:02d}s" if s >= 60 else f"{s}s"
