# Téléchargement vidéo — architecture et limites

## Cause du blocage
Chrome/Edge récents chiffrent leurs cookies pour les autres applications (chiffrement lié à l'application, DPAPI) ; un navigateur ouvert verrouille en plus sa base. yt-dlp (`--cookies-from-browser`) ne peut donc pas les lire : il faut fermer le navigateur, et même fermé, Chrome/Edge peuvent refuser. Ce n'est pas contourné.

## Principe (RC.7)
SAMORY lance yt-dlp comme vous le feriez à la main : `--ignore-config --no-playlist`, runtime JavaScript (deno), formats `bv*+ba/b`, **sans cookies**. Les cookies ne sont qu'une option explicite par tâche. Pour comparer : journal de la tâche → ligne « Commande : … » ; Diagnostic → « Commande de référence » (`--no-cookies --no-cookies-from-browser --simulate`). Un **proxy** configuré dans SAMORY s'applique à yt-dlp : s'il est refusé par la plateforme, le retirer (Réglages › Réseau).

## Solution retenue (si la plateforme exige une connexion) (autorisée, navigateur ouvert)
1. L'utilisateur est connecté dans son navigateur, ouvre la page, clique sur l'extension → **« Télécharger cette vidéo »** (ou menu contextuel).
2. L'extension demande, une fois par site, la permission optionnelle `cookies` ; si elle est accordée, elle lit **les cookies de ce site** avec l'API officielle `cookies.getAll` et les passe à SAMORY par la messagerie native, avec l'URL et le titre de la page.
3. SAMORY valide (domaine = site visé, ≤ 400 cookies), garde la session dans `secrets.json` (droits privés), écrit un fichier Netscape **temporaire** pour `yt-dlp --cookies`, le supprime à la fin du processus et retire le secret en fin de tâche.
4. Sans autorisation : téléchargement sans session (échoue proprement si le site exige une connexion, avec le message qui renvoie à cette méthode).
Aucune lecture de la base du navigateur, aucun contournement de protection ni de DRM (`--no-allow-unplayable-formats`).

## Lien collé dans l'application (RC.6)
Même route que l'extension (`Manager.add`, mêmes clés anti-doublon). Si le site exige une connexion (contrôle anti-robot, 401/403), l'hôte natif prévient l'extension :
- site **déjà autorisé** (permission `cookies` + liste `sessionSites`, posées par votre clic) → session envoyée, tâche relancée **une seule fois** ;
- sinon → popup : « Session requise — Autoriser et relancer » (un clic, une fois par site) ;
- échec malgré la session → message explicite, session effacée, **aucun nouvel essai automatique**.

## Données de session
- Limitées au site de la tâche (le domaine des cookies est contrôlé côté application) ; jamais envoyées automatiquement à un site non autorisé.
- Stockées chiffrées pour le compte Windows (DPAPI) dans `secrets.json` (droits privés) ; fichier de cookies temporaire dans `data/ck/`, supprimé dès la fin de yt-dlp.
- Durées : session en attente ≤ 30 min ; après un échec, en-têtes/identifiants ≤ 10 min, session déjà essayée effacée aussitôt ; fin/annulation/suppression : effacées.
- Après un arrêt brutal : balayage au démarrage (fichiers `ck/`, secrets orphelins ou périmés) puis toutes les ~30 s.
- **Révocation immédiate** : popup › Réglages › « Révoquer » (efface tout, retire la permission `cookies`) ou application › Extension › « Révoquer toutes les sessions transmises ».

## Versions et mise à jour coordonnée
La popup affiche « Application x · Extension y » et signale : application trop ancienne, extension trop ancienne (protocole), ou versions différentes. L'application › Extension affiche la version d'extension connectée et celle fournie. La mise à jour légère de l'application (`SAMORY-App-x64.zip`) remplace aussi les dossiers `extension/chromium` et `extension/firefox` : il suffit ensuite de **recharger** l'extension (⟳ sur la page des extensions). Moteurs inchangés : jamais retéléchargés.

## Références (connaissances publiques, non revérifiées dans cette session)
- IDM, Free Download Manager, JDownloader : une extension de navigateur transmet URL, référent et cookies à l'application ; l'application ne lit pas elle-même le profil du navigateur.
- Video DownloadHelper : extension de détection + application native compagnon (messagerie native) pour le traitement.
- yt-dlp : `--cookies FICHIER` (officiel) ; `--cookies-from-browser` limité par le chiffrement des navigateurs récents.
SAMORY suit le même schéma, sans copier leur code.

## Limites incontournables
- Le site peut exiger autre chose que des cookies (jeton PO de YouTube, vérification supplémentaire) : yt-dlp l'indique, SAMORY ne le contourne pas.
- Contenus DRM, abonnements non couverts par votre compte : non pris en charge.
- Firefox avec isolation du premier niveau de cookies, conteneurs : non testé.
