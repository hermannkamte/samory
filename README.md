# Samory

Gestionnaire de téléchargement universel local, au langage graphique HK. **Moteurs** : aria2 (HTTP/S, FTP, SFTP, BitTorrent, magnet, Metalink — multi-segments, reprise), yt-dlp + FFmpeg (HLS, DASH, plateformes média). Routage automatique, file/priorité/planification, plafonds jour/mois, mode économie, anti-doublons, extension navigateur (Chromium/Firefox, base commune), sans cloud ni télémétrie. Pas de contournement DRM.

![Téléchargements](docs/screenshots/light-dl.png)
![Réseau (sombre)](docs/screenshots/dark-net.png)

```bash
python -m samory gui
```

Documentation : [Architecture](docs/ARCHITECTURE.md) · [Sécurité](docs/SECURITY.md) · [Installation](docs/INSTALL.md) · [Tests et limites](docs/TESTING.md) · [Migration](docs/MIGRATION.md) · [Design](docs/DESIGN.md) · [Matrice BlackHole](docs/BLACKHOLE_MATRIX.md).
Version 4.0.0 — la v3 est conservée (`v3.0.0-legacy`, `legacy/`). Licence MIT.
