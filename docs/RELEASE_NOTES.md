# SAMORY v4.0.1-rc.7 (pré-version pour la recette réelle — NON validée, NON finale)

## RC.7 — suppression des contraintes de téléchargement
- yt-dlp est lancé comme en exécution directe : **aucun cookie par défaut**. L'ancien réglage global « session navigateur » (RC.1–RC.6) est supprimé et purgé à la mise à jour ; les accords par tâche antérieurs sont annulés.
- Les cookies ne sont utilisés que sur demande explicite pour une tâche (navigateur choisi ou session de l'extension, facultative). Aucune obligation de fermer un navigateur ni d'installer l'extension.
- Le journal de chaque tâche contient la **commande exacte** lancée et la **sortie d'origine du moteur** (comparables à une exécution directe).
- Diagnostic : commande de référence sans cookies ni proxy, et proxy SAMORY affiché (un proxy configuré s'applique à yt-dlp et aria2).
- Non vérifié : YouTube réel (RAIDER).

## RC.6 — lien collé dans l'application : session transmise automatiquement
- Une tâche vidéo qui échoue faute de connexion (bot YouTube, 401/403) est signalée à l'extension par l'hôte natif ; si le site est autorisé, la session est envoyée et la tâche repart seule (un seul nouvel essai). Sinon la popup affiche « Session requise — Autoriser et relancer ».
- Les secrets d'une tâche (en-têtes, session) sont conservés après une erreur pour permettre la reprise ; retirés à la fin, l'annulation ou la suppression.
- Sessions : chiffrées (DPAPI), limitées au site, conservées 10 min au plus après un échec, balayées après un crash, révocables immédiatement ; envoi automatique seulement vers un site autorisé par vous ; une seule reprise.
- Versions : application et extension affichées, incompatibilités détectées, mise à jour coordonnée sans moteurs (voir `docs/VIDEO.md`).
- Vérifié en Chromium réel (refus 403 → événement hôte → API cookies → reprise → terminé). Non vérifié : YouTube, Windows, Firefox.

## RC.5 — vidéo sans fermer le navigateur
- Extension : bouton **« Télécharger cette vidéo »** (et menu contextuel). La session du site est transmise par l'API officielle `cookies` (autorisation par site), le navigateur reste ouvert. Voir `docs/VIDEO.md`.
- SAMORY écrit un fichier de cookies temporaire pour `yt-dlp --cookies`, supprimé en fin de processus ; le secret est retiré en fin de tâche.
- Nom des téléchargements : titre de la page (puis titre réel de yt-dlp) au lieu de « watch ».
- Messages d'erreur : renvoient à cette méthode (plus de « fermez le navigateur »).
- Limites : la cause exacte de l'échec YouTube sur RAIDER reste à confirmer ; test réel Linux/Chromium avec un site local, pas avec YouTube.

## RC.4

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

## RC.3 — identité HKA et conformité
- Symbole HKA officiel (vectorisé d'après le fichier fourni, bordure parasite supprimée, fidélité mesurée IoU 0,998) : SVG noir/blanc/transparent, PNG 16–512, ICO multi-tailles (`assets/brand/`) ; favicon, fenêtre/barre des tâches, raccourcis, installateur, extensions. Le « SA » provisoire est remplacé ; le design D est inchangé.
- Documents : LICENSE (Apache-2.0, incohérence MIT corrigée), NOTICE, THIRD_PARTY_LICENSES (textes complets + offre de code source), PRIVACY, TERMS_OF_USE, SECURITY, COMPLIANCE (audit), SBOM CycloneDX (empreintes réelles à la fabrication). Installés dans `legal/`.
- Réglages → **À propos et licences**.
- Corrections techniques : mises à jour limitées à GitHub/HTTPS, échappement PowerShell, `--no-allow-unplayable-formats`, redaction étendue, Firefox `data_collection_permissions`, icônes d'extension 16/32/48/128, valeur navigateur:profil conservée en Réglages.
- **Non levé** : disponibilité de la marque SAMORY, validation juridique, signature du code (voir COMPLIANCE.md).


## RC.4 — (non publiée) causes précises des échecs de session et protection du mot de passe proxy
- Comparaison RC.1→RC.3 : la ligne de commande yt-dlp n'a pas régressé (seuls changements : `--no-allow-unplayable-formats`, déjà le défaut de yt-dlp, et `--cookies-from-browser` sur consentement). L'échec vidéo vient donc de la lecture de la session du navigateur, pas d'un correctif ultérieur.
- Cause probable sous Windows (à confirmer par le diagnostic réel de RAIDER) : yt-dlp écrit « Failed to decrypt with DPAPI » (cookies chiffrés par Chrome/Edge récents) sans le mot « cookie » ; l'ancien filtre ne le reconnaissait pas. Messages désormais distincts : navigateur verrouillé / cookies protégés par le navigateur (non contourné) / profil introuvable.
- Le diagnostic (`/api/diagnostic`) teste la session choisie (`--cookies-from-browser`) pour afficher l'erreur réelle de yt-dlp.
- Mot de passe proxy protégé par DPAPI sous Windows (ancien clair relu puis protégé à l'enregistrement).

## RC.4 (suite) — extensions : vrai gestionnaire de téléchargements (non publiée)
- Cause des prises en charge intempestives (audit du code) : l'extension détournait **tout** téléchargement créé par le navigateur, sans confirmation, sans liste de types (« tout » par défaut), sans tenir compte des téléchargements lancés par un site ou une autre extension, et le filtre de taille ne s'appliquait pas (taille inconnue à la création). Aucun chemin du code ne télécharge les ressources d'affichage (images, scripts…) ; la détection (optionnelle) ne fait que compter.
- Maintenant : types usuels par défaut (modifiable), exclusions par site/type/MIME, fenêtre de confirmation (Samory / navigateur / annuler), mode « envoyer directement », interrupteur immédiat (menu de l'icône, pastille OFF), détection des doublons (file + historique), téléchargement mis en pause pendant la décision (jamais deux copies), détection de flux limitée aux requêtes média/XHR.
- Compatibilité Firefox : appels « promesse » (le rappel `chrome.*` est refusé par `browser.*`), erreur de déconnexion de l'hôte natif lue via `port.error`.
- Permissions inchangées (nativeMessaging, downloads, contextMenus, storage, activeTab, scripting ; webRequest, cookies et hôtes en option, accordés par l'utilisateur).

## RC.4 (final) — cohérence, robustesse, chaîne de publication
- **Comportement** : interception avec confirmation par défaut ; *fermer* la fenêtre rend la main au navigateur (seul « Annuler » abandonne) ; SAMORY indisponible → aucune fenêtre, le navigateur télécharge normalement (en mode direct, le téléchargement n'est annulé qu'après acceptation par SAMORY) ; détection des flux désactivée par défaut (permission optionnelle).
- **Permissions** : revues, inchangées et minimales (nativeMessaging, downloads, contextMenus, storage, activeTab, scripting ; webRequest, cookies et hôtes en option, jamais accordés d'office).
- **Design** : l'extension reprend les jetons du design D (générés depuis `samory/web/app.css`), le logo HKA, les boutons/pastilles/onglets de l'application, thèmes Clair/Sombre/Auto, FR/EN. Captures : `docs/screenshots/ext-*.png`.
- **Tests** : sondages d'attente au lieu de délais fixes (les conditions restent strictes) ; recette Chromium réelle étendue (redémarrage, menu, SAMORY indisponible).
- **CI/publication séparées** : `ci.yml` (Linux) et `build-windows.yml` (CI Windows, ne publie jamais) ; `release.yml` manuel/balise, ne remplace jamais une release existante.
- **Mise à jour légère** : `SAMORY-App-x64.zip` = application + extensions, sans moteurs (les moteurs inchangés ne sont pas retéléchargés).
