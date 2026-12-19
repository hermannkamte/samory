"""Construit extension/dist/{chromium,firefox}(.zip) à partir d'une base de code unique. Usage : python extension/build.py"""
import hashlib, json, pathlib, shutil, base64, subprocess, zipfile, sys

root = pathlib.Path(__file__).parent
SRC, DIST = root / "src", root / "dist"
KEY_FILE = root / "chromium-public-key.b64"      # clé publique (DER, base64) : fixe l'ID Chromium des builds non empaquetés


def extension_id(pub_b64: str) -> str:
    h = hashlib.sha256(base64.b64decode(pub_b64)).hexdigest()[:32]
    return "".join(chr(ord("a") + int(c, 16)) for c in h)


def build():
    shutil.rmtree(DIST, ignore_errors=True)
    for target in ("chromium", "firefox"):
        out = DIST / target; out.mkdir(parents=True)
        for f in SRC.iterdir(): shutil.copy(f, out / f.name)
        for n in (16, 32, 48, 128): shutil.copy(root / "icons" / f"icon{n}.png", out / f"icon{n}.png")
        m = json.loads((root / f"manifest.{target}.json").read_text(encoding="utf-8"))
        if target == "chromium" and KEY_FILE.exists(): m["key"] = KEY_FILE.read_text().strip()
        (out / "manifest.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
        with zipfile.ZipFile(DIST / f"samory-{target}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.iterdir()): z.write(f, f.name)
    if KEY_FILE.exists(): print("ID extension Chromium :", extension_id(KEY_FILE.read_text().strip()))
    print("OK ->", DIST)


if __name__ == "__main__":
    build()
