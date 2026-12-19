"""Vidéo d'une page : session transmise par l'extension (API officielle `cookies`), navigateur ouvert, nom lisible."""
import glob, os, pathlib, sys, tempfile, textwrap
import pytest
from conftest import wait_for
from samory import security

FAKE = textwrap.dedent('''
    import sys, pathlib
    a = sys.argv[1:]
    if "--cookies-from-browser" in a: print("ERROR: Could not copy Chrome cookie database.", flush=True); sys.exit(1)
    ok = False
    if "--cookies" in a:
        t = pathlib.Path(a[a.index("--cookies") + 1]).read_text(encoding="utf-8")
        ok = "\\tSID\\tsecret-sid" in t and "#HttpOnly_.youtube.com" in t and t.startswith("# Netscape HTTP Cookie File")
    if not ok: print("ERROR: [youtube] abc: Sign in to confirm you're not a bot.", flush=True); sys.exit(1)
    out = a[a.index("-o") + 1].replace("%(title).150B", "Ma vidéo").replace("%(ext)s", "mp4"); pathlib.Path(out).write_bytes(b"x" * 5000)
    print("SAMORYT Ma vidéo", flush=True); print("SAMORYF " + out, flush=True)
''')
JAR = [{"domain": ".youtube.com", "path": "/", "secure": True, "http": True, "exp": 2000000000, "name": "SID", "value": "secret-sid"},
       {"domain": "www.youtube.com", "path": "/", "secure": False, "http": False, "exp": 0, "name": "PREF", "value": "a=b"}]
URL = "https://www.youtube.com/watch?v=abc"


def test_jar_validation():
    assert len(security.check_jar(JAR, URL)) == 2 and security.check_jar(None, URL) == []
    for bad in ([{"domain": ".evil.com", "name": "a", "value": "b"}], [{"domain": ".youtube.com", "name": "a", "value": "x\ty"}], "x", [JAR[0]] * 401, [1]):
        with pytest.raises(security.Rejected): security.check_jar(bad, URL)
    txt = security.netscape(security.check_jar(JAR, URL))
    assert "#HttpOnly_.youtube.com\tTRUE\t/\tTRUE\t2000000000\tSID\tsecret-sid" in txt and "www.youtube.com\tFALSE" in txt


@pytest.fixture
def fake(mgr, tmp_path):
    f = tmp_path / "fake_ytdlp.py"; f.write_text(FAKE, encoding="utf-8")
    mgr.engines["ytdlp"].cmd = [sys.executable, str(f)]; return mgr


def test_video_with_extension_session_no_browser_access(fake):
    m = fake; before = set(glob.glob(str(__import__("samory").paths.home() / "ck" / "*")))
    r = m.add(URL, mode="video", jar=JAR, title="Ma vidéo – page"); jid = r["id"]
    assert "secret-sid" not in str(m.view(m.jobs[jid]))                       # jamais exposé à l'interface
    j = wait_for(lambda: (v := next(x for x in m.state()["jobs"] if x["id"] == jid)) and v["status"] in ("done", "error") and v, 30)
    assert j["status"] == "done" and j["title"] == "Ma vidéo", j              # le titre réel remplace le nom d'affichage
    assert set(glob.glob(str(__import__("samory").paths.home() / "ck" / "*"))) == before      # fichier temporaire supprimé
    assert "secret-sid" not in (pathlib.Path(m.spath).read_text(encoding="utf-8") if os.path.exists(m.spath) else "")      # secrets retirés en fin de job


def test_without_session_fails_but_keeps_page_title_not_watch(fake):
    m = fake; r = m.add(URL, mode="video", title="Ma vidéo – page"); jid = r["id"]
    j = wait_for(lambda: (v := next(x for x in m.state()["jobs"] if x["id"] == jid)) and v["status"] == "error" and v, 30)
    assert j["title"] == "Ma vidéo – page" and j["err_kind"] == "auth" and "extension SAMORY" in j["error"]      # plus de « watch »
    with pytest.raises(security.Rejected): m.add(URL, mode="video", jar=[{"domain": ".evil.com", "name": "a", "value": "b"}])


