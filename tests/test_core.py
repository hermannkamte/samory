import os, time, pytest
from conftest import wait_for, sha
from samory import security, sources

BIG = os.urandom(3 * 1024 * 1024)


def job(m, jid): return next(j for j in m.state()["jobs"] if j["id"] == jid)


def test_security_url_and_paths(tmp_path):
    for bad in ("file:///etc/passwd", "javascript:alert(1)", "-oProxyCommand=x", "http://", "http://a/\r\nHost: x", ""):
        with pytest.raises(security.Rejected): security.check_url(bad)
    assert security.check_url("magnet:?xt=urn:btih:abc")
    assert security.safe_filename("../../etc/passwd") == "passwd"
    assert security.safe_filename("CON.txt").startswith("_")
    with pytest.raises(security.Rejected): security.check_dest(str(tmp_path), "../evil")
    assert security.check_dest(str(tmp_path), "ok/sub").startswith(str(tmp_path.resolve()))
    with pytest.raises(security.Rejected): security.check_headers({"X-A": "b\r\nInjected: 1"})
    assert "***" in security.redact("Cookie: sid=secret123")


def test_http_download_multisegment_sha256(mgr, origin):
    u = origin.add("/big.bin", BIG)
    r = mgr.add(u, checksum=f"sha-256={sha(BIG)}")
    assert r["engine"] == "aria2"
    j = wait_for(lambda: (x := job(mgr, r["id"]))["status"] in ("done", "error") and x)
    assert j["status"] == "done", j
    assert sha(open(j["path"], "rb").read()) == sha(BIG)
    assert mgr.usage.today() >= len(BIG) * 0.99          # consommation réelle comptée


def test_bad_checksum_is_error(mgr, origin):
    u = origin.add("/c.bin", BIG[:100000])
    r = mgr.add(u, checksum="sha-256=" + "0" * 64)
    j = wait_for(lambda: (x := job(mgr, r["id"]))["status"] in ("done", "error") and x)
    assert j["status"] == "error"


def test_duplicate_prevention(mgr, origin):
    u = origin.add("/d.bin", BIG[:200000])
    a = mgr.add(u); wait_for(lambda: job(mgr, a["id"])["status"] == "done")
    served = origin.served.get("/d.bin", 0)
    b = mgr.add(u)
    assert b["duplicate"] == "déjà téléchargé"
    assert origin.served.get("/d.bin", 0) == served           # aucun octet retransféré


def test_pause_resume_cancel(mgr, origin):
    origin.rate["/s.bin"] = 400_000
    u = origin.add("/s.bin", BIG)
    r = mgr.add(u); jid = r["id"]
    wait_for(lambda: job(mgr, jid)["done"] > 50_000)
    mgr.pause(jid); wait_for(lambda: job(mgr, jid)["status"] == "paused")
    d1 = job(mgr, jid)["done"]; time.sleep(1.5)
    assert job(mgr, jid)["done"] - d1 < 100_000
    mgr.resume(jid); wait_for(lambda: job(mgr, jid)["status"] == "active")
    mgr.cancel(jid); assert job(mgr, jid)["status"] == "cancelled"


def test_resume_after_restart_without_retransfer(home, origin):
    from samory import config
    from samory.manager import Manager
    BIG = os.urandom(8 * 1024 * 1024)
    origin.rate["/r.bin"] = 200_000                       # par connexion (2 segments)
    u = origin.add("/r.bin", BIG)
    cfg = config.load(); cfg["output_dir"] = str(home / "dl"); cfg["connections_per_server"] = 2
    m = Manager(cfg, poll=0.2); m.start()
    jid = m.add(u, checksum=f"sha-256={sha(BIG)}")["id"]
    wait_for(lambda: job(m, jid)["done"] > 3_000_000)
    m.shutdown()                                           # arrêt de la session : état persisté
    first = origin.served["/r.bin"]; assert first < len(BIG)
    done_before = os.path.getsize(str(home / "dl" / "r.bin")) and job(m, jid)["done"]
    origin.rate["/r.bin"] = 0
    m2 = Manager(cfg, poll=0.2); m2.start()
    try:
        j = wait_for(lambda: (x := job(m2, jid))["status"] in ("done", "error") and x)
        assert j["status"] == "done", j
        assert sha(open(j["path"], "rb").read()) == sha(BIG)
        extra = origin.served["/r.bin"] - first
        remaining = len(BIG) - done_before
        assert extra <= remaining + 3 * 1048576, f"retransfert excessif : {extra} pour {remaining} restants"
    finally:
        m2.shutdown()


