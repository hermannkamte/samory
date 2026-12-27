# PyInstaller (onedir) : deux exécutables — Samory.exe (fenêtré) et samory-host.exe (console, requis par la messagerie native).
import os
from PyInstaller.utils.hooks import collect_submodules
root = os.path.abspath(os.path.join(SPECPATH, ".."))
a = Analysis([os.path.join(SPECPATH, "entry.py")], pathex=[root], datas=[(os.path.join(root, "samory", "web"), os.path.join("samory", "web"))], hiddenimports=collect_submodules("samory"))
pyz = PYZ(a.pure)
icon = os.path.join(root, "assets", "samory.ico")
gui = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Samory", console=False, icon=icon)
host = EXE(pyz, a.scripts, [], exclude_binaries=True, name="samory-host", console=True, icon=icon)
coll = COLLECT(gui, host, a.binaries, a.datas, name="Samory")
