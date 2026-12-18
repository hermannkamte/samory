# SAMORY v4.1.0

Installez `SAMORY-Setup-x64.exe` (sans droits administrateur, sans Python, sans terminal) : aria2, yt-dlp et FFmpeg sont inclus. Raccourcis bureau et menu Démarrer créés ; double-clic sur SAMORY puis collez une URL.
`SAMORY-Portable-x64.zip` : dézippez et lancez `Samory.exe` (données dans `data/`).
Extensions Chromium/Firefox : zips fournis ; l'application guide leur activation (geste humain exigé par les navigateurs). Vérifiez les fichiers avec `SHA256SUMS.txt`.
Migration automatique depuis la v3 (fichiers d'origine conservés). Limites connues : voir `docs/TESTING.md`.

## 4.1.0 — interface HK (proposition D validée) et corrections de fond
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