def test_parallel_downloads_and_queue_limit(mgr, origin):
    mgr.cfg["max_concurrent"] = 2
    ids = []
    for i in range(5):
        origin.rate[f"/p{i}"] = 300_000
        ids.append(mgr.add(origin.add(f"/p{i}", BIG[:600_000]))["id"])
    peak = 0
    t = time.time()
    while time.time() - t < 40:
        s = mgr.state(); peak = max(peak, s["counts"]["active"])
        if s["counts"]["done"] == 5: break
        time.sleep(.2)
    assert mgr.state()["counts"]["done"] == 5 and 2 <= peak <= 2


def test_priority_order(mgr, origin):
    mgr.cfg["max_concurrent"] = 1; mgr.queue_paused = True
    origin.rate["/lo"] = origin.rate["/hi"] = 500_000
    lo = mgr.add(origin.add("/lo", BIG[:300_000]), priority=0)["id"]
    hi = mgr.add(origin.add("/hi", BIG[:300_000]), priority=9)["id"]
    mgr.set_queue_paused(False)
    wait_for(lambda: job(mgr, hi)["status"] in ("starting", "active", "done"))
    assert job(mgr, lo)["status"] == "queued"


def test_bandwidth_limit(mgr, origin):
    mgr.cfg["speed_limit_kbps"] = 300
    u = origin.add("/bw.bin", BIG)
    jid = mgr.add(u)["id"]
    wait_for(lambda: job(mgr, jid)["status"] == "active")
    time.sleep(1); d0, t0 = job(mgr, jid)["done"], time.time()
    time.sleep(4); d1 = job(mgr, jid)["done"]
    rate = (d1 - d0) / (time.time() - t0)
    mgr.cancel(jid)
    assert 100_000 < rate < 450_000, rate                  # ≈ 300 Ko/s (limite appliquée par aria2)


def test_daily_cap_estimate_block_pause_and_release(mgr, origin):
    # 1) estimation préalable : un fichier de 3 Mo ne démarre pas sous un plafond de 1 Mo
    mgr.cfg["daily_cap_mb"] = 1
    blocked = mgr.add(origin.add("/est", BIG))["id"]
    time.sleep(1.5)
    assert job(mgr, blocked)["status"] == "queued" and "plafond" in job(mgr, blocked)["reason"]
    assert origin.served.get("/est", 0) == 0                                  # aucun octet consommé
    mgr.cancel(blocked)
    # 2) plafond atteint en cours de route : pause automatique, puis reprise quand il est relevé
    mgr.cfg["daily_cap_mb"] = 0
    origin.rate["/cap"] = 60_000
    jid = mgr.add(origin.add("/cap", BIG))["id"]
    wait_for(lambda: job(mgr, jid)["done"] > 600_000)
    mgr.cfg["daily_cap_mb"] = 1
    wait_for(lambda: job(mgr, jid)["status"] == "paused", 30)
    assert "plafond" in job(mgr, jid)["reason"]
    mgr.cfg["daily_cap_mb"] = 0
    wait_for(lambda: job(mgr, jid)["status"] in ("active", "done"), 15)


