"""Télécharge aria2 / yt-dlp / FFmpeg (Windows x64) dans <dest> avec vérification SHA-256. Utilisé par la CI de build, pas à l'exécution."""
import hashlib, io, json, pathlib, sys, urllib.request, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from samory import install


def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "samory-build"}), timeout=300).read()
def sha(b): return hashlib.sha256(b).hexdigest()


def main(dest):
    d = pathlib.Path(dest); d.mkdir(parents=True, exist_ok=True); info = {}
    install.fetch_aria2(str(d)); info["aria2"] = install.ARIA2["url"]                       # double SHA-256 épinglé
    exe = get("https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe")
    sums = get("https://github.com/yt-dlp/yt-dlp/releases/latest/download/SHA2-256SUMS").decode()
    want = next(l.split()[0] for l in sums.splitlines() if l.strip().endswith("yt-dlp.exe") and not l.strip().endswith("_x86.exe") and l.split()[-1].lstrip("*") == "yt-dlp.exe")
    assert sha(exe) == want, "yt-dlp.exe : SHA-256 inattendu"; (d / "yt-dlp.exe").write_bytes(exe); info["yt-dlp"] = want
    base = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/"
    z = get(base + "ffmpeg-master-latest-win64-gpl.zip"); cs = get(base + "checksums.sha256").decode()
    want = next(l.split()[0] for l in cs.splitlines() if l.strip().endswith("ffmpeg-master-latest-win64-gpl.zip"))
    assert sha(z) == want, "ffmpeg : SHA-256 inattendu"
    zf = zipfile.ZipFile(io.BytesIO(z))
    for n in zf.namelist():
        if n.endswith(("/bin/ffmpeg.exe", "/bin/ffprobe.exe")): (d / pathlib.Path(n).name).write_bytes(zf.read(n))
    info["ffmpeg"] = want
    base = "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip"
    z = get(base); txt = get(base + ".sha256sum").decode()
    import re; want = re.search(r"[0-9a-fA-F]{64}", txt).group(0).lower()        # format PowerShell « Hash : … »
    assert sha(z) == want, "deno : SHA-256 inattendu"
    (d / "deno.exe").write_bytes(zipfile.ZipFile(io.BytesIO(z)).read("deno.exe")); info["deno"] = want   # runtime JS requis par yt-dlp (YouTube…)
    import subprocess
    vers = {}                                                                   # versions exactes embarquées (SBOM, offre de code source) : lues sur les binaires eux-mêmes
    for n, args in (("aria2", ["aria2c.exe", "--version"]), ("yt-dlp", ["yt-dlp.exe", "--version"]), ("ffmpeg", ["ffmpeg.exe", "-version"]), ("deno", ["deno.exe", "--version"])):
        try: vers[n] = subprocess.run([str(d / args[0])] + args[1:], capture_output=True, text=True, timeout=60).stdout.strip().splitlines()[0]
        except Exception as ex: vers[n] = f"inconnue ({type(ex).__name__})"
    info["versions"] = vers
    (d / "engines-sources.json").write_text(json.dumps(info, indent=2)); print(json.dumps(info, indent=2))


if __name__ == "__main__": main(sys.argv[1])
