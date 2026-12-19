"""Erreurs d'authentification des plateformes : détection, message français, consentement explicite, choix navigateur/profil, relance, aucune fuite."""
import json, os, pathlib, sys, textwrap, urllib.request
import pytest
from conftest import wait_for
from samory import browsers
from samory.engines import ytdlp

FAKE = textwrap.dedent('''
    import os, sys, pathlib
    a = sys.argv[1:]
    if "--cookies-from-browser" in a:
        spec = a[a.index("--cookies-from-browser") + 1]
        if spec.startswith("edge"): print("ERROR: Could not copy Chrome cookie database. See https://github.com/yt-dlp/yt-dlp/issues/7271", flush=True); sys.exit(1)
        out = a[a.index("-o") + 1].replace("%(title).150B", "video").replace("%(ext)s", "mp4"); pathlib.Path(out).write_bytes(b"x" * 5000)
        print("SAMORYT video", flush=True); print("SAMORYF " + out, flush=True); sys.exit(0)
    print("ERROR: [youtube] abc: Sign in to confirm you're not a bot. Use --cookies-from-browser or --cookies", flush=True); sys.exit(1)
''')


def test_classification_and_french_messages():
    m = ytdlp.hint("ERROR: [youtube] x: Sign in to confirm you’re not a bot")
    assert m == ytdlp.MSG_AUTH and ytdlp.classify(m) == "auth" and "navigateur" in m and "Sign in" not in m
    c = ytdlp.hint("ERROR: Could not copy Chrome cookie database.")
    assert ytdlp.classify(c) == "cookies"
    assert ytdlp.classify("autre erreur") == "" and ytdlp.classify(ytdlp.hint("ERROR: HTTP Error 404")) == ""


def test_spec_validation():
    assert browsers.valid_spec("Chrome") == "chrome" and browsers.valid_spec("firefox:abc.default-release") == "firefox:abc.default-release"
    assert browsers.valid_spec("") == ""
    for bad in ("chrome; calc", "chrome:../x", "ie", "chrome:a:b", "chrome:" + "a" * 80, "--cookies x"):
        with pytest.raises(ValueError): browsers.valid_spec(bad)


def test_detect_profiles_without_reading_cookies(tmp_path, monkeypatch):
    la = tmp_path / "la"; ud = la / "Google/Chrome/User Data"; (ud / "Profile 1").mkdir(parents=True); (ud / "Default").mkdir()
    (ud / "Local State").write_text(json.dumps({"profile": {"info_cache": {"Default": {"name": "Personnel"}, "Profile 1": {"name": "Travail"}}}}), encoding="utf-8")
    ap = tmp_path / "ap"; ff = ap / "Mozilla/Firefox"; ff.mkdir(parents=True)
    (ff / "profiles.ini").write_text("[Profile0]\nName=default-release\nPath=Profiles/ab12.default-release\n", encoding="utf-8")
    monkeypatch.setenv("LOCALAPPDATA", str(la)); monkeypatch.setenv("APPDATA", str(ap)); monkeypatch.setenv("HOME", str(tmp_path / "h"))
    d = {b["id"]: b for b in browsers.detect()}
    assert [p["name"] for p in d["chrome"]["profiles"]] == ["Personnel", "Travail"]
    assert d["firefox"]["profiles"][0]["id"] == "ab12.default-release"


@pytest.fixture
def fake(mgr, tmp_path):
    f = tmp_path / "fake_ytdlp.py"; f.write_text(FAKE, encoding="utf-8")
    mgr.engines["ytdlp"].cmd = [sys.executable, str(f)]; return mgr


def test_auth_error_then_consent_retry_succeeds(fake):
    m = fake; r = m.add("https://www.youtube.com/watch?v=abc", mode="video"); jid = r["id"] if isinstance(r, dict) else r
    j = wait_for(lambda: (v := next((x for x in m.state()["jobs"] if x["id"] == jid), None)) and v["status"] == "error" and v, 30)
    assert j["err_kind"] == "auth" and j["error"] == ytdlp.MSG_AUTH and not j.get("cookies")      # aucun cookie sans consentement
    m.resume(jid, cookies="firefox:ab12.default-release")                                           # consentement explicite (navigateur + profil)
    j = wait_for(lambda: (v := next((x for x in m.state()["jobs"] if x["id"] == jid), None)) and v["status"] == "done" and v, 30)
    assert j["cookies"] == "firefox:ab12.default-release" and j["err_kind"] == ""