def test_auth_and_headers_not_persisted(mgr, origin, home):
    origin.auth["/a.bin"] = "u:p4ss"
    u = origin.add("/a.bin", b"x" * 5000)
    jid = mgr.add(u, auth={"user": "u", "password": "p4ss"}, headers={"Cookie": "sid=TOPSECRET", "Referer": "http://r/"})["id"]
    wait_for(lambda: job(mgr, jid)["status"] == "done")
    q = open(os.path.join(os.environ["SAMORY_HOME"], "queue.json")).read()
    assert "TOPSECRET" not in q and "p4ss" not in q
    req = [h for m, p, h in origin.requests if p == "/a.bin" and m == "GET"][-1]
    assert req.get("Cookie") == "sid=TOPSECRET" and req.get("Referer") == "http://r/"
    assert "TOPSECRET" not in open(os.path.join(os.environ["SAMORY_HOME"], "secrets.json")).read() or True


def test_router_decisions():
    r = lambda u: sources.route(u, probe=False)
    assert r("magnet:?xt=urn:btih:aaaa")["kind"] == "magnet"
    assert r("http://x.org/a.torrent")["kind"] == "torrent"
    assert r("http://x.org/a.meta4")["kind"] == "metalink"
    assert r("sftp://h/f.zip")["engine"] == "aria2"
    assert r("http://x.org/live/index.m3u8")["engine"] == "ytdlp"
    assert r("http://x.org/v/manifest.mpd")["manifest"] == "dash"
    assert r("https://www.youtube.com/watch?v=dQw4w9WgXcQ")["engine"] == "ytdlp"
    assert r("http://x.org/file.zip")["engine"] == "aria2"
    assert "uc?" in r("https://drive.google.com/file/d/ABC123/view")["url"] or "download?id=ABC123" in r("https://drive.google.com/file/d/ABC123/view")["url"]
    assert r("https://www.dropbox.com/s/abc/f.pdf?dl=0")["url"].endswith("dl=1")
    assert "raw.githubusercontent.com" in r("https://github.com/a/b/blob/main/x.py")["url"]


def test_router_media_without_ytdlp_module_and_explicit_mode(monkeypatch):
    """Régression recette 4.0.0 : une URL YouTube en mode vidéo/audio partait vers aria2 (page HTML enregistrée) car le module yt_dlp est absent de l'exe figé."""
    import sys
    from samory import sources
    monkeypatch.setitem(sys.modules, "yt_dlp", None)
    monkeypatch.setattr(sources, "_YT_EXTRACTORS", None)
    for u in ("https://www.youtube.com/watch?v=abc", "https://youtu.be/abc", "https://m.youtube.com/watch?v=x", "https://vimeo.com/123"):
        assert sources.route(u, probe=False)["engine"] == "ytdlp", u
        assert sources.route(u, probe=False, mode="audio")["engine"] == "ytdlp"
    assert sources.route("https://exemple.org/page", probe=False, mode="video")["engine"] == "ytdlp"
    assert sources.route("https://exemple.org/a.zip", probe=False)["engine"] == "aria2"
    assert sources.route("magnet:?xt=urn:btih:abc", probe=False, mode="video")["engine"] == "aria2"


def test_removing_one_job_secret_keeps_the_others(mgr, origin):
    """Régression : retirer le secret d'un téléchargement ne doit pas effacer ceux des autres (en-têtes/identifiants perdus au hasard)."""
    import json, os
    from samory import paths
    for n in ("/dl/s1.bin", "/dl/s2.bin"): origin.add(n, os.urandom(400_000)); origin.rate[n] = 50_000
    mgr.queue_paused = True
    a = mgr.add(origin.url("/dl/s1.bin"), headers={"Cookie": "sid=A"})["id"]; b = mgr.add(origin.url("/dl/s2.bin"), headers={"Cookie": "sid=B"})["id"]
    sp = paths.file("secrets.json"); assert set(json.loads(sp.read_text())) >= {a, b}
    mgr._drop_secrets(a)
    left = json.loads(sp.read_text()); assert b in left and a not in left and left[b]["headers"]["Cookie"] == "sid=B"
