"""Mise à jour légère : seuls les composants différents sont téléchargés, tout est vérifié par SHA-256 avant écriture."""
import hashlib, http.server, io, json, threading, zipfile
import pytest
from samory import paths, security, update

sha = lambda b: hashlib.sha256(b).hexdigest()


def zipb(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, d in files.items(): z.writestr(n, d)
    return b.getvalue()


@pytest.fixture
def server(monkeypatch, tmp_path):
    state = {"hits": []}
    ytz = zipb({"yt-dlp.exe": b"NEW-YTDLP"}); ar = zipb({"aria2c.exe": b"ARIA"})
    man = {"components": {
        "yt-dlp": {"version": "n", "asset": "engine-yt-dlp.zip", "asset_sha256": sha(ytz), "size": len(ytz), "files": {"yt-dlp.exe": sha(b"NEW-YTDLP")}},
        "aria2": {"version": "a", "asset": "engine-aria2.zip", "asset_sha256": sha(ar), "size": len(ar), "files": {"aria2c.exe": sha(b"ARIA")}}}}
    blobs = {"/engines.json": json.dumps(man).encode(), "/engine-yt-dlp.zip": ytz, "/engine-aria2.zip": ar}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            state["hits"].append(self.path)
            if self.path == "/api":
                base = f"http://127.0.0.1:{self.server.server_port}"
                body = json.dumps([{"tag_name": "v9.0.0", "prerelease": False, "draft": False, "assets": [{"name": n[1:], "browser_download_url": base + n} for n in blobs]},
                                   {"tag_name": "v9.1.0-rc.1", "prerelease": True, "draft": False, "assets": []}]).encode()
            else: body = blobs.get(self.path, b"")
            self.send_response(200 if (self.path == "/api" or self.path in blobs) else 404); self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("SAMORY_UPDATE_URL", f"http://127.0.0.1:{srv.server_port}/api")
    bd = tmp_path / "bin"; bd.mkdir(); monkeypatch.setattr(paths, "bin_dir", lambda: bd); monkeypatch.setattr(paths, "app_dir", lambda: tmp_path / "app")
    (bd / "aria2c.exe").write_bytes(b"ARIA")                       # déjà à jour : ne doit PAS être retéléchargé
    (bd / "yt-dlp.exe").write_bytes(b"OLD")
    yield state, bd; srv.shutdown()


def test_prerelease_ignored_for_stable_and_only_changed_engines(server):
    state, bd = server
    plan = update.check(allow_prerelease=False)
    assert plan["latest"] == "9.0.0" and plan["newer"]
    assert [e["name"] for e in plan["engines"]] == ["yt-dlp"]       # aria2 identique : rien à télécharger
    assert update.apply_engines(plan) == ["yt-dlp"]
    assert (bd / "yt-dlp.exe").read_bytes() == b"NEW-YTDLP" and (bd / "aria2c.exe").read_bytes() == b"ARIA"
    assert "/engine-aria2.zip" not in state["hits"]
    assert update.check(allow_prerelease=False)["engines"] == []     # idempotent
    assert update.check(allow_prerelease=True)["latest"] == "9.1.0-rc.1"


def test_bad_hash_refused_and_nothing_written(server, monkeypatch):
    state, bd = server
    plan = update.check(allow_prerelease=False); plan["engines"][0]["files"]["yt-dlp.exe"] = "0" * 64
    with pytest.raises(security.Rejected): update.apply_engines(plan)
    assert (bd / "yt-dlp.exe").read_bytes() == b"OLD"
    plan = update.check(allow_prerelease=False); plan["engines"][0]["asset_sha256"] = "0" * 64
    with pytest.raises(security.Rejected): update.apply_engines(plan)
    assert (bd / "yt-dlp.exe").read_bytes() == b"OLD"


def test_version_order():
    assert update.parse("4.0.1-rc.1") < update.parse("4.0.1") < update.parse("4.1.0")
