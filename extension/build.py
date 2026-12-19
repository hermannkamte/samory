"""Construit extension/dist/{chromium,firefox}(.zip) à partir d'une base de code unique. Usage : python extension/build.py"""
import hashlib, json, pathlib, re, shutil, base64, subprocess, zipfile, sys

root = pathlib.Path(__file__).parent
SRC, DIST = root / "src", root / "dist"
KEY_FILE = root / "chromium-public-key.b64"      # clé publique (DER, base64) : fixe l'ID Chromium des builds non empaquetés


def extension_id(pub_b64: str) -> str:
    h = hashlib.sha256(base64.b64decode(pub_b64)).hexdigest()[:32]
    return "".join(chr(ord("a") + int(c, 16)) for c in h)


def theme_css() -> str:
    """Jetons de design : source unique = samory/web/app.css (design D). Les deux blocs :root (clair, sombre) sont repris tels quels ; aucun jeton n'est dupliqué à la main."""
    css = (root.parent / "samory" / "web" / "app.css").read_text(encoding="utf-8")
    light = re.search(r"^:root \{.*?^\}", css, re.S | re.M).group(0)
    dark = re.search(r'^:root\[data-theme="dark"\] \{.*?^\}', css, re.S | re.M).group(0)
    acc = re.findall(r"^:root(?:\[data-theme=\"dark\"\])? \{ --accent:[^}]*\}", css, re.M)      # accent de l'application (clair, sombre)
    return "/* GÉNÉRÉ par extension/build.py depuis samory/web/app.css — ne pas modifier. */\n" + light + "\n" + dark + "\n" + "\n".join(acc) + "\n"


def build():
    shutil.rmtree(DIST, ignore_errors=True)
    for target in ("chromium", "firefox"):
        out = DIST / target; out.mkdir(parents=True)
        for f in SRC.iterdir(): shutil.copy(f, out / f.name)
        (out / "theme.css").write_text(theme_css(), encoding="utf-8")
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
