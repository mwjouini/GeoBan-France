# Checklist de mise en production et publication — GeoBan France v1.4.0

Cette checklist doit être vérifiée avant de générer l'archive ZIP finale et de la publier sur `plugins.qgis.org` ou de pousser sur GitHub. **Aucune publication ni aucun `git push` n'est exécuté sans votre accord explicite.**

## 1. Métadonnées et conformité QGIS (`metadata.txt` / `LICENSE`)
- [x] `version=1.4.0`, `qgisMinimumVersion=3.0`, `qgisMaximumVersion=4.99` dans [metadata.txt](metadata.txt).
- [x] `license=GPL-2.0-or-later` renseigné dans [metadata.txt](metadata.txt) et texte intégral GNU GPL v2 présent dans [LICENSE](LICENSE).
- [x] Champs `description`, `about` et `changelog` à jour (mention de Géoplateforme IGN, BAN, APICarto, Panoramax, GeoJSON, CSV/Excel et géocodage en lot).
- [x] Liens `tracker`, `repository` et `homepage` valides vers `https://github.com/mwjouini/GeoBan-France`.

## 2. Qualité, sécurité et compatibilité multi-QGIS
- [x] `0` anomalie statique AST (`bare except`, `try/except/pass`, `eval/exec`, `urllib.request.urlopen`, `QVariant` direct).
- [x] Compatibilité Qt 5 (`PyQt5`) et Qt 6 (`PyQt6`) vérifiée sur QGIS 3.40.5 LTR, 3.44.11 LTR et 4.2.0 (18/18 tests).
- [x] Validation HTTPS stricte dans [api_client.py](api_client.py) (4 hôtes autorisés, `ManualRedirectPolicy`, contrôle `reply.url()`, absence de secret/clé API codée en dur).
- [x] Export CSV protégé contre l'injection de formules (CWE-1236) et écrit en `utf-8-sig`.

## 3. Empaquetage ZIP pour `plugins.qgis.org` (à exécuter après feu vert)
- [ ] Créer l'archive avec un dossier racine unique `geoban_france/`.
- [ ] Utiliser uniquement des séparateurs POSIX `/` dans le ZIP (jamais `\`, bloqué par `plugins.qgis.org`).
- [ ] Inclure uniquement les fichiers du plugin : `__init__.py`, `recherche_france.py`, `api_client.py`, `ban_locator_filter.py`, `recherche_dialog.py`, `recherche_dialog_base.ui`, `metadata.txt`, `LICENSE`, `README.md`, `icon.png`, `adresse.png`, `parcelle.png`, `parametres.png`, `help.png`.
- [ ] Exclure strictement : `tests/`, `.git/`, `__pycache__/`, `*.pyc`, `*.zip`, `*.csv`, `v4/`..`v22/`, `GeoBan France v1.0.0/`, `photos/`, `symbology-style.db`, `flight_alert_tracker.py`, `CHANGELOG.md`, `ROADMAP.md`, `PLAN_MAINTENANCE.md`, `RAPPORT_*.md`, `CHECKLIST_PUBLICATION.md`.
- [ ] Vérifier avec le scanner de `plugins.qgis.org` : 0 erreur Bandit, 0 erreur Flake8, 0 secret détecté, 0 erreur de compatibilité Qt 6.

## 4. Actions manuelles nécessitant votre validation explicite
- [ ] Pousser la branche locale `main` vers `origin/main` (`git push origin main`).
- [ ] Générer l'archive `geoban_france_v1.4.0.zip` et la téléverser sur https://plugins.qgis.org/.
- [ ] Créer le tag Git `v1.4.0` et la release GitHub correspondante.