def test_pending_sessions_then_attach_once(fake):
    m = fake; jid = m.add(URL, mode="video", title="Vidéo")["id"]
    wait_for(lambda: next(x for x in m.state()["jobs"] if x["id"] == jid)["status"] == "error", 30)
    assert [p["id"] for p in m.sessions_pending()] == [jid]
    m.attach_session(jid, JAR)
    j = wait_for(lambda: (v := next(x for x in m.state()["jobs"] if x["id"] == jid)) and v["status"] == "done" and v, 30)
    assert j["title"] == "Ma vidéo" and m.sessions_pending() == []
    j2 = m.add("https://www.youtube.com/watch?v=zzz", mode="video")["id"]
    wait_for(lambda: next(x for x in m.state()["jobs"] if x["id"] == j2)["status"] == "error", 30)
    bad = [{**JAR[0], "value": "faux"}]
    m.attach_session(j2, bad)
    wait_for(lambda: next(x for x in m.state()["jobs"] if x["id"] == j2)["status"] == "error", 30)
    import time; time.sleep(1.5)
    assert m.sessions_pending() == []                      # un seul nouvel essai : pas de boucle
    with pytest.raises(security.Rejected): m.attach_session(j2, [])


def test_host_commands_validate():
    from samory import host
    assert host.handle({"cmd": "job_session", "job": "../x", "jar": []}, client_factory=lambda: object())["ok"] is False


def test_session_lifecycle_ttl_revoke_crash(fake, tmp_path):
    import json as _j, time as _t
    from samory import paths, store
    m = fake
    jid = m.add(URL, mode="video", headers={"Referer": "https://www.youtube.com/"})["id"]; wait_for(lambda: next(x for x in m.state()["jobs"] if x["id"] == jid)["status"] == "error", 30)
    sec = lambda: store.read(m.spath, {})
    assert "exp" in sec()[jid]                                   # échec : conservation bornée (10 min)
    m.attach_session(jid, JAR); assert "secret-sid" not in pathlib.Path(m.spath).read_text(encoding="utf-8") or os.name != "nt"
    m.jobs[jid]["status"] = "error"
    assert m.revoke_sessions()["revoked"] >= 0 and "jar" not in sec().get(jid, {})        # révocation immédiate
    store.update(m.spath, {}, lambda s: (s.setdefault(jid, {}).update({"jar": "x", "jar_exp": _t.time() - 5}), s)[1], private=True)
    m.sweep_sessions(); assert "jar" not in sec().get(jid, {})                              # jar périmé
    store.update(m.spath, {}, lambda s: (s.update({"fantome": {"headers": {}, "jar": "x"}}), s)[1], private=True)
    ck = paths.home() / "ck"; ck.mkdir(exist_ok=True); (ck / "ck-orphan.txt").write_text("x")      # reste d'un arrêt brutal
    m.sweep_sessions(startup=True)
    assert "fantome" not in sec() and not list(ck.iterdir())


def test_retry_once_then_clear_message(fake):
    m = fake; jid = m.add(URL, mode="video")["id"]; wait_for(lambda: next(x for x in m.state()["jobs"] if x["id"] == jid)["status"] == "error", 30)
    m.attach_session(jid, [{**JAR[0], "value": "faux"}])
    j = wait_for(lambda: (v := next(x for x in m.state()["jobs"] if x["id"] == jid)) and v["status"] == "error" and v["error"].startswith("La session transmise") and v, 30)
    from samory.manager import store as st
    assert "jar" not in st.read(m.spath, {}).get(jid, {}) and m.sessions_pending() == []   # session déjà essayée effacée, aucun nouvel essai


def test_manual_and_extension_add_are_equivalent(mgr):
    a = mgr.add("https://example.org/v/clip.mp4", mode="auto"); b = mgr.add("https://example.org/v/clip.mp4", mode="auto", title="Page", jar=None)
    assert b.get("duplicate") and a["engine"] == b["engine"] and a["mode"] == b["mode"]        # même route, même clé : pas de doublon selon l'origine de l'ajout


def test_compat_constants():
    from samory.manager import PROTO, MIN_EXT_PROTO
    assert PROTO >= MIN_EXT_PROTO >= 1
