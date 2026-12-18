"""Prépare la mise à jour légère : une archive par moteur (SHA-256) + engines.json (manifeste par composant).
Usage : make_components.py <dossier moteurs> <dossier sortie release>   — écrit aussi <moteurs>/engines.json (embarqué dans l'application)."""
import hashlib, json, pathlib, sys, zipfile
COMP = {"aria2": ["aria2c.exe"], "yt-dlp": ["yt-dlp.exe"], "ffmpeg": ["ffmpeg.exe", "ffprobe.exe"], "deno": ["deno.exe"]}
sha = lambda b: hashlib.sha256(b).hexdigest()


def main(src, out):
    src, out = pathlib.Path(src), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); comps = {}
    for name, files in COMP.items():
        z = out / f"engine-{name}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in files: zf.write(src / f, f)
        fh = {f: sha((src / f).read_bytes()) for f in files}
        comps[name] = {"version": fh[files[0]][:8], "asset": z.name, "asset_sha256": sha(z.read_bytes()), "size": z.stat().st_size, "files": fh}
    m = json.dumps({"schema": 1, "components": comps}, indent=2)
    (out / "engines.json").write_text(m); (src / "engines.json").write_text(m); print(m)


if __name__ == "__main__": main(*sys.argv[1:3])
