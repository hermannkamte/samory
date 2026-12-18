# Matrice de compatibilité « BlackHole Download Manager »

**Identification.** Aucune fiche fiable (éditeur, version, fonctions, extension, protocole) n'a pu être retrouvée par recherche web
depuis l'environnement de développement. **Le produit n'est donc pas identifié : aucune compatibilité de format ou de protocole propre
à BlackHole n'est revendiquée**, et aucun code propriétaire n'a été consulté ni copié.
À confirmer par HK : éditeur, version, lien de téléchargement (ou installeur) — l'analyse de son extension peut alors être faite.

La matrice ci-dessous porte donc sur le **jeu de fonctions standard d'un gestionnaire de téléchargement de classe IDM/FDM**
(à confirmer contre BlackHole). Les états « OK » renvoient à un test automatisé réel (`docs/TESTING.md`).

| Fonction attendue | SAMORY v3 (avant) | Manquant | Solution retenue v4 | État | Preuve |
|---|---|---|---|---|---|
| HTTP/HTTPS multi-segments, reprise | non (yt-dlp seul) | oui | aria2 JSON-RPC (loopback, secret aléatoire) | OK | `test_core` multi-segment + reprise |
| FTP / FTPS | non | oui | aria2 | OK (FTP) | `test_engines::ftp` ; FTPS/SFTP non testés |
| SFTP | non | oui | aria2 | **non testé** | — |
| BitTorrent / magnet / Metalink | non | oui | aria2 | OK | torrent+web-seed, magnet local, metalink sha-256 |
| HLS (M3U8) / DASH (MPD) | partiel (yt-dlp) | — | yt-dlp + FFmpeg | OK | HLS et DASH reconstruits, h264 vérifié (ffprobe) |
| Plateformes médias | oui (yt-dlp) | — | yt-dlp | **non testé** (réseau bloqué) | — |
| Liens cloud (Drive, Dropbox, GitHub, OneDrive) | non | oui | adaptateurs `sources.py` | route testée, **téléchargement réel non testé** | `test_core::router` |
| Nouvelles sources sans toucher au noyau | non | oui | plugins `<HOME>/plugins/*.py` | OK | `test_plugin_adapter` |
| File, priorité, concurrence | partiel | — | Manager | OK | `test_core` |
| Planification | non | oui | `start_at` | OK | `test_schedule` |
| Limite de débit | non | oui | aria2 `max-overall-download-limit` | OK (≈300 Ko/s mesuré) | `test_core` |
| Proxy, authentification, en-têtes/cookies/referer | non | oui | options aria2, secrets non persistés | OK | `test_core`, `test_engines::proxy`, E2E cookie |
| Vérification d'intégrité | non | oui | checksum aria2 | OK | `test_core` |
| Anti-doublons | non | oui | clé URL + historique + fichier présent | OK | `test_core` |
| Plafonds jour/mois, mode économie | non | oui | `usage.py` (octets réels) | OK | `test_core::caps` |
| Interception navigateur | oui (basique) | — | extension + hôte natif | OK Chromium (E2E) ; **Firefox non testé** | `test_extension_e2e` |
| Détection de flux médias | non | oui | `webRequest` (opt-in) | OK Chromium | E2E |
| Menu contextuel, multi-sélection, désactivation par site | partiel | — | extension | OK Chromium | E2E |
| Contournement DRM | — | **hors périmètre** | non implémenté (volontaire) | — | — |
