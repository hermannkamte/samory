"""Recette comportementale de l'extension dans un Chromium RÉEL (extension, hôte natif, service et aria2 réels ; origine locale).
Prouve la logique de l'extension dans Chromium ; NE prouve PAS Chrome/Edge/Firefox sous Windows (voir docs/RECETTE.md)."""
import json, os, pathlib, shutil, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE_PW = pathlib.Path("/opt/node22/lib/node_modules/playwright")
pytestmark = pytest.mark.skipif(not (NODE_PW.exists() and shutil.which("xvfb-run") and shutil.which("node")), reason="Playwright/xvfb absents")
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")


def test_extension_behaviour_in_real_chromium(origin, home, tmp_path):
    from samory import install
    subprocess.run([sys.executable, str(ROOT / "extension" / "build.py")], check=True, capture_output=True)
    ext = tmp_path / "ext"; shutil.copytree(ROOT / "extension" / "dist" / "chromium", ext)
    m = json.loads((ext / "manifest.json").read_text()); m["permissions"] += m.pop("optional_permissions"); m["host_permissions"] = m.pop("optional_host_permissions")
    (ext / "manifest.json").write_text(json.dumps(m))
    udd = tmp_path / "prof"; (udd / "NativeMessagingHosts").mkdir(parents=True)
    (udd / "NativeMessagingHosts" / f"{install.HOST_NAME}.json").write_text(json.dumps(install.manifest("chromium", [install.DEV_EXTENSION_ID])))
    blob = os.urandom(1_500_000)
    for n in ("doc.pdf", "pack.zip", "setup.exe", "photo.png", "extra.zip", "pack2.zip", "setup2.exe", "photo2.png", "doc3.pdf", "pack3.zip", "pack4.zip", "auto.zip", "menu.zip"): origin.add("/dl/" + n, blob)
    for n in list(origin.files): origin.rate[n] = 700_000          # débit réaliste : un vrai téléchargement ne se termine pas avant la décision
    origin.add("/dl/notes.txt", b"bonjour")
    origin.add("/r/a.png", PNG); origin.add("/r/s.css", b"body{margin:0}"); origin.add("/r/a.js", b"window.loaded=1"); origin.add("/r/big.png", PNG + os.urandom(2_000_000))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=duration=10:size=320x240:rate=25", "-c:v", "libx264", "-movflags", "+faststart", str(tmp_path / "c.mp4")], check=True)
    origin.add("/v/clip.mp4", (tmp_path / "c.mp4").read_bytes())
    origin.ctype = {"/r/a.png": "image/png", "/r/big.png": "image/png", "/r/s.css": "text/css", "/r/a.js": "application/javascript", "/v/clip.mp4": "video/mp4", "/dl/doc.pdf": "application/pdf",
                    "/dl/doc3.pdf": "application/pdf", "/dl/pack.zip": "application/zip", "/dl/pack2.zip": "application/zip", "/dl/pack3.zip": "application/zip", "/dl/pack4.zip": "application/zip",
                    "/dl/extra.zip": "application/zip", "/dl/auto.zip": "application/zip", "/dl/photo.png": "image/png", "/dl/photo2.png": "image/png", "/dl/notes.txt": "text/plain", "/page": "text/html"}
    links = "".join(f'<a id="{i}" href="/dl/{f}">{i}</a> ' for i, f in [("pdf", "doc.pdf"), ("zip", "pack.zip"), ("exe", "setup.exe"), ("png", "photo.png"), ("zip2", "pack2.zip"), ("exe2", "setup2.exe"),
                                                                       ("png2", "photo2.png"), ("txt", "notes.txt"), ("pdf3", "doc3.pdf"), ("zip3", "pack3.zip"), ("zip4", "pack4.zip"), ("zip5", "extra.zip")])
    origin.add("/site.html", ('<html><head><link rel="stylesheet" href="/r/s.css"><script src="/r/a.js"></script></head><body><img src="/r/a.png"><img src="/r/big.png"><iframe src="/r/frame.html"></iframe>' + links + "</body></html>").encode())
    origin.add("/r/frame.html", b"<html><body>cadre</body></html>")
    origin.add("/video.html", b'<html><body><video src="/v/clip.mp4" autoplay muted loop></video></body></html>')
    origin.add("/driveby.html", b'<html><body><script>location.href="/dl/auto.zip"</script></body></html>')
    origin.ctype.update({"/site.html": "text/html", "/r/frame.html": "text/html", "/video.html": "text/html", "/driveby.html": "text/html"})
    cfgj = {"userDataDir": str(udd), "extDir": str(ext), "browserDownloads": str(tmp_path / "bdl"), "site": origin.url("/site.html"), "video": origin.url("/video.html"), "driveby": origin.url("/driveby.html"), "menuUrl": origin.url("/dl/menu.zip"), "noHostDir": str(tmp_path / "prof-nohost")}
    env = dict(os.environ, SAMORY_HOME=os.environ["SAMORY_HOME"], PYTHONPATH=str(ROOT), HKANET_HOME=str(tmp_path / "ng"), HOME=str(tmp_path), SAMORY_PYTHON=sys.executable)
    r = subprocess.run(["xvfb-run", "-a", "node", str(ROOT / "tests/e2e/ext_behaviour.mjs"), json.dumps(cfgj)], capture_output=True, text=True, env=env, timeout=600)
    subprocess.run([sys.executable, "-c", "from samory.service import find_running; c=find_running(); c and c.post('/api/shutdown')"], env=env)
    line = next((l for l in r.stdout.splitlines() if l.startswith("E2E_RESULT ")), None)
    assert line, r.stdout[-2000:] + r.stderr[-2000:]
    out = json.loads(line[len("E2E_RESULT "):]); s = out["steps"]; print(json.dumps(out, indent=1)[:4000])
    assert "error" not in out, out["error"]
    assert s["A_browse"] == {"jobs": [], "browser": [], "windows": 0}                                  # navigation : aucun téléchargement parasite
    assert s["B_video"] == {"jobs": [], "browser": []}                                                 # lecture vidéo : rien
    for k, name in (("pdf", "doc.pdf"), ("zip", "pack.zip"), ("exe", "setup.exe"), ("png", "photo.png")):
        assert s["C"][k]["queued"] and s["C"][k]["dialog"]["name"] == name, s["C"][k]                  # confirmation -> SAMORY
    assert s["C_browser_after"] == []                                                                   # pas de doublon navigateur
    assert any(x in (s["D_dup"]["warned"] or "") for x in ("Déjà", "Already")) and s["D_dup"]["jobs_after"] == s["D_dup"]["jobs_before"]
    assert s["E_refuse"]["browser_download"] == "pack2.zip" and s["E_refuse"]["jobs_added"] == 0         # refus : le navigateur télécharge, SAMORY non
    assert s["F_cancel"] == {"browser_added": 0, "jobs_added": 0}                                       # « Annuler » : rien nulle part
    assert s["F_close"] == {"browser_download": "photo2.png", "jobs_added": 0}                          # fermer la fenêtre : le navigateur télécharge, SAMORY non
    assert s["G_driveby"]["dialog_shown"] and s["G_driveby"]["jobs_added"] == 0
    assert s["H_unlisted"]["browser_download"] == "notes.txt"
    assert s["H_excl_ext"] == {"dialog": False, "browser_download": "doc3.pdf"}
    assert s["H_excl_site"] == {"dialog": False, "browser_download": "pack3.zip"}
    assert s["I_off"]["dialog"] is False and s["I_off"]["browser_download"] == "pack4.zip" and s["I_off"]["badge"] == "OFF"
    assert s["J_auto"] == {"dialog": False, "queued": True}
    assert s["K_restart"] == {"intercept": False, "mode": "auto", "theme": "dark", "exclExts": "iso", "badge": "OFF", "menus": [True] * 5}      # persistance + menus après redémarrage
    assert s["K_menu"] is True and s["K_toggle"]["intercept"] is True                                   # menu contextuel et interrupteur
    assert s["L_unavailable"] == {"dialog": False, "browser_download": "pack.zip"}                       # SAMORY indisponible : aucune fenêtre, le navigateur télécharge
    assert s["L_unavailable_auto"] == {"browser_download": "pack2.zip"}
    # consommation réseau : SAMORY (requêtes sans « Chrome » comme agent) n'a jamais touché une ressource d'affichage ni un fichier refusé/annulé/exclu
    mine = {p for _, p, h in origin.requests if "chrome" not in h.get("User-Agent", "").lower()}
    assert mine and all(p.startswith("/dl/") for p in mine), mine
    assert mine == {"/dl/doc.pdf", "/dl/pack.zip", "/dl/setup.exe", "/dl/photo.png", "/dl/extra.zip", "/dl/menu.zip"}, mine
