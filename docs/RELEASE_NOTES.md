# SAMORY v4.0.1-rc.2 (version candidate — non validée)

Installez `SAMORY-Setup-x64.exe` (sans droits administrateur, sans Python, sans terminal) : aria2, yt-dlp et FFmpeg sont inclus. Raccourcis bureau et menu Démarrer créés ; double-clic sur SAMORY puis collez une URL.
`SAMORY-Portable-x64.zip` : dézippez et lancez `Samory.exe` (données dans `data/`).
Extensions Chromium/Firefox : zips fournis ; l'application guide leur activation (geste humain exigé par les navigateurs). Vérifiez les fichiers avec `SHA256SUMS.txt`.
Migration automatique depuis la v3 (fichiers d'origine conservés). Limites connues : voir `docs/TESTING.md`.

## 4.0.1-rc.1 — interface HK (proposition D validée) et corrections de fond
- **Cause du blocage à 0 octet** : les URL de plateformes vidéo partaient vers aria2 (le module `yt_dlp` n'existe pas dans l'exe) et le mode Vidéo/Audio n'exigeait pas yt-dlp. Routage corrigé (table de plateformes + mode explicite), test de non-régression.
- **Nouvelle interface** : cockpit HKA compact (menu latéral rétractable et redimensionnable, bandeau de mesures réelles, barre d'outils, filtres par état et catégorie, colonnes et panneau de détail redimensionnables, tri, sélection multiple, menu contextuel, thèmes Clair/Sombre/Auto, adaptation 800 px → 4K). Affichée dans une fenêtre d'application Edge/Chrome (déjà présent sous Windows), sans dépendance ajoutée.
- Qualité, résolution et format des médias (analyse des résolutions réellement proposées, rien n'est téléchargé pour cela).
- aria2 : noms de fichiers Unicode décodés (plus de `%C3%A9`).
- Plateformes qui exigent une session (« Sign in to confirm you're not a bot ») : option explicite et locale « cookies du navigateur ».
- Garde-fou de publication : aucune release automatique sans fichier `RELEASE_APPROVED`.

## 4.0.1 — corrections (recette négative de la 4.0.0)
- yt-dlp : Unicode de bout en bout (UTF-8 forcé, noms de fichiers non ASCII corrects même avec un code page Windows), phases visibles (analyse → connexion → téléchargement → fusion → erreur), détection de blocage (erreur explicite après 120 s sans activité), causes d'échec traduites, runtime JavaScript deno embarqué (requis par YouTube et autres plateformes).
- Versions des moteurs affichées (aria2, yt-dlp, FFmpeg).
- Refonte graphique : propositions dans `docs/proposals/`, en attente de validation.


## Ajouts de la 4.0.1-rc.1
- Icône SAMORY (favicon PNG/ICO) pour la fenêtre d'application.
- Jeton jamais en ligne de commande : ticket à usage unique (30 s) échangé par l'interface ; service lié à 127.0.0.1 uniquement ; interface 100 % locale (testée avec le réseau coupé).
- Moteurs → **Diagnostic** (versions, derniers téléchargements, journal, `yt-dlp -v -F` optionnel ; secrets masqués).
- Moteurs → **Mises à jour** : manifeste par composant, seuls les moteurs modifiés sont téléchargés (SHA-256 de l'archive puis de chaque fichier) ; archive `SAMORY-App-x64.zip` (sans moteurs). L'application des fichiers de l'application après redémarrage n'est **pas** prouvée sur Windows.
- Pré-version : une version `-rc` est publiée en *pre-release* ; une version finale exige toujours `RELEASE_APPROVED`.

## Connexion des plateformes (« confirmez que vous n'êtes pas un robot »)
- L'erreur est détectée et affichée en français (jamais le message anglais brut) ; l'icône/le message de la ligne ouvre une fenêtre de consentement : navigateur, profil (détectés localement), mémorisation facultative, « Autoriser et relancer ».
- Les cookies sont lus par yt-dlp en local, uniquement avec ce consentement ; SAMORY n'en copie, n'en transmet et n'en journalise aucun ; aucun fichier de cookies à manipuler ; la valeur navigateur[:profil] est validée (liste blanche).
- Limite connue : Chrome/Edge récents peuvent protéger leurs cookies (chiffrement lié à l'application) ou verrouiller la base si le navigateur est ouvert ; l'erreur est alors expliquée (« fermez-le ou choisissez Firefox »). Firefox est le plus fiable. La lecture d'une vraie session connectée n'est pas testable en CI : à valider sur RAIDER/HKA.
