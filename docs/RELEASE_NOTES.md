# SAMORY v4.0.1

Installez `SAMORY-Setup-x64.exe` (sans droits administrateur, sans Python, sans terminal) : aria2, yt-dlp et FFmpeg sont inclus. Raccourcis bureau et menu Démarrer créés ; double-clic sur SAMORY puis collez une URL.
`SAMORY-Portable-x64.zip` : dézippez et lancez `Samory.exe` (données dans `data/`).
Extensions Chromium/Firefox : zips fournis ; l'application guide leur activation (geste humain exigé par les navigateurs). Vérifiez les fichiers avec `SHA256SUMS.txt`.
Migration automatique depuis la v3 (fichiers d'origine conservés). Limites connues : voir `docs/TESTING.md`.

## 4.0.1 — corrections (recette négative de la 4.0.0)
- yt-dlp : Unicode de bout en bout (UTF-8 forcé, noms de fichiers non ASCII corrects même avec un code page Windows), phases visibles (analyse → connexion → téléchargement → fusion → erreur), détection de blocage (erreur explicite après 120 s sans activité), causes d'échec traduites, runtime JavaScript deno embarqué (requis par YouTube et autres plateformes).
- Versions des moteurs affichées (aria2, yt-dlp, FFmpeg).
- Refonte graphique : propositions dans `docs/proposals/`, en attente de validation.
