import sys, time

def main(argv=None):
    import os
    for n in ("stdout", "stderr"):                       # exe fenêtré (sans console) : sys.stdout/err valent None
        if getattr(sys, n) is None: setattr(sys, n, open(os.devnull, "w"))
    import os as _os
    default = "host" if _os.path.basename(sys.executable).lower().startswith("samory-host") else "gui"   # samory-host.exe sans argument = hôte natif
    a = (argv or sys.argv[1:]) or [default]
    cmd = a[0]
    try:                                                 # journal de diagnostic local (jamais envoyé) : exceptions + vidage si blocage > 60 s
        import faulthandler
        from . import paths
        _log = open(paths.file("samory.log"), "a", buffering=1, encoding="utf-8", errors="replace"); _log.write(f"\n--- {time.ctime()} {a}\n")
        faulthandler.enable(_log)
        if cmd in ("install-host", "uninstall-host", "add", "host"): faulthandler.dump_traceback_later(60, file=_log)
    except Exception:
        pass
    if cmd == "serve":
        from .service import run_server, find_running
        if find_running(): print("déjà en cours"); return 0
        run_server(); return 0
    if cmd == "host":
        from .host import main as h; return h()
    if cmd == "install-host":
        from .install import cli; return cli(a[1:])
    if cmd == "uninstall-host":
        from .install import cli; return cli(["--uninstall"])
    if cmd == "add":
        from .cli import add; return add(a[1:])
    if cmd in ("--version", "version"):
        from . import __version__; print(__version__); return 0
    if cmd == "gui":
        from .ui.window import main as g; return g()
    print("usage: samory [gui|serve|host|install-host|add URL...]"); return 2

if __name__ == "__main__":
    sys.exit(main())
