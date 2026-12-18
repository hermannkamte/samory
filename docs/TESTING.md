# Tests

Environnement : Linux, Python 3.12, aria2 1.37.0, yt-dlp 2026.12, FFmpeg, Chromium (Playwright/xvfb). Résultat du dernier passage : **29 passed** (≈ 3 min 30).

```bash
pip install pytest pillow pyftpdlib yt-dlp   # + aria2, ffmpeg, python3-tk, xvfb, node+playwright (E2E extension)
python extension/build.py
python -m pytest -q
```

| Fichier | Couvre (réellement exécuté) |
|---|---|
| `test_core.py` (12) | validation d'entrées ; multi-segments + SHA-256 ; checksum erroné ; anti-doublons sans re-transfert ; pause/reprise/annulation ; reprise après redémarrage ; 5 téléchargements en parallèle (limite 2) ; priorité ; limite de débit (≈300 Ko/s mesuré) ; plafonds (blocage estimé / pause / reprise) ; secrets non persistés ; décisions du routeur |
| `test_engines.py` (7) | HLS (yt-dlp + FFmpeg) ; pause/reprise yt-dlp ; FTP authentifié ; proxy réellement utilisé ; Metalink ; torrent + web-seed ; magnet pair-à-pair local |
| `test_security_surface.py` (8) | API : jeton, Host, Origin, schémas refusés ; protocole hôte natif ; migration v3 (fichiers d'origine intacts) ; installation/désinstallation du manifeste ; refus aria2 si SHA-256 inattendu ; plugin d'adaptateur ; planification ; DASH |
| `test_extension_e2e.py` (1) | Chromium réel + extension réelle + hôte natif + service + aria2 : interception, détection média, envoi multiple, désactivation par site, cookie opt-in |
| `test_ui.py` (1) | GUI réelle sous Xvfb : 7 vues × clair/sombre, 3 tailles de fenêtre, filtres, pause file, pause/reprise d'un job, ajout, réglages, 6 langues, caps ; captures dans `docs/screenshots/` |

## Non validé (à ne pas considérer comme opérationnel)

- **Windows / macOS** : registre HKCU, lanceur `.cmd`, PyInstaller, Inno Setup, polices Segoe — non testés. Aucune machine HK n'était accessible : **pas de test « machines HK »**.
- **Firefox**, Vivaldi, Opera : manifeste généré mais non testé ; chemins Vivaldi/Opera non vérifiés. Flux de demande des permissions optionnelles de l'extension non automatisé.
- **SFTP**, FTPS ; plateformes réelles (YouTube…) et liens cloud réels : réseau de test restreint.
- **Network Governor** : seul le chemin fail-open (absent) est testé, pas contre un governor réel.
- Gros fichiers (> quelques centaines de Mo) et mesure détaillée CPU/RAM : non mesurés.
- Reprise aria2 : granularité de 1 Mio (une pièce en cours peut être re-téléchargée).
- BlackHole Download Manager non identifié (voir `BLACKHOLE_MATRIX.md`). HawkScan non exécuté (pas de clé).
