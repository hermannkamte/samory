"""Test de bout en bout de l'installation Windows (CI windows-latest) : installe SAMORY-Setup-x64.exe en silencieux puis vérifie réellement
raccourcis, hôte natif, migration v3, téléchargement, reprise après arrêt brutal, HLS, GUI, portable, désinstallation."""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import hashlib, json, os, pathlib, shutil, struct, subprocess, sys, time, zipfile, winreg
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
from conftest import Origin                      # serveur d'origine de test (Range, débit limité, comptage d'octets)

REL = ROOT / "release"; APP = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Samory"
HOME = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Samory"; UP = pathlib.Path(os.environ["USERPROFILE"])
OK = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name, extra, flush=True); OK.append(bool(cond))
    if not cond: raise SystemExit(f"échec : {name} {extra}")
def sha(b): return hashlib.sha256(b).hexdigest()
def wait(fn, t=120, step=.5):
    end = time.time() + t
    while time.time() < end:
        try:
            r = fn()
            if r: return r
        except Exception: pass
        time.sleep(step)
    return None
def kill_all():
    for n in ("Samory.exe", "samory-host.exe", "aria2c.exe", "yt-dlp.exe", "ffmpeg.exe"): subprocess.run(["taskkill", "/F", "/T", "/IM", n], capture_output=True)
    time.sleep(1.5)
def client():
    from samory import service
    return service.find_running()
