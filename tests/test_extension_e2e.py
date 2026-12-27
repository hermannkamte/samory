"""Chromium réel + extension réelle + hôte natif + service + aria2. Ignoré si Playwright/xvfb/Chromium absents."""
import json, os, pathlib, shutil, subprocess, sys, time
import pytest
from conftest import wait_for

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE_PW = pathlib.Path("/opt/node22/lib/node_modules/playwright")
pytestmark = pytest.mark.skipif(not (NODE_PW.exists() and shutil.which("xvfb-run") and shutil.which("node")), reason="Playwright/xvfb absents")


def test_chromium_extension_end_to_end(origin, home, tmp_path):
    from samory import install
    subprocess.run([sys.executable, str(ROOT / "extension" / "build.py")], check=True, capture_output=True)
    ext = tmp_path / "ext"; shutil.copytree(ROOT / "extension" / "dist" / "chromium", ext)
    m = json.loads((ext / "manifest.json").read_text())        # variante de TEST : permissions optionnelles accordées d'office (l'invite navigateur n'est pas automatisable)
    m["permissions"] += m.pop("optional_permissions"); m["host_permissions"] = m.pop("optional_host_permissions")
    (ext / "manifest.json").write_text(json.dumps(m))
    udd = tmp_path / "chrome-profile"; (udd / "NativeMessagingHosts").mkdir(parents=True)
    mf = install.manifest("chromium", [install.DEV_EXTENSION_ID])
    (udd / "NativeMessagingHosts" / f"{install.HOST_NAME}.json").write_text(json.dumps(mf))
    big = os.urandom(3 * 1024 * 1024)
    origin.add("/dl/report.bin", big); origin.add("/dl/other.bin", big[:2_000_000]); origin.add("/dl/m1.bin", big[:1_500_000]); origin.add("/dl/m2.bin", big[:1_600_000])
    origin.add("/dl/cookie.bin", big[:1_200_000])
    origin.rate["/dl/report.bin"] = origin.rate["/dl/other.bin"] = 700_000     # débit réaliste : un téléchargement navigateur ne finit pas avant la décision de l'extension
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=duration=20:size=640x480:rate=25", "-c:v", "libx264", "-b:v", "2M", "-movflags", "+faststart", str(tmp_path / "clip.mp4")], check=True)
    origin.files["/v/clip.mp4"] = (tmp_path / "clip.mp4").read_bytes()
    origin.add("/page.html", b'<html><body><a id="dl1" href="/dl/report.bin" download>r</a> <a id="dl2" href="/dl/other.bin" download>o</a> <a href="/dl/m1.bin">m1</a> <a href="/dl/m2.bin">m2</a></body></html>')
    origin.files["/v/gated.mp4"] = (tmp_path / "clip.mp4").read_bytes(); origin.gate["/v/gated.mp4"] = "SID=GATE"
    origin.add("/gated.html", b'<html><body><video src="/v/gated.mp4" autoplay muted loop></video></body></html>')
    origin.add("/video.html", b'<html><body><video src="/v/clip.mp4" autoplay muted loop></video></body></html>')
    origin.ctype = {"/page.html": "text/html", "/video.html": "text/html", "/gated.html": "text/html", "/v/gated.mp4": "video/mp4", "/v/clip.mp4": "video/mp4"}
    cfgj = {"userDataDir": str(udd), "extDir": str(ext), "browserDownloads": str(tmp_path / "bdl"), "pageUrl": origin.url("/page.html"), "videoPage": origin.url("/video.html"), "gatedPage": origin.url("/gated.html"),
            "multi": [origin.url("/dl/m1.bin"), origin.url("/dl/m2.bin")], "cookieUrl": origin.url("/dl/cookie.bin")}
    env = dict(os.environ, SAMORY_HOME=os.environ["SAMORY_HOME"], PYTHONPATH=str(ROOT), HKANET_HOME=str(tmp_path / "ng"), HOME=str(tmp_path))
    env["SAMORY_PYTHON"] = sys.executable
    r = subprocess.run(["xvfb-run", "-a", "node", str(ROOT / "tests/e2e/extension.e2e.mjs"), json.dumps(cfgj)], capture_output=True, text=True, env=env, timeout=240)
    line = next((l for l in r.stdout.splitlines() if l.startswith("E2E_RESULT ")), None)
    assert line, r.stdout[-2000:] + r.stderr[-2000:]
    out = json.loads(line[len("E2E_RESULT "):])
    json.dump(out, open(tmp_path / "e2e.json", "w"), indent=2); print(json.dumps(out, indent=1)[:3000])
    assert "error" not in out, out["error"]
    s = out["steps"]
    assert s["ping"]["ok"] and s["ping"]["service"]
    assert s["intercept"]["url"].endswith("/dl/report.bin") and s["intercept"]["engine"] == "aria2"
    assert any(x["url"].endswith("clip.mp4") for x in s["detected"])
    assert s["multi"]["ok"]
    assert s["site_disabled_browser_download"] == "other.bin"
    assert any(("cookie.bin" in (h := p) and hd.get("Cookie") == "sid=E2ECOOKIE") for m_, p, hd in origin.requests if m_ == "GET")
    urls = [j["url"] for j in out["final"]["jobs"]]
    assert any(u.endswith("m1.bin") for u in urls) and any(u.endswith("m2.bin") for u in urls)
    subprocess.run([sys.executable, "-c", "from samory.service import find_running; c=find_running(); c and c.post('/api/shutdown')"], env=env)
    pj = s["page_job"]                                                     # vidéo de page : session transmise, aucun accès à la base de cookies du navigateur
    assert s["page_send"]["ok"] and s["page_send"]["cookies"] >= 1, s["page_send"]
    assert pj["status"] == "done" and pj["title"] != "watch", pj
    assert any("SID=PAGESESSION" in (hd.get("Cookie") or "") for m_, p, hd in origin.requests if m_ == "GET"), origin.requests[-6:]
    gj = s["gated_job"]                                                    # tâche lancée depuis l'application : refus 403 -> l'hôte prévient l'extension -> session envoyée -> reprise
    assert gj["status"] == "done", (gj, s.get("gated_first"))
    assert s["gated_first"] in ("error", "queued", "active") and any("SID=GATE" in (hd.get("Cookie") or "") for m_, p, hd in origin.requests if p == "/v/gated.mp4")
    assert len(s["foreign"]["need"]) == 1 and s["foreign"]["need"][0]["host"] == "example.org"       # jamais d'envoi vers un site non autorisé
    assert s["ping_ver"]["proto"] >= 2 and s["ping_ver"]["version"]
    assert s["revoke"]["ok"]
