# Sécurité

- **Local seulement** : aucune télémétrie, aucun cloud. API sur 127.0.0.1, jeton Bearer aléatoire, contrôle `Host`, rejet de toute requête portant un `Origin` (anti-CSRF / rebinding) — testé (`test_service_auth`).
- **RPC aria2** non exposé : loopback, secret aléatoire par session, arrêt avec le processus parent.
- **Entrées** : schémas http/https/ftp/ftps/sftp/magnet uniquement ; refus des URL commençant par `-`, caractères de contrôle, > 8192 octets ; noms de fichier assainis (traversée, noms réservés Windows) ; destination confinée au dossier configuré ; aucun shell (`Popen` liste) ; yt-dlp sans `--exec`, URL après `--`.
- **Secrets** : en-têtes/cookies/identifiants dans `secrets.json` (0600), supprimés à la fin du job, jamais dans `queue.json` ni les journaux (`redact`). Cookies navigateur : opt-in par site, envoyés pour une seule URL.
- **Hôte natif** : liste blanche de commandes, taille de message bornée, `allowed_origins` = ID précis de l'extension (jamais `*`).
- **Dépendances** : `aria2c.exe` téléchargé uniquement après vérification de deux SHA-256 (archive + exécutable, identique à l'empreinte épinglée dans HKA Core) — le refus est testé.
- **Extension** : permissions minimales ; `webRequest`, `cookies` et hôtes `<all_urls>` sont optionnels (demandés à l'activation).
- **Limite** : l'analyse HawkScan n'a pas pu être exécutée (pas de clé `HAWK_API_KEY`) ; aucun audit externe n'a été réalisé.