def start_service(exe):
    subprocess.Popen([str(exe), "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000008)
    c = wait(client, 40); check("service démarré (" + exe.name + ")", c); return c
def job(c, jid): return next(j for j in c.state()["jobs"] if j["id"] == jid)

# --- 0. anciennes données v3 -------------------------------------------------
old = {"yt-dlp-config.json": json.dumps({"output_dir": str(UP / "Downloads" / "Samory"), "language": "fr", "max_concurrent": 3}),
       "yt-dlp-history.json": json.dumps([{"title": "ancien", "url": "http://x/y", "path": "C:/x"}]), "yt-dlp-queue.json": "[]"}
for n, v in old.items(): (UP / n).write_text(v)
before = {n: (UP / n).read_bytes() for n in old}

# --- 1. installation silencieuse --------------------------------------------
try:
    r = subprocess.run([str(REL / "SAMORY-Setup-x64.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/TASKS=desktopicon", "/LOG=" + str(ROOT / "setup.log")], timeout=240)
    rc = r.returncode
except subprocess.TimeoutExpired:
    rc = "timeout"; subprocess.run(["tasklist"]); lg = HOME / "samory.log"; print(lg.read_text(errors="replace") if lg.exists() else "pas de samory.log")
check("installateur code 0", rc == 0, rc)
for f in ("Samory.exe", "samory-host.exe", "bin/aria2c.exe", "bin/yt-dlp.exe", "bin/ffmpeg.exe", "bin/ffprobe.exe", "extension/chromium/manifest.json", "extension/firefox/manifest.json"):
    check("fichier installé " + f, (APP / f).exists())
desk = pathlib.Path(os.environ["USERPROFILE"]) / "Desktop" / "SAMORY.lnk"
pub = pathlib.Path(os.environ.get("PUBLIC", "C:/Users/Public")) / "Desktop" / "SAMORY.lnk"
check("raccourci bureau", desk.exists() or pub.exists())
sm = pathlib.Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/SAMORY.lnk"
check("raccourci menu Démarrer", sm.exists())
for name, key in (("Chrome", r"Software\Google\Chrome\NativeMessagingHosts\com.hka.samory"), ("Edge", r"Software\Microsoft\Edge\NativeMessagingHosts\com.hka.samory"), ("Firefox", r"Software\Mozilla\NativeMessagingHosts\com.hka.samory")):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k: mp = winreg.QueryValue(k, None)
    m = json.loads(pathlib.Path(mp).read_text()); check(f"hôte natif {name}", pathlib.Path(m["path"]).exists() and m["name"] == "com.hka.samory", m["path"])

# --- 2. migration ------------------------------------------------------------
c = start_service(APP / "Samory.exe")
check("migration : historique v3 importé", (HOME / "history.json").exists() and "ancien" in (HOME / "history.json").read_text())
check("migration : fichiers v3 intacts", all((UP / n).read_bytes() == before[n] for n in old))
check("moteurs détectés", all(c.state()["engines"][k]["available"] for k in ("aria2", "ytdlp")) and c.state()["ffmpeg"], json.dumps(c.state()["engines"]))

# --- 3. téléchargement réel + reprise après arrêt brutal ----------------------
o = Origin(); small = os.urandom(3_000_000); big = os.urandom(24_000_000)
o.add("/dl/small.bin", small); o.add("/dl/big.bin", big); o.rate["/dl/big.bin"] = 60_000
dl = pathlib.Path(c.get("/api/config")["output_dir"])
r = subprocess.run([str(APP / "Samory.exe"), "add", o.url("/dl/small.bin")], capture_output=True, text=True); check("CLI add", r.returncode == 0, r.stdout + r.stderr)
check("téléchargement terminé", wait(lambda: any(j["status"] == "done" for j in c.state()["jobs"]), 90))
check("contenu identique (SHA-256)", wait(lambda: (dl / "small.bin").exists() and sha((dl / "small.bin").read_bytes()) == sha(small), 20))
jid = c.post("/api/add", {"url": o.url("/dl/big.bin")})["id"]
check("big démarré", wait(lambda: job(c, jid)["done"] > 4_000_000, 120), str(job(c, jid)))
served_before = o.served.get("/dl/big.bin", 0); kill_all()
check("fichier partiel conservé", any(p.name.startswith("big.bin") for p in dl.iterdir()))
o.rate["/dl/big.bin"] = 0
c = start_service(APP / "Samory.exe")
check("reprise : terminé", wait(lambda: job(c, jid)["status"] == "done", 120), str(job(c, jid)))
check("reprise : contenu identique", sha((dl / "big.bin").read_bytes()) == sha(big))
extra = o.served["/dl/big.bin"] - len(big)
check("reprise sans re-transfert complet", o.served["/dl/big.bin"] < len(big) * 1.35, f"servi={o.served['/dl/big.bin']} extra={extra}")

# --- 4. HLS (yt-dlp + ffmpeg embarqués) --------------------------------------
hd = ROOT / "hls"; hd.mkdir(exist_ok=True)
subprocess.run([str(APP / "bin/ffmpeg.exe"), "-v", "error", "-f", "lavfi", "-i", "testsrc=d=6:s=320x240:r=15", "-f", "lavfi", "-i", "sine=frequency=440:duration=6", "-c:v", "libx264", "-c:a", "aac", "-shortest", "-f", "hls", "-hls_time", "2", "-hls_list_size", "0", str(hd / "p.m3u8")], check=True)
for f in hd.iterdir(): o.add("/hls/" + f.name, f.read_bytes())
hid = c.post("/api/add", {"url": o.url("/hls/p.m3u8")})["id"]
check("HLS routé vers yt-dlp", job(c, hid)["engine"] == "ytdlp")
check("HLS terminé", wait(lambda: job(c, hid)["status"] == "done", 120), str(job(c, hid)))

for mode in ("audio", "video"):
    aid = c.post("/api/add", {"url": o.url("/hls/p.m3u8"), "mode": mode, "force": True})["id"]
    check(f"mode {mode} routé vers yt-dlp", job(c, aid)["engine"] == "ytdlp")
    check(f"mode {mode} terminé", wait(lambda: job(c, aid)["status"] == "done", 120), str(job(c, aid).get("error")))
    check(f"mode {mode} : fichier {'mp3' if mode == 'audio' else 'mp4'}", job(c, aid)["path"].lower().endswith(".mp3" if mode == "audio" else ".mp4"))
# session du navigateur (consentement) : le vrai yt-dlp.exe Windows doit accepter la forme navigateur[:profil] ; soit il lit la session (terminé),
# soit l'échec est expliqué en français (err_kind=cookies) — jamais une erreur d'usage brute. Aucun cookie dans les journaux.
c.get("/api/browsers")
for spec in ("firefox:profil-inexistant", "chrome", "edge"):
    cid = c.post("/api/add", {"url": o.url("/hls/p.m3u8"), "mode": "video", "force": True, "cookies": spec})["id"]
    wait(lambda: job(c, cid)["status"] in ("done", "error"), 150); jj = job(c, cid)
    print("  cookies", spec, "->", jj["status"], jj.get("err_kind"), (jj.get("error") or "")[:160], flush=True)
    check(f"session navigateur {spec} : terminé ou erreur expliquée en français", jj["status"] == "done" or (jj["status"] == "error" and jj.get("err_kind") in ("cookies", "auth")) or "profil" in (jj.get("error") or "").lower() or "cookies" in (jj.get("error") or "").lower(), str(jj.get("error")))
c.post("/api/config", {"proxy_user": "e2e", "proxy_pass": "MotDePasse-E2E-é"})
raw = (HOME / "config.json").read_text(encoding="utf-8")
check("mot de passe proxy protégé (DPAPI) sur disque", "MotDePasse-E2E" not in raw and '"dpapi:' in raw)
check("mot de passe proxy masqué par l'API", c.get("/api/config")["proxy_pass"] == "***")
c.post("/api/config", {"proxy_user": "", "proxy_pass": ""})
import zipfile
zn = zipfile.ZipFile(REL / "SAMORY-App-x64.zip").namelist()
check("mise à jour légère : application + extensions, sans moteurs", any(n.endswith("extension/chromium/confirm.html") for n in zn) and any(n.endswith("extension/firefox/manifest.json") for n in zn) and not any("/bin/" in n or n.startswith("bin/") for n in zn))
ab = c.get("/api/about")
check("À propos et licences : documents juridiques installés", {"LICENSE", "THIRD_PARTY_LICENSES", "PRIVACY.md", "TERMS_OF_USE.md", "SECURITY.md", "COMPLIANCE.md", "NOTICE", "SBOM.cdx.json"} <= set(ab["docs"]), str(ab["docs"]))
sb = json.loads((APP / "legal" / "SBOM.cdx.json").read_text(encoding="utf-8")); check("SBOM : empreintes SHA-256 des moteurs", all(x.get("hashes") for x in sb["components"] if x["name"] in ("aria2", "yt-dlp", "ffmpeg", "deno")), json.dumps([x["name"] for x in sb["components"] if not x.get("hashes")]))
print("  versions moteurs :", [(x["name"], x["version"]) for x in sb["components"]], flush=True)
st = c.state(); check("versions affichées", st["engines"]["aria2"]["version"] and st["engines"]["ytdlp"]["version"] and st["ffmpeg_version"], json.dumps(st["engines"]))
check("deno détecté", st["deno"])

# --- 5. hôte natif par stdio --------------------------------------------------
p = subprocess.Popen([str(APP / "samory-host.exe")], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
msg = json.dumps({"cmd": "ping"}).encode(); p.stdin.write(struct.pack("=I", len(msg)) + msg); p.stdin.flush()
n = struct.unpack("=I", p.stdout.read(4))[0]; resp = json.loads(p.stdout.read(n)); p.kill()
check("hôte natif répond", resp.get("ok") and resp.get("service"), str(resp))

# --- 6. interface : lancement comme le raccourci du bureau, puis lecture réelle de la page par Edge ----------------
kill_all()
(UP / "Downloads" / "Samory").mkdir(parents=True, exist_ok=True)
g = subprocess.run([str(APP / "Samory.exe")], timeout=60); c = wait(client, 40)
check("Samory.exe (icône) : service actif", c)
c.post("/api/config", {"first_run_done": True})
j2 = c.post("/api/add", {"url": o.url("/dl/small.bin"), "force": True})
wait(lambda: any(x["status"] == "done" for x in c.state()["jobs"]), 60)
ps = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*--app=http://127.0.0.1*' } | Measure-Object | % Count"], capture_output=True, text=True)
check("fenêtre d'application Edge ouverte par Samory.exe", ps.stdout.strip() not in ("", "0"), ps.stdout + ps.stderr)
subprocess.run(["taskkill", "/F", "/T", "/IM", "msedge.exe"], capture_output=True); time.sleep(1)
fp = subprocess.run(["powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.FolderBrowserDialog; $d.Description='x'; 'OK-' + $d.GetType().Name"], capture_output=True, text=True, timeout=60)
check("sélecteur de dossier Windows : construit (non affiché)", "OK-FolderBrowserDialog" in fp.stdout, fp.stdout + fp.stderr)
chk = c.get("/api/update/status"); check("mise à jour : service répond (état au repos)", chk.get("running") is False)
import urllib.request as _u
ico = _u.urlopen(f"http://127.0.0.1:{json.loads((HOME / 'service.json').read_text())['port']}/ui/favicon.ico", timeout=10).read()
check("icône SAMORY servie à la fenêtre (favicon.ico)", ico[:4] == b"\x00\x00\x01\x00" and len(ico) > 1000)
info = json.loads((HOME / "service.json").read_text()); url = f"http://127.0.0.1:{info['port']}/ui/#t={c.post('/api/ticket')['ticket']}"
edge = next(p for p in (os.environ.get("ProgramFiles(x86)", "") + r"\Microsoft\Edge\Application\msedge.exe", os.environ.get("ProgramFiles", "") + r"\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
shots = ROOT / "win-shots"; shots.mkdir(exist_ok=True)
prof = ROOT / "edge-prof"; common = [edge, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={prof}", "--virtual-time-budget=9000", "--window-size=1500,900"]
dom = subprocess.run(common + ["--dump-dom", url], capture_output=True, timeout=90, text=True, encoding="utf-8").stdout
check("interface réelle : page rendue par Edge avec le téléchargement du service", "small.bin" in dom and "Download Controller" in dom and "Téléchargements" in dom, dom[-300:] if not ("small.bin" in dom) else "")
check("interface réelle : aucun contenu fictif", "Conférence_HK" not in dom and "ubuntu-26.04" not in dom)
subprocess.run(common + [f"--screenshot={shots / 'samory-ui-win-light.png'}", url], capture_output=True, timeout=90)
check("capture Windows de l'interface enregistrée", (shots / "samory-ui-win-light.png").exists() and (shots / "samory-ui-win-light.png").stat().st_size > 20000)
kill_all()

# --- 7. portable --------------------------------------------------------------
pz = REL / "SAMORY-Portable-x64.zip"; pdir = ROOT / "portable"; shutil.rmtree(pdir, ignore_errors=True)
zipfile.ZipFile(pz).extractall(pdir); pe = pdir / "Samory" / "Samory.exe"
check("portable : exe + flag", pe.exists() and (pdir / "Samory" / "portable.flag").exists())
shutil.rmtree(HOME, ignore_errors=True)
os.environ["SAMORY_HOME"] = str(pdir / "Samory" / "data")      # le client de test lit le service.json du portable
c = start_service(pe)
check("portable : données dans son dossier", (pdir / "Samory" / "data" / "service.json").exists() and not HOME.exists())
r = c.post("/api/add", {"url": o.url("/dl/small.bin"), "force": True}); check("portable : téléchargement", wait(lambda: job(c, r["id"])["status"] == "done", 90))
kill_all(); os.environ.pop("SAMORY_HOME")

# --- 8. désinstallation -------------------------------------------------------
subprocess.run([str(APP / "unins000.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES"], check=True); time.sleep(3)
check("désinstallé : exe retiré", not (APP / "Samory.exe").exists())
check("désinstallé : raccourcis retirés", not sm.exists() and not desk.exists())
try:
    winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\NativeMessagingHosts\com.hka.samory"); gone = False
except FileNotFoundError: gone = True
check("désinstallé : hôte natif retiré", gone)
check("données utilisateur conservées", (dl / "big.bin").exists())
print(f"E2E WINDOWS : {sum(OK)}/{len(OK)} OK")
