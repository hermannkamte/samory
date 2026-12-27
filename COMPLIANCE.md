# Audit de conformité — SAMORY 4.0.1 (version candidate)

> **Nature de ce document.** Audit technique et documentaire réalisé sur le dépôt et sur les binaires distribués, avec des recherches publiques limitées. **Ce n'est pas un avis juridique.** Les points marqués « À valider par un conseil » (propriété intellectuelle OAPI, droit applicable, distribution commerciale) exigent un professionnel du droit au Cameroun / dans l'espace OAPI. Date : 19/12/2026.

## Synthèse

| # | Sujet | Constat | Statut |
|---|-------|---------|--------|
| 1 | Licence de SAMORY | `LICENSE` = Apache-2.0 ; `pyproject.toml` annonçait MIT (incohérence) | **Corrigé** (Apache-2.0 partout) |
| 2 | Licences des composants | Texte des licences absent de la distribution | **Corrigé** : `THIRD_PARTY_LICENSES`, `NOTICE`, `SBOM.cdx.json`, dossier `legal/` installé |
| 3 | Redistribution GPL (aria2, FFmpeg) | Binaires GPL distribués sans offre de code source ni texte de licence | **Corrigé** : offre écrite + versions/empreintes exactes enregistrées à chaque fabrication (SBOM) |
| 4 | Marques / identité | Symbole HKA et nom SAMORY couverts par la licence ouverte par défaut | **Corrigé** : exclusion explicite dans `NOTICE` (Apache-2.0 art. 6) |
| 5 | DRM / contrôle d'accès | Aucun contournement ; yt-dlp refuse les formats protégés | **Conforme** + durci (`--no-allow-unplayable-formats`, testé) |
| 6 | Cookies / sessions | Opt-in par téléchargement, local, non journalisé, valeur validée | **Conforme** (testé) |
| 7 | Mises à jour | HTTPS/GitHub seul, SHA-256 par composant ; commande PowerShell construite sans échappement | **Corrigé** (liste blanche d'hôtes, échappement ; testé). Non signées : voir limites |
| 8 | Extensions / politiques des navigateurs | Permissions minimales, hôtes optionnels, aucun code distant ; Firefox sans `data_collection_permissions` | **Corrigé** (`required: ["none"]`) ; icônes 16/32/48/128 |
| 9 | Données personnelles | Aucune collecte par l'éditeur | **Conforme** ; `PRIVACY.md` |
| 10 | Disponibilité du nom SAMORY | Non vérifiable ici | **Non vérifié — À valider par un conseil** (bloquant pour une diffusion publique/commerciale) |
| 11 | Signature du code | Installateur/exécutables non signés | **Limite connue** (SmartScreen) — recommandé avant diffusion large |

## 1. Licence de SAMORY
Apache-2.0, © 2026 Hermann Kamté. Compatible avec l'usage de programmes GPL/LGPL **distincts** (processus séparés lancés par `subprocess`, pas de liaison : « simple agrégation », GPL-2 §2 / GPL-3 §5). Aucune bibliothèque Python tierce n'est requise à l'exécution (voir `SBOM.cdx.json`). Le dossier `legacy/` (v3) est conservé pour la migration et relève de la même licence.

## 2. Composants distribués et obligations de redistribution
| Composant | Licence | Obligation | Mesure |
|---|---|---|---|
| aria2 1.37.0 | GPL-2.0-or-later (+ exception OpenSSL) | texte de licence + code source (offre écrite possible) | texte dans `THIRD_PARTY_LICENSES` ; source publique, étiquette `release-1.37.0` ; offre écrite |
| FFmpeg / ffprobe (BtbN, variante « gpl ») | GPL-3.0-or-later (contient des bibliothèques GPL, LGPL, BSD) | idem ; indiquer la version exacte | texte GPLv3 + LGPLv2.1 ; commit exact lu sur `ffmpeg -version` à la fabrication et inscrit au SBOM ; offre écrite |
| yt-dlp | Unlicense | aucune ; l'exécutable embarque des bibliothèques sous licences libres | renvoi vers son `THIRD_PARTY_LICENSES.txt` |
| Deno | MIT | conserver l'avis de copyright | texte MIT |
| Python 3.12 / PyInstaller | PSF / GPL-2.0 + exception bootloader | avis de licence | textes inclus |

*Brevets et codecs* : la variante GPL de FFmpeg contient des encodeurs (H.264/H.265) soumis à brevets dans certains pays ; SAMORY n'encode pas en H.264/H.265 (copie de flux, fusion, extraction audio). **À valider** avant une distribution commerciale ; la variante LGPL de FFmpeg est une alternative à étudier (nécessite de re-tester mp3/HLS sur Windows).

## 3. Droits d'auteur, conditions des plateformes
SAMORY est un outil générique : il n'héberge, n'indexe ni ne redistribue aucun contenu. Les `TERMS_OF_USE.md` rappellent que l'utilisateur répond du droit d'auteur, des conditions des sites (plusieurs plateformes, dont YouTube, interdisent le téléchargement hors de leurs fonctions officielles — risque de sanction du compte) et des lois locales. Les exceptions éventuelles (copie privée, etc.) dépendent du pays : **À valider par un conseil**. L'interface rappelle cet usage (Réglages → À propos et licences).

## 4. DRM et restrictions d'accès
Aucun code de contournement de mesure technique de protection ; formats DRM refusés par yt-dlp et explicités à l'utilisateur ; `--no-allow-unplayable-formats` imposé ; pas d'option d'arguments libres vers yt-dlp. L'accès authentifié (cookies) n'utilise que la session de l'utilisateur, avec son consentement. Aucune extraction de cookies hors du navigateur de l'utilisateur, aucun fichier de cookies manipulé.

## 5. Extensions et politiques des navigateurs
Manifest V3, finalité unique (envoyer un téléchargement à l'application locale), permissions minimales, `webRequest`/`cookies`/hôtes en permissions **optionnelles**, aucun code distant, pas de collecte (Firefox : `data_collection_permissions.required = ["none"]`). `PRIVACY.md` sert de politique publiée. **Non publiées sur les boutiques** (installation guidée) : une soumission Chrome Web Store / Edge Add-ons / AMO exigerait justification des permissions et URL de la politique.

## 6. Confidentialité (cookies, sessions, journaux)
Voir `PRIVACY.md`. Contrôles : `redact` (cookies, jetons, mots de passe, clés d'API, signatures dans journaux et diagnostic) ; aucune donnée envoyée à l'éditeur ; la seule requête non demandée par l'utilisateur est la recherche de mise à jour, déclenchée manuellement. Limite : le mot de passe de proxy, s'il est saisi, est stocké en clair dans le profil utilisateur (lisible par ce compte seulement) — non bloquant, protection DPAPI envisageable.

## 7. Réglementation (à valider)
- **Cameroun** : loi n° 2024/017 du 23/12/2024 relative à la protection des données à caractère personnel (autorité : APDP ; application à compter du 23/06/2026 d'après la presse spécialisée — à vérifier) ; loi n° 2010/012 du 21/12/2010 sur la cybersécurité et la cybercriminalité (accès frauduleux, atteinte aux systèmes) ; loi n° 2000/011 du 19/12/2000 sur le droit d'auteur et les droits voisins. L'éditeur ne traite aucune donnée personnelle (tout est local) ; si une collecte était ajoutée un jour, déclaration/autorisation APDP requises.
- **Espace OAPI** (Accord de Bangui révisé) : droit d'auteur (annexe VII) et marques (annexe III).
- **Autres marchés** : RGPD (UE) — pas de traitement par l'éditeur ; DMCA §1201 (États-Unis) et art. 6 de la directive 2001/29/CE (UE) interdisent le contournement de DRM, que SAMORY ne fait pas.

## 8. Nom SAMORY — disponibilité et conflits
Une recherche web sommaire du 19/12/2026 n'a trouvé aucun gestionnaire de téléchargement du même nom ni de marque évidente dans ce domaine. **Ce n'est pas une recherche d'antériorités** : les bases OAPI, INPI, EUIPO, WIPO Global Brand Database et USPTO n'ont pas pu être interrogées. « Samory » est aussi un patronyme/nom historique répandu en Afrique de l'Ouest (usage descriptif ou de noms propres possible). **Action du titulaire** : recherche d'antériorités (classes 9 et 42) puis dépôt OAPI avant toute diffusion publique ou commerciale.

## 9. Sécurité des mises à jour et composants
Voir `SECURITY.md`. Corrigé dans cette version : hôtes de mise à jour restreints à GitHub en HTTPS ; échappement des littéraux PowerShell (apostrophes droites et typographiques) dans le script de redémarrage. Limites : exécutables non signés (Authenticode), manifeste de mise à jour protégé par HTTPS + compte GitHub uniquement (pas de signature séparée).

## Points à lever avant la version stable
**Bloquants pour une diffusion publique/commerciale (décision du titulaire, avec conseil)** : (a) recherche d'antériorités et dépôt de la marque ; (b) validation du cadre juridique des CGU et de la distribution (Cameroun/OAPI/autres marchés visés) ; (c) décision sur la signature du code.
**Non bloquants pour un usage personnel sur RAIDER / PC HKA** : points 3 (usage), 6 (proxy en clair), 11.
**Techniques, levés dans cette version** : points 1, 2, 3, 4, 5, 7, 8.
Rappel : la validation réelle sur RAIDER puis PC HKA et l'accord explicite de Hermann Kamté restent requis avant toute publication stable.
