"""Diagnostic Windows réel (CI) : versions des moteurs + téléchargements légers via le Manager de SAMORY avec journaux complets."""
import sys as _s
_s.stdout.reconfigure(encoding="utf-8", errors="replace")
import json, os, pathlib, subprocess, sys, tempfile, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
ENG = ROOT / "packaging" / "engines"; home = pathlib.Path(tempfile.mkdtemp()); os.environ["SAMORY_HOME"] = str(home)
print("== versions =="); 
for exe, arg in (("aria2c.exe", "--version"), ("yt-dlp.exe", "--version"), ("deno.exe", "--version"), ("ffmpeg.exe", "-version")):
    r = subprocess.run([str(ENG / exe), arg], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(exe, "->", (r.stdout or r.stderr).splitlines()[0] if (r.stdout or r.stderr) else "?", "rc", r.returncode)
print(f"encodage console Python : {sys.stdout.encoding}, locale : {__import__('locale').getpreferredencoding()}")
from samory import config
from samory.manager import Manager
cfg = config.load(); cfg.update(output_dir=str(home / "dl"), aria2_path=str(ENG / "aria2c.exe"), ytdlp_path=str(ENG / "yt-dlp.exe"), ffmpeg_path=str(ENG / "ffmpeg.exe"), deno_path=str(ENG / "deno.exe"), economy_mode=True)
m = Manager(cfg, poll=0.5); m.start()
print("== état moteurs ==", json.dumps({k: m.state()["engines"][k] for k in ("aria2", "ytdlp")}), "deno", m.state()["deno"], "ffmpeg", m.state()["ffmpeg_version"])
def run(label, url, mode="auto", timeout=150):
    print(f"\n== {label} : {url} (mode {mode}) ==", flush=True)
    r = m.add(url, mode=mode, force=True); print("routage :", r.get("engine"), "|", r.get("reason"), flush=True)
    end = time.time() + timeout; last = None
    while time.time() < end:
        j = next(x for x in m.state()["jobs"] if x["id"] == r["id"])
        cur = (j["status"], j.get("phase"), j.get("detail"), j["done"], j["total"])
        if cur != last: print("  ", cur, flush=True); last = cur
        if j["status"] in ("done", "error"): break
        time.sleep(1)
    print("RÉSULTAT", label, j["status"], j.get("error") or "", j.get("path") or "", flush=True)
    return j
res = {}
res["direct"] = run("direct HTTP", "https://raw.githubusercontent.com/hermannkamte/samory/main/LICENSE")
Z = "https://www.youtube.com/watch?v=jNQXAC9IVRw"      # « Me at the zoo » : 19 s, quelques centaines de Ko
res["video"] = run("vidéo YouTube", Z, "video")
res["audio"] = run("audio YouTube", Z, "audio")
print("\n== journal yt-dlp -v (diagnostic brut) ==", flush=True)
r = subprocess.run([str(ENG / "yt-dlp.exe"), "-v", "--ignore-config", "--js-runtimes", f"deno:{ENG / 'deno.exe'}", "--skip-download", "--no-playlist", "-F", Z], capture_output=True, encoding="utf-8", errors="replace", timeout=120)
print((r.stdout or "")[-3500:], "\n--stderr--\n", (r.stderr or "")[-3500:])
m.shutdown()
print("\nSYNTHÈSE", {k: v["status"] for k, v in res.items()})
# relance
