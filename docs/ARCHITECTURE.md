# Architecture

```
Navigateur ─ extension (MV3) ─ native messaging (com.hka.samory) ─┐
Interface web (HKA)  ─────────────────────── API HTTP locale (127.0.0.1) ──┼─► Service ─► Manager ─► Router ─► aria2 (RPC loopback)
CLI  `samory add` ────────────────────────────────────────────────┘     │            │                └► yt-dlp (+FFmpeg)
                                                                        │            └► usage.py (octets réels) · netgov.py (fail-open)
                                                                        └► store.py (JSON atomique, 0600 pour les secrets)
```

- **Un seul service** par session (`service.json`, port + jeton aléatoires). GUI, hôte natif et CLI sont des clients ; si aucun service ne tourne, un service sans interface est lancé.
- **Router** (`sources.py`) : magnet/torrent/metalink/ftp/sftp → aria2 ; m3u8/mpd/ytdlp-extractor → yt-dlp ; fichier → aria2 ; sinon sonde HEAD/Range par MIME. Adaptateurs et plugins étendent sans toucher au noyau.
- **aria2** : processus enfant, port RPC et secret aléatoires, `--rpc-listen-all=false`, `--stop-with-process`, pas de fichier de session (il contiendrait les en-têtes d'authentification) ; la reprise s'appuie sur les `.aria2` et la ré-ajout de la même URL.
- **Données** : `%LOCALAPPDATA%\Samory` (ou `SAMORY_HOME` pour une installation portable). La v3 (`~/yt-dlp-*.json`) est copiée, jamais modifiée.
- **Retour arrière** : tag `v3.0.0-legacy`, code d'origine conservé dans `legacy/`.
- **Network Governor** : `netgov.py` utilise l'API `hkanet.Port("samory")` si présente (admission `bulk_download`, enregistrement des octets) ; absente/périmée → fonctionnement autonome. Aucune gouvernance n'est dupliquée. Enregistrement : `network/samory.registry.json` via la CLI du governor.
