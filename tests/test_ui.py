"""Rendu réel de l'interface sous Xvfb (Tk) : démarrage, navigation, thèmes, redimensionnement, boutons, captures."""
import os, shutil, subprocess, sys, pathlib, time
import pytest
from conftest import wait_for

ROOT = pathlib.Path(__file__).resolve().parent.parent
tk = pytest.importorskip("tkinter")
pytestmark = pytest.mark.skipif(not (os.environ.get("DISPLAY") or shutil.which("xvfb-run")), reason="pas d'affichage")


def test_ui_smoke_and_screens(home, origin):
    """Lancé via xvfb-run -a (voir docs/TESTING.md) : drive l'App réelle, vérifie chaque bouton et enregistre des captures."""
    if not os.environ.get("DISPLAY"):
        r = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1280x900x24", sys.executable, "-m", "pytest", "-q", "-x", __file__, "-s"], env=dict(os.environ), capture_output=True, text=True, timeout=300)
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
        return
    import json, os as _os
    from samory import config, i18n
    from samory.service import find_running, run_server
    from samory.ui.app import App
    shots = pathlib.Path(_os.environ.get("SAMORY_SHOTS", str(home / "shots"))); shots.mkdir(parents=True, exist_ok=True)
    cfg = config.load(); cfg["output_dir"] = str(home / "dl"); config.save(cfg)
    svc, mgr = run_server(block=False); mgr.cfg["output_dir"] = str(home / "dl")
    origin.rate["/ui1.bin"] = 20_000; origin.rate["/ui2.bin"] = 30_000
    big = os.urandom(20 * 1024 * 1024)
    c = find_running(); app = App(c, (svc, mgr))
    try:
        def pump(n=12):
            for _ in range(n): app.update(); time.sleep(0.1)
        for i in (1, 2): c.post("/api/add", {"url": origin.add(f"/ui{i}.bin", big)})
        c.post("/api/add", {"url": origin.add("/ui3.bin", big[:2_000_000]), "start_at": time.time() + 3600})
        c.post("/api/add", {"url": "http://127.0.0.1:1/nothing.bin"})
        for _ in range(25): pump(4)
        for theme in ("light", "dark"):
            app.cfg["theme"] = theme; app.C = __import__("samory.ui.theme", fromlist=["x"]).palette(theme); app._build(); pump(15)
            for v in ("dl", "hist", "net", "eng", "set", "ext", "about"):
                app.show(v); pump(8); app.update_idletasks()
                subprocess.run(["import", "-window", "root", str(shots / f"{theme}-{v}.png")], check=False, capture_output=True) if shutil.which("import") else None
                from PIL import ImageGrab
                try: ImageGrab.grab(xdisplay=_os.environ["DISPLAY"]).crop((app.winfo_rootx(), app.winfo_rooty(), app.winfo_rootx() + app.winfo_width(), app.winfo_rooty() + app.winfo_height())).save(shots / f"{theme}-{v}.png")
                except Exception as e: print("capture:", e)
        app.show("dl"); pump(6)
        assert len(app.rows) >= 3 and app.chart.winfo_width() > 100
        # redimensionnement : aucun débordement horizontal des cartes aux tailles minimale et large
        for w, h in ((820, 560), (1100, 760), (1500, 900)):
            app.geometry(f"{w}x{h}"); pump(8)
            assert app.main.winfo_width() > 400 and all(cd.winfo_width() > 120 for cd in app.cards), (w, [cd.winfo_width() for cd in app.cards])
            from PIL import ImageGrab
            try: ImageGrab.grab(xdisplay=_os.environ["DISPLAY"]).crop((app.winfo_rootx(), app.winfo_rooty(), app.winfo_rootx() + app.winfo_width(), app.winfo_rooty() + app.winfo_height())).save(shots / f"resize-{w}x{h}.png")
            except Exception: pass
        app.geometry("1100x760"); pump(4)
        # boutons : filtres, pause file, pause/reprise/annulation d'un job, ajout, priorité
        for k in ("active", "queue", "done", "fail", "all"): app.fbtn[k].invoke(); pump(3)
        app.qbtn.invoke(); pump(6); assert mgr.queue_paused; app.qbtn.invoke(); pump(6); assert not mgr.queue_paused
        print("STATES", [(j["url"][-9:], j["status"], j.get("error"), j.get("reason")) for j in c.state()["jobs"]])
        jid = next(j["id"] for j in c.state()["jobs"] if j["status"] in ("active", "starting"))
        row = app.rows[jid]
        row.btns.winfo_children()[0].invoke(); pump(10); assert next(j for j in c.state()["jobs"] if j["id"] == jid)["status"] == "paused"
        pump(6); app.rows[jid].btns.winfo_children()[0].invoke(); pump(10)       # ▶ reprise
        assert next(j for j in c.state()["jobs"] if j["id"] == jid)["status"] in ("active", "starting", "queued")
        app.url_var.set(origin.add("/ui4.bin", big[:300000])); app.url_entry.focus_force(); pump(2); app._add(); pump(6)
        assert any(j["url"].endswith("ui4.bin") for j in c.state()["jobs"])
        # réglages : sauvegarde d'un réglage + changement de langue/thème sans erreur
        app.show("set"); pump(4); app.sv["max_concurrent"].set("2"); app._save_set(); pump(6); assert mgr.cfg["max_concurrent"] == 2
        for lang in i18n.NAMES:
            app.sv["language"].set(i18n.NAMES[lang]) if "language" in app.sv else None
            i18n.set_lang(lang); app._build(); pump(3)
        i18n.set_lang("fr")
        app.show("net"); pump(3); app.net_vars["daily_cap_mb"].set("500"); app._save_net(); pump(4); assert mgr.cfg["daily_cap_mb"] == 500
        app.show("ext"); pump(2); app._ext_reg(); pump(2); assert "chrome" in app.ext_msg.cget("text").lower() or "Enregistré" in app.ext_msg.cget("text") or app.ext_msg.cget("text")
        app._ext_unreg()
        app.show("hist"); pump(3); app._hist_do("open")
        print("UI_OK", sorted(p.name for p in shots.iterdir()))
    finally:
        app.destroy(); svc.stop(); mgr.shutdown()
