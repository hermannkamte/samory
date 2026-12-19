# Sécurité

## Signaler une vulnérabilité
Utilisez **Security → Report a vulnerability** (signalement privé GitHub) sur https://github.com/hermannkamte/samory/security/advisories/new. Ne publiez pas de détail exploitable dans une issue publique. Accusé de réception visé sous 7 jours. Les demandes de code source des composants GPL (voir THIRD_PARTY_LICENSES) peuvent être faites par une issue du dépôt.

## Versions prises en charge
Seule la dernière version stable (et la version candidate en cours) reçoit des correctifs.

## Modèle de sécurité
- **Local seulement** : aucune télémétrie, aucun cloud. Service HTTP lié à `127.0.0.1` (port aléatoire), jeton Bearer aléatoire (≥ 40 caractères), contrôle `Host` et `Origin` (même origine uniquement). Le jeton ne passe jamais sur la ligne de commande : un billet à usage unique (30 s) est échangé par l'interface.
- **RPC aria2** : loopback, secret aléatoire par session, arrêt avec le processus parent.
- **Entrées** : schémas http/https/ftp/ftps/sftp/magnet uniquement ; URL commençant par `-` ou contenant des caractères de contrôle refusées ; noms de fichier assainis ; destination confinée au dossier configuré ; aucun shell ; yt-dlp sans `--exec`, URL après `--`, `--ignore-config`.
- **Secrets** : en-têtes/identifiants d'un téléchargement dans `secrets.json` (0600), supprimés à la fin du job ; jamais dans `queue.json` ni les journaux (`redact`). Mot de passe de proxy (si saisi) : `config.json` du profil utilisateur, en clair, lisible par le seul compte Windows (limite connue, voir COMPLIANCE.md).
- **Cookies / session de navigateur** : lus par yt-dlp, en local, uniquement après consentement explicite par téléchargement ; SAMORY n'en copie, n'en stocke et n'en journalise aucun ; valeur navigateur[:profil] validée par liste blanche.
- **Hôte natif** : liste blanche de commandes, taille de message bornée, `allowed_origins` = identifiant précis de l'extension.
- **Moteurs** : aria2 vérifié par deux SHA-256 épinglés ; yt-dlp, FFmpeg et Deno vérifiés par les sommes publiées par leurs éditeurs à la fabrication ; l'installateur embarque les moteurs.
- **Mises à jour** (manuelles, jamais automatiques) : HTTPS vers GitHub uniquement ; manifeste par composant ; SHA-256 de l'archive puis de chaque fichier avant toute écriture ; archive refusée au moindre écart ; aucun chemin d'archive utilisé.
- **Extension** : permissions minimales ; `webRequest`, `cookies` et hôtes `<all_urls>` sont optionnels, demandés à l'activation ; aucun code distant ; Firefox : `data_collection_permissions: none`.
- **DRM** : aucun contournement ; yt-dlp est lancé avec `--no-allow-unplayable-formats`.

## Limites connues
- Installateur et exécutables **non signés** (Authenticode) : Windows SmartScreen peut avertir. Le manifeste de mise à jour n'est pas signé séparément : il est protégé par HTTPS et par le compte GitHub du dépôt (la compromission de ce compte compromettrait aussi les sommes).
- Analyse dynamique HawkScan non exécutée (clé API absente) ; aucun audit externe.