def test_cookie_read_failure_is_explained(fake):
    m = fake; r = m.add("https://www.youtube.com/watch?v=zzz", mode="video"); jid = r["id"] if isinstance(r, dict) else r
    wait_for(lambda: next(x for x in m.state()["jobs"] if x["id"] == jid)["status"] == "error", 30)
    m.resume(jid, cookies="edge")
    j = wait_for(lambda: (v := next(x for x in m.state()["jobs"] if x["id"] == jid)) and v["status"] == "error" and v["error"] == ytdlp.MSG_COOKIES_LOCKED and v, 30)
    assert j["err_kind"] == "cookies"


def test_command_has_only_browser_spec_and_nothing_leaks(fake, caplog):
    eng = fake.engines["ytdlp"]
    cmd = eng.build({"dest": str(fake.cfg["output_dir"]), "url": "https://youtu.be/x", "mode": "video", "cookies": "chrome:Profile 1"}, {"economy": False, "speed_limit_kbps": 0})
    i = cmd.index("--cookies-from-browser"); assert cmd[i + 1] == "chrome:Profile 1" and "--cookies" not in cmd
    cmd = eng.build({"dest": "x", "url": "https://youtu.be/x", "mode": "video", "cookies": "chrome; calc"}, {"economy": False, "speed_limit_kbps": 0})
    assert "--cookies-from-browser" not in cmd                                                     # valeur invalide ignorée
    assert not list(pathlib.Path(fake.cfg["output_dir"]).glob("*cookie*"))                         # aucun fichier de cookies créé par SAMORY


def test_api_browsers_resume_and_remember(fake, tmp_path):
    from samory.service import Service, Client
    s = Service(fake); port = s.start(); c = Client(port, s.token)
    try:
        assert "browsers" in c.get("/api/browsers")
        jid = fake.add("https://www.youtube.com/watch?v=q", mode="video"); jid = jid["id"] if isinstance(jid, dict) else jid
        wait_for(lambda: next(x for x in fake.state()["jobs"] if x["id"] == jid)["status"] == "error", 30)
        with pytest.raises(Exception): c.post(f"/api/job/{jid}/resume", {"cookies": "chrome; calc"})
        c.post(f"/api/job/{jid}/resume", {"cookies": "firefox:p1", "remember": True})
        assert c.get("/api/config")["cookies_from_browser"] == "firefox:p1"                          # mémorisé seulement sur demande
        wait_for(lambda: next(x for x in fake.state()["jobs"] if x["id"] == jid)["status"] == "done", 30)
        with pytest.raises(Exception): c.post("/api/config", {"cookies_from_browser": "x:y:z"})
    finally: s.httpd.shutdown()


@pytest.mark.skipif(not (pathlib.Path("/opt/node22/lib/node_modules/playwright").exists()), reason="Playwright absent")
def test_auth_dialog_in_real_chromium(fake, tmp_path):
    import subprocess
    from samory.service import Service, Client
    s = Service(fake); port = s.start(); c = Client(port, s.token)
    try:
        fake.add("https://www.youtube.com/watch?v=ui", mode="video")
        env = {**os.environ, "SAMORY_PORT": str(port), "SAMORY_TOKEN": s.token, "SAMORY_SHOTS": os.environ.get("SAMORY_SHOTS", str(tmp_path))}
        r = subprocess.run(["node", str(pathlib.Path(__file__).parent / "e2e/auth_ui.mjs")], env=env, capture_output=True, text=True, timeout=90)
        assert r.returncode == 0, r.stderr[-1500:]
        out = json.loads(r.stdout.strip().splitlines()[-1]); bad = [k for k, v in out["checks"].items() if not v]
        assert not bad and not out["errors"], (bad, out["errors"])
    finally: s.httpd.shutdown()


def test_add_with_cookies_validated(fake):
    from samory import security
    with pytest.raises(security.Rejected): fake.add("https://youtu.be/x", mode="video", cookies="chrome; calc")
    r = fake.add("https://youtu.be/x2", mode="video", cookies="firefox:p1")
    assert wait_for(lambda: next(x for x in fake.state()["jobs"] if x["id"] == r["id"])["status"] == "done", 30)


def test_redact_masks_signed_url_params_but_not_prose():
    from samory.security import redact
    assert "abc" not in redact("https://x/y?sig=abc&api_key=zz") and "zz" not in redact("api_key=zz")
    assert redact(ytdlp.MSG_AUTH) == ytdlp.MSG_AUTH and redact(ytdlp.MSG_COOKIES_LOCKED) == ytdlp.MSG_COOKIES_LOCKED
