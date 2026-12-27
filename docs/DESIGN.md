# Design — correspondance HK

Jetons repris de `hka-core` (`command_center_ui/app.css`, `ops/HKA_DESIGN_SYSTEM.md`) : monochrome noir/blanc, Segoe UI Variable / Inter, mono Cascadia/Consolas, rayons 14/9, espacements 4-8-12-16-24-32, thèmes clair/sombre/auto (auto = préférence Windows, sinon 7 h–19 h). Disposition (proposition D, validée) : rail noir rétractable, barre d'outils, bandeau de 4 mesures + débit, champ d'ajout, filtres, tableau, panneau de détail, barre d'état.
Seul ajout : l'accent de marque Samory (#7C614C clair / #BDA18A sombre), utilisé fonctionnellement (progression, bouton principal). Les couleurs d'état (ok/avertissement/erreur) sont celles de HKA.
Interface : HTML/CSS/JS sans dépendance (`samory/web/`), servie par le service local et affichée dans une fenêtre d'application Edge/Chrome — le même langage que le cockpit HKA (le toolkit Tk de la 4.0 a été abandonné). Les graphiques n'utilisent que des mesures réelles (`state.series`, `hours24`).
Captures : `docs/screenshots/` (clair/sombre, 7 vues, 3 tailles).
