"""Non-régression RC.4 : causes précises d'échec de lecture de session, protection des identifiants proxy.
(Ces tests ne prouvent PAS le fonctionnement réel sous Windows : voir docs/RECETTE.md.)"""
import json, os
import pytest
from samory import config, paths, secret
from samory.engines import ytdlp
from samory.security import redact


@pytest.mark.parametrize("line,msg", [
    ("ERROR: Failed to decrypt with DPAPI. See https://github.com/yt-dlp/yt-dlp/issues/10927 for more info", ytdlp.MSG_COOKIES_PROTECTED),
    ("ERROR: Could not copy Chrome cookie database. See https://github.com/yt-dlp/yt-dlp/issues/7271 for more info", ytdlp.MSG_COOKIES_LOCKED),
    ("ERROR: could not find firefox cookies database in C:\\x", ytdlp.MSG_COOKIES_PROFILE),
])
def test_cookie_failures_get_specific_french_message(line, msg):
    got = ytdlp.hint(line)
    assert got == msg and ytdlp.classify(got) == "cookies" and redact(got) == got
    assert "contourn" in ytdlp.MSG_COOKIES_PROTECTED          # jamais de contournement de la protection du navigateur


def test_other_errors_unchanged():
    assert ytdlp.classify(ytdlp.hint("ERROR: Sign in to confirm you're not a bot")) == "auth"
    assert ytdlp.hint("ERROR: HTTP Error 404") == "ERROR: HTTP Error 404"
    assert "DRM" in ytdlp.hint("ERROR: DRM protected")


def test_proxy_password_roundtrip_and_not_clear_on_disk(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "data_dir", lambda: tmp_path, raising=False)
    cfg = config.load(); cfg["proxy"] = "http://p:8080"; cfg["proxy_user"] = "u"; cfg["proxy_pass"] = "S3cret-é"
    config.save(cfg)
    raw = paths.file(config.FILE).read_text(encoding="utf-8")
    assert json.loads(raw)["proxy_user"] == "u"
    if os.name == "nt": assert "S3cret" not in raw and "dpapi:" in raw          # Windows : prouvé par win_e2e (vrai DPAPI)
    assert config.load()["proxy_pass"] == "S3cret-é"
    assert config.public(config.load())["proxy_pass"] == "***"


def test_secret_edge_cases():
    assert secret.protect("") == "" and secret.unprotect("") == ""
    assert secret.unprotect("clair") == "clair"                      # ancienne valeur en clair : lue puis protégée au prochain enregistrement
    if os.name != "nt": assert secret.unprotect("dpapi:AAAA") == ""  # valeur d'une autre machine : vide, sans plantage
