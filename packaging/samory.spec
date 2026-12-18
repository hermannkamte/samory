# PyInstaller (onedir) : deux exécutables — Samory.exe (fenêtré) et samory-host.exe (console, requis par la messagerie native).
a = Analysis(["../samory/__main__.py"], pathex=[".."], hiddenimports=["tkinter"])
pyz = PYZ(a.pure)
gui = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Samory", console=False, icon="../assets/samory.ico")
host = EXE(pyz, a.scripts, [], exclude_binaries=True, name="samory-host", console=True, icon="../assets/samory.ico")
coll = COLLECT(gui, host, a.binaries, a.datas, name="Samory")
