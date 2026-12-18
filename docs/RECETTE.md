# Recette v4.0.1-rc.1 — RAIDER puis PC HKA

**Statut : version candidate, NON validée.** Aucun test sur RAIDER ni sur le PC HKA n'a été exécuté par la CI ; seule la validation de Hermann Kamté la rend finale.

## Installation
1. Télécharger `SAMORY-Setup-x64.exe` depuis la pré-version `v4.0.1-rc.1` ; vérifier le SHA-256 avec `SHA256SUMS.txt`.
2. Double-cliquer ; lancer SAMORY depuis l'icône du Bureau. (Installation par utilisateur, aucune élévation.)

## Lien initialement bloqué (0 o, 0 o/s, 0 connexion)
1. Ajouter le lien tel quel, mode **Vidéo**.
2. La colonne d'état doit afficher une phase : *analyse → extraction → connexion → téléchargement → fusion*, ou une erreur explicite (jamais un 0 o/s muet ; surveillance : 120 s sans progrès = erreur).
3. En cas d'échec ou de blocage : **Moteurs → Diagnostic**, coller le lien, *Générer*, *Copier*, et transmettre le texte (jetons et secrets masqués). C'est ce qui permettra d'établir la cause réelle : elle n'est **pas démontrée** à ce jour sur vos PC (voir « Cause » dans le rapport).
4. YouTube peut exiger une connexion (« Sign in to confirm you're not a bot ») : **Réglages → cookies du navigateur** (opt-in).

## Liste de contrôle
- [ ] Téléchargement direct (fichier léger), pause, reprise, annulation
- [ ] Nom accentué conservé (UTF-8)
- [ ] Vidéo, audio (mp3), flux HLS
- [ ] Interception navigateur (extension, geste humain requis) — voir `docs/INSTALL.md`
- [ ] Menu contextuel, qualité/format, colonnes redimensionnables, thèmes Clair/Sombre/Auto
- [ ] Icône SAMORY dans la barre des tâches (non vérifiée visuellement : à confirmer)
- [ ] Sélecteur de dossier Windows
- [ ] Migration d'une configuration v3/v4.0.0 sans perte
- [ ] Mises à jour : *Moteurs → Mises à jour → Rechercher* (n'installe que les composants modifiés)
- [ ] Fonctionnement hors ligne de l'interface

## Attacher les ordinateurs à la session (facultatif pour la RC)
Application Claude de bureau → Réglages → Claude Code → Remote Control : ajouter un dossier sur chaque PC, laisser Claude ouvert, puis dire « prêt ». Un ordinateur par session, approbation à chaque attache.
