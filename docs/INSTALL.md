# Installation

**Depuis les sources** (Python ≥ 3.10 ; un navigateur Edge/Chrome pour la fenêtre) :
```bash
pip install .            # ou: python -m samory
python -m samory gui     # interface ; `serve` = service seul ; `add URL` = CLI
```
Binaires externes : `aria2c` (obligatoire), `yt-dlp` et `ffmpeg` (médias). Trouvés dans : réglage → dossier `bin` de SAMORY → PATH.
Windows : `python -m samory install-host --fetch-aria2` télécharge aria2 1.37.0 après vérification SHA-256.

**Extension** : `python extension/build.py` → `extension/dist/chromium` (Chrome/Edge/Brave/Opera/Vivaldi, « charger non empaquetée ») et `extension/dist/firefox`. Puis `python -m samory install-host` (ou onglet *Extension* de l'app) enregistre l'hôte natif `com.hka.samory` pour l'utilisateur courant. Retrait : `install-host --uninstall`.

**Paquets** : `packaging/samory.spec` (PyInstaller) et `packaging/samory.iss` (Inno Setup, installation sans droits admin) — **non construits ni testés sous Windows**. Désinstaller ne supprime ni téléchargements ni préférences.
**Portable** : définir `SAMORY_HOME`. **Retour arrière** : `git checkout v3.0.0-legacy` ou dossier `legacy/`.
**Network Governor** (optionnel) : enregistrer `network/samory.registry.json` avec la CLI du governor.
