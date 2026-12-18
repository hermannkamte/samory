import sys

def main(argv=None):
    a = (argv or sys.argv[1:]) or ["gui"]
    cmd = a[0]
    if cmd == "serve":
        from .service import run_server, find_running
        if find_running(): print("déjà en cours"); return 0
        run_server(); return 0
    if cmd == "host":
        from .host import main as h; return h()
    if cmd == "install-host":
        from .install import cli; return cli(a[1:])
    if cmd == "add":
        from .cli import add; return add(a[1:])
    if cmd == "gui":
        from .ui.app import main as g; return g()
    print("usage: samory [gui|serve|host|install-host|add URL...]"); return 2

if __name__ == "__main__":
    sys.exit(main())
