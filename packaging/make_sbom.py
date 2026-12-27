"""Inventaire des composants (SBOM, CycloneDX 1.5 JSON). Usage : make_sbom.py <sortie.json> [dossier moteurs]
Sans dossier moteurs : base de référence (versions/empreintes « résolues à la fabrication »). Avec : versions lues par fetch_engines.py et SHA-256 réels."""
import hashlib, json, pathlib, re, sys, uuid
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from samory import __version__

ENGINES = [  # nom, fichier(s), licence SPDX, source
    ("aria2", ["aria2c.exe"], "GPL-2.0-or-later", "https://github.com/aria2/aria2", "1.37.0"),
    ("yt-dlp", ["yt-dlp.exe"], "Unlicense", "https://github.com/yt-dlp/yt-dlp", None),
    ("ffmpeg", ["ffmpeg.exe", "ffprobe.exe"], "GPL-3.0-or-later", "https://github.com/BtbN/FFmpeg-Builds", None),
    ("deno", ["deno.exe"], "MIT", "https://github.com/denoland/deno", None),
]
RUNTIME = [("python", "3.12", "PSF-2.0", "https://www.python.org"), ("pyinstaller", None, "GPL-2.0-only WITH Bootloader-exception", "https://github.com/pyinstaller/pyinstaller")]


def main(out, engdir=None):
    d = pathlib.Path(engdir) if engdir else None
    vers = json.loads((d / "engines-sources.json").read_text()).get("versions", {}) if d and (d / "engines-sources.json").exists() else {}
    comps = [{"type": "application", "bom-ref": "samory", "name": "samory", "version": __version__, "licenses": [{"license": {"id": "Apache-2.0"}}], "supplier": {"name": "Hermann Kamté"}}]
    for name, files, lic, url, v in ENGINES:
        c = {"type": "application", "bom-ref": name, "name": name, "version": (vers.get(name) or v or "résolue à la fabrication"), "licenses": [{"license": {"id": lic} if re.match(r"^[A-Za-z0-9.\-]+$", lic) else {"expression": lic}}],
             "externalReferences": [{"type": "vcs", "url": url}], "hashes": []}
        for f in files:
            if d and (d / f).exists(): c["hashes"].append({"alg": "SHA-256", "content": hashlib.sha256((d / f).read_bytes()).hexdigest()})
        if not c["hashes"]: del c["hashes"]
        comps.append(c)
    for name, v, lic, url in RUNTIME:
        comps.append({"type": "library", "bom-ref": name, "name": name, "version": v or "version de construction", "licenses": [{"expression": lic} if " " in lic else {"license": {"id": lic}}], "externalReferences": [{"type": "website", "url": url}]})
    bom = {"bomFormat": "CycloneDX", "specVersion": "1.5", "serialNumber": "urn:uuid:" + str(uuid.uuid4()), "version": 1,
           "metadata": {"component": comps[0], "tools": [{"name": "packaging/make_sbom.py"}]}, "components": comps[1:],
           "dependencies": [{"ref": "samory", "dependsOn": [c["bom-ref"] for c in comps[1:]]}]}
    pathlib.Path(out).write_text(json.dumps(bom, indent=2, ensure_ascii=False), encoding="utf-8"); print("SBOM ->", out, len(comps), "composants")


if __name__ == "__main__": main(*sys.argv[1:3])
