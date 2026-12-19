# Politique de confidentialité — SAMORY

**Résumé : SAMORY ne collecte, ne transmet et ne vend aucune donnée personnelle. Tout reste sur votre ordinateur.**

## Ce que SAMORY enregistre, localement
Dans le dossier de données de votre profil (`%LOCALAPPDATA%\Samory`, ou le dossier `data` de la version portable) : réglages, file d'attente, historique (adresses, noms de fichiers, tailles, dates), journal technique. Les fichiers téléchargés vont dans le dossier que vous choisissez. Vous pouvez tout supprimer : Historique → Effacer, ou supprimer le dossier de données (la désinstallation le conserve par défaut, pour ne pas perdre vos données).

## Ce que SAMORY n'envoie jamais
Aucune télémétrie, aucune statistique d'usage, aucun rapport d'erreur automatique, aucun compte, aucune publicité, aucun traceur. Le texte de « Moteurs → Diagnostic » n'est jamais envoyé : vous le copiez vous-même ; les secrets y sont masqués.

## Connexions réseau effectuées
1. **Les adresses que vous demandez** (sites, serveurs, flux) : le site visé voit votre adresse IP, comme avec un navigateur. SAMORY et ses moteurs (aria2, yt-dlp) n'ajoutent aucun identifiant.
2. **Mise à jour** : seulement si vous cliquez sur « Rechercher des mises à jour » ; requête HTTPS vers GitHub (api.github.com, github.com), qui voit votre adresse IP selon sa propre politique. Aucun identifiant SAMORY n'est envoyé.
3. Rien d'autre. L'interface est locale (`127.0.0.1`) et fonctionne sans Internet.

## Cookies et sessions de navigateur
Uniquement si vous l'autorisez explicitement (fenêtre « Session du navigateur requise »), pour un téléchargement donné ou, si vous cochez la case, pour les suivants (modifiable dans Réglages). yt-dlp lit alors, sur votre ordinateur, les cookies du navigateur/profil choisi pour s'authentifier auprès du site que vous visez, comme votre navigateur le ferait. SAMORY ne copie, n'exporte, ne conserve et ne journalise aucun cookie ; ils ne sont envoyés qu'au site concerné par ce téléchargement. Vous pouvez retirer l'autorisation à tout moment (Réglages). Utilisez uniquement votre propre compte.

## Extension de navigateur
Elle transmet l'adresse (et, si vous l'avez autorisé, les en-têtes/cookies nécessaires) du téléchargement à l'application locale par la messagerie native du navigateur ; rien ne quitte l'ordinateur. Aucun code distant. Permissions optionnelles demandées uniquement à l'activation.

## Vos droits
Aucune donnée n'étant détenue par l'éditeur, il n'y a rien à lui demander : vous maîtrisez directement vos données sur votre ordinateur. Le cadre applicable comprend la loi camerounaise n° 2024/017 du 23 décembre 2024 relative à la protection des données à caractère personnel et, pour les utilisateurs concernés, le RGPD ; voir COMPLIANCE.md.

## Contact / modifications
Questions : issues du dépôt https://github.com/hermannkamte/samory. Toute modification de cette politique figure dans l'historique du dépôt et les notes de version.

## Extensions de navigateur
Permissions obligatoires : `nativeMessaging` (parler à l'application locale), `downloads` (voir/mettre en pause/annuler les téléchargements du navigateur), `contextMenus`, `storage` (vos réglages), `activeTab` et `scripting` (lister les liens de la page à votre demande). Le bouton « Télécharger cette vidéo » transmet à l'application locale, pour ce seul téléchargement, les cookies du site de la page (API `cookies`, autorisation demandée par site, refusable ; session chiffrée sur votre compte, limitée à ce site, effacée à la fin ou après 10 min en cas d'échec, révocable à tout moment, jamais journalisée). Optionnelles, accordées par vous : `webRequest` + accès aux sites (détection des flux, en-têtes seulement, rien n'est stocké ni envoyé hors de l'ordinateur) et `cookies` (par site, pour les liens authentifiés). L'extension ne fait aucune requête réseau elle-même.
