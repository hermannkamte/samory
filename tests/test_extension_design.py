"""Cohérence graphique extension ⇄ application : les jetons de l'extension sont ceux de l'application (source unique), aucun hexadécimal en dur dans ses feuilles de style."""
import pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_extension_tokens_come_from_app_design_d():
    subprocess.run([sys.executable, str(ROOT / "extension" / "build.py")], check=True, capture_output=True)
    app = (ROOT / "samory/web/app.css").read_text(encoding="utf-8")
    want = set(re.findall(r"(--[\w-]+):\s*([^;}]+?)\s*[;}]", re.search(r"^:root \{.*?^\}", app, re.S | re.M).group(0) + re.search(r'^:root\[data-theme="dark"\] \{.*?^\}', app, re.S | re.M).group(0)))
    for fam in ("chromium", "firefox"):
        got = (ROOT / "extension/dist" / fam / "theme.css").read_text(encoding="utf-8")
        assert all(f"{k}: {v}" in got or f"{k}:{v}" in got for k, v in want), fam
        assert "--accent:#7C614C" in got and "--accent:#BDA18A" in got
    for css in ("ui.css",):
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", (ROOT / "extension/src" / css).read_text(encoding="utf-8")), "couleur en dur : utiliser un jeton"
    assert (ROOT / "extension/dist/chromium/hka.svg").read_bytes() == (ROOT / "assets/brand/hka-white.svg").read_bytes()      # logo officiel, identique à la source
