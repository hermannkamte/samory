# Migration depuis la v3

Au premier lancement, `config.migrate_from_v3()` copie (sans jamais modifier) `~/yt-dlp-config.json` (dossier, langue, thème, concurrence), `~/yt-dlp-history.json` → `history.json`, `~/yt-dlp-queue.json` → `v3-queue.json` (archive). Idempotent, testé (`test_migration_v3`). L'ancienne extension et l'hôte `com.hka.ytdlp` restent dans `legacy/` ; la nouvelle utilise `com.hka.samory` : les deux peuvent coexister. Retour arrière : tag `v3.0.0-legacy`.
