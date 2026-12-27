"""Aucune contrainte inutile : yt-dlp est lancé comme en exécution directe (sans cookies, sans session), sauf demande explicite."""
import json, sys, textwrap, pathlib
from conftest import wait_for
from samory import config, paths
from samory.engines.ytdlp import YtdlpEngine

EFF = {"economy": False, "speed_limit_kbps": 0}
URL = "https://www.youtube.com/watch?v=Cz53iKKutDQ"


def build(cfg, job):
    e = YtdlpEngine(cfg); e.cmd = ["yt-dlp"]; return e.build({"url": URL, "mode": "video", "dest": "/tmp/o", **job}, EFF)


def test_default_command_has_no_cookie_flag_even_with_legacy_setting():
    c = build({"cookies_from_browser": "edge", "proxy": ""}, {})            # ancien réglage global présent dans la config : ignoré
    assert not any("cookies" in a for a in c) and "--proxy" not in c and c[-2:] == ["--", URL]
    assert "--ignore-config" in c and "--no-playlist" in c


def test_cookies_only_when_explicit_for_that_job():
    assert "--cookies-from-browser" in build({}, {"cookies": "firefox"})


def test_legacy_setting_purged_on_load(tmp_path, monkeypatch):
    p = paths.file(config.FILE); p.write_text(json.dumps({"cookies_from_browser": "chrome", "proxy": ""}), encoding="utf-8")
    assert "cookies_from_browser" not in config.load()


FAKE = textwrap.dedent('''
    import sys
    print("ERROR: [youtube] abc: Sign in to confirm you're not a bot", flush=True); sys.exit(1)
''')


def test_command_and_raw_engine_output_stay_visible(mgr, tmp_path):
    f = tmp_path / "f.py"; f.write_text(FAKE); mgr.engines["ytdlp"].cmd = [sys.executable, str(f)]
    jid = mgr.add(URL, mode="video")["id"]
    wait_for(lambda: mgr.jobs[jid]["status"] == "error", 30)
    log = " ".join(t for _, t in mgr.jobs[jid]["log"])
    assert "Commande : " in log and "--cookies" not in log                       # commande comparable à une exécution directe
    assert "Sortie d'origine du moteur" in log and "Sign in to confirm" in log   # erreur d'origine consultable


def test_stale_job_cookies_cleared_after_update(mgr):
    jid = mgr.add("https://example.org/a.mp4", mode="video")["id"]
    mgr.jobs[jid]["cookies"] = "edge"; mgr.jobs[jid]["status"] = "error"; mgr._persist(force=True)
    from samory.manager import Manager
    m2 = Manager(mgr.cfg); assert m2.jobs[jid]["cookies"] == ""
