# PyInstaller : pyinstaller packaging/samory.spec   (non testé sous Windows dans cette livraison)
# Avant : python -m samory install-host --fetch-aria2  (ou copier aria2c.exe dans packaging/bin/) pour l'embarquer.
import os
bins = [(os.path.join("packaging", "bin", f), "bin") for f in os.listdir("packaging/bin")] if os.path.isdir("packaging/bin") else []
a = Analysis(["samory/__main__.py"], datas=[("assets/samory_logo.png", "."), ("assets/samory.ico", ".")] + [], binaries=bins, hiddenimports=["PIL._tkinter_finder"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="Samory", console=False, icon="assets/samory.ico")
