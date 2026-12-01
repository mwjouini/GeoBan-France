# Plan de maintenance et d'amélioration — GeoBan France (v1.4.0)

**Date** : 2026-12-01  
**Périmètre** : Extension QGIS active à la racine de `e:\nouveau projet adresse qgis` (archives `v4/`..`v22/` et `GeoBan France v1.0.0/` intactes).  
**Règle de gouvernance** : aucune publication sur `plugins.qgis.org` ni aucun `git push` sans accord explicite de l'auteur.

---

## Équipe et responsabilités

| Rôle | Mission principale |
| :--- | :--- |
| **Project Orchestrator** | Pilotage des 7 jalons, traçabilité des décisions et gestion des livrables |
| **Code Engineer** | Correctifs critiques/majeurs, compatibilité Qt5/Qt6, refactors et durcissement |
| **Test Engineer** | Extension de `tests/test_geoban_france.py`, mocks réseau/threads et exécution multi-QGIS |
| **Security Auditor** | Validation HTTPS, politique de redirection, CWE-1236, nettoyage du dépôt et licence |
| **UX Writer** | Clarté du français, accessibilité Qt (`<buddy>`, `<tabstops>`), aide et documentation |
| **Critic / Challenger** | Revue contradictoire, détection de régressions et de cas limites géométriques/CSV/threads |
| **Success Auditor** | Vérification indépendante finale de complétude de chaque jalon avant clôture |

---

## Suivi des 7 jalons

### Jalon 1 — Audit intégral et revue contradictoire
- **Livrables** : [RAPPORT_AUDIT.md](RAPPORT_AUDIT.md) (anomalies `A-01` à `A-19` et durcissements `H-01` à `H-07`), décisions utilisateurs validées (Géoplateforme IGN + repli BAN, onglet `Historique` + `Exporter KML`, import + géocodage en lot, Panoramax + Street View averti, `GPL-2.0-or-later`, désindexation `symbology-style.db`).
- **Critères de réussite mesurables** :
  1. 100 % des fichiers actifs audités (`__init__.py`, `recherche_france.py`, `api_client.py`, `ban_locator_filter.py`, `recherche_dialog.py`, `recherche_dialog_base.ui`, `metadata.txt`, `LICENSE`, `README.md`).
  2. Double revue croisée (**Critic / Challenger**, **Security Auditor**, **UX Writer**) réalisée sans anomalie critique ou haute non traitée.
- **Vérifications à exécuter** : revue statique AST + vérification des 19 anomalies `A-01..A-19` et des 7 points `H-01..H-07`.
- **Preuve de validation** : `RAPPORT_AUDIT.md` complet et aligné avec les commits locaux (`2bcda1b`, `1f6a4bf`, `f25df21`, `3b2503c`) + durcissement courant.

### Jalon 2 — Base et extension de la suite de tests automatisés
- **Livrables** : [tests/test_geoban_france.py](tests/test_geoban_france.py) (18 tests couvrant cycle de vie, sécurité HTTPS/CSV, threads réels `QThread.start()`, erreurs HTTP 429/400/redirections, CSV complexe, géométries mixtes, sélection spatiale, Locator et endpoints live avec support `--offline`), [RAPPORT_TESTS.md](RAPPORT_TESTS.md).
- **Critères de réussite mesurables** :
  1. Suite exécutable en conditions réelles ET hors-ligne (`--offline`).
  2. 100 % des tests passent sans erreur ni échec sur QGIS 3.40.5 (Qt 5), QGIS 3.44.11 (Qt 5) et QGIS 4.2.0 (Qt 6).
- **Tests à exécuter** : `python-qgis-ltr.bat tests\test_geoban_france.py` (3.40.5, 3.44.11) et `python-qgis.bat tests\test_geoban_france.py` (4.2.0), plus `--offline`.
- **Preuve de validation** : `18/18 OK` sur les 3 versions de QGIS et `17 OK, 1 skipped` en mode `--offline`.

### Jalon 3 — Corrections critiques (stabilité Qt5/Qt6, threads, API, sécurité)
- **Livrables** : [api_client.py](api_client.py), [recherche_france.py](recherche_france.py), [ban_locator_filter.py](ban_locator_filter.py), [recherche_dialog.py](recherche_dialog.py).
- **Critères de réussite mesurables** :
  1. `0` erreur de dépréciation bloquante sous Qt 6 (`QAction`, `QMetaType`, `QgsWkbTypes`, `Qgis.MessageLevel`, `QgsLocatorFilter.Flag`, `writeAsVectorFormatV3`).
  2. `0` thread laissé actif après `cleanup()` / `reject()` / `unload()`, filtrage par `request_id` (`_req_seq`) y compris sur `BatchGeocodeThread.progress` et `cancel_batch_geocode()`.
  3. Validation HTTPS stricte (`ALLOWED_HOSTS` minimal de 4 domaines, port 443, zéro identifiant, `ManualRedirectPolicy`, contrôle post-réponse `reply.url()`, absence de repli sur HTTP 400/429).
  4. `0` anomalie détectée par le contrôle statique AST (`bare except`, `try/except/pass`, `eval/exec`, `urllib.request.urlopen`, `QVariant` direct).
- **Tests à exécuter** : `test_01`, `test_02`, `test_04`, `test_06`, `test_15`, `test_16`, `test_18` + `ast_check.py`.
- **Preuve de validation** : `AST/Security issues found: 0` et validation `test_01..test_18` sous QGIS 3.40.5, 3.44.11 et 4.2.0.

### Jalon 4 — Corrections majeures (onglets, KML, cadastre PLM/DROM-COM, import CSV/Excel)
- **Livrables** : [recherche_dialog.py](recherche_dialog.py), [api_client.py](api_client.py), [recherche_dialog_base.ui](recherche_dialog_base.ui).
- **Critères de réussite mesurables** :
  1. Séparation stricte de l'onglet `Historique`, résolution exacte par `currentWidget()` sans fuite inter-onglets, `exportKmlButton` visible.
  2. Export CSV sécurisé (`utf-8-sig`, colonnes triées, neutralisation CWE-1236) et export KML/couche gérant les sélections mixtes Point/MultiPolygone avec `NameField=Label`.
  3. Import CSV gérant `CP1252`, `UTF-8 BOM`, cellules multi-lignes (`io.StringIO`), mono-colonne avec espaces, colonnes vides/pièges `'N'`/`'E'`, et `importRunButton` désactivé sur erreur Excel.
  4. Normalisation INSEE (PLM `code_arr`, Corse `2A`/`2B`, DROM-COM) et zone UTM bornée `[1, 60]` jusqu'à `lon = 180`.
- **Tests à exécuter** : `test_03`, `test_05`, `test_07`, `test_08`, `test_09`, `test_10`, `test_11`, `test_13`, `test_17`.
- **Preuve de validation** : réussite de tous les scénarios ciblés dans `tests/test_geoban_france.py` sur Qt 5 et Qt 6.

### Jalon 5 — Améliorations fonctionnelles, UX et accessibilité
- **Livrables** : [recherche_dialog.py](recherche_dialog.py), [recherche_dialog_base.ui](recherche_dialog_base.ui), [ban_locator_filter.py](ban_locator_filter.py).
- **Critères de réussite mesurables** :
  1. Prise en charge **Panoramax (IGN/OSM)** + recalage voie asynchrone (`StreetSnapThread`) + avertissement documenté Street View.
  2. Mode **Géocodage en lot** avec barre de progression et bouton d'annulation réactif.
  3. `BanLocatorFilter` aligné sur `QgsBlockingNetworkRequest` et le niveau d'échelle configuré dans `QSettings('geoban/zoom_level')`.
  4. Accessibilité clavier complète (`<tabstops>` + `<buddy>`), libellés français homogènes sans popups intrusives pendant la frappe, onglet **Aide** complet.
- **Tests à exécuter** : `test_03`, `test_09`, `test_12`, `test_14`, `test_16`, `test_18`.
- **Preuve de validation** : vérification automatisée UI/signaux/Locator et relecture UX Writer.

### Jalon 6 — Documentation, licence et préparation à la publication
- **Livrables** : [LICENSE](LICENSE), [metadata.txt](metadata.txt), [README.md](README.md), [CHANGELOG.md](CHANGELOG.md), [ROADMAP.md](ROADMAP.md), [RAPPORT_AUDIT.md](RAPPORT_AUDIT.md), [RAPPORT_TESTS.md](RAPPORT_TESTS.md), [PLAN_MAINTENANCE.md](PLAN_MAINTENANCE.md), [CHECKLIST_PUBLICATION.md](CHECKLIST_PUBLICATION.md).
- **Critères de réussite mesurables** :
  1. Licence intégrale `GPL-2.0-or-later` présente dans `LICENSE` et `metadata.txt`.
  2. Cohérence totale des fonctionnalités décrites (`GeoJSON`, `Panoramax`, `--offline`, dépannage Excel/HTTP 429) entre code, `metadata.txt`, `README.md`, `CHANGELOG.md` et aide intégrée.
  3. Checklist de pré-publication prête sans aucune action automatique de push/upload.
- **Tests à exécuter** : lecture et vérification croisée des fichiers de documentation + ré-exécution finale de la suite après les dernières modifications.
- **Preuve de validation** : contrôle documentaire et exécution finale des tests.

### Jalon 7 — Validation finale (Success Auditor) et commits locaux
- **Livrables** : avis de validation final du **Success Auditor**, historique Git local propre par thématiques (sans `git push`).
- **Critères de réussite mesurables** :
  1. Tous les jalons 1 à 6 marqués conformes par `success_auditor` sans régression ni écart documentaire.
  2. Dépôt Git local propre sur `main` (aucun fichier non souhaité suivi, aucune archive ZIP ou répertoire `v*/` modifié).
- **Tests à exécuter** : dernière exécution complète de `ast_check.py` et `tests/test_geoban_france.py` sur QGIS 3.40.5, 3.44.11 et 4.2.0 après le dernier commit/édition.
- **Preuve de validation** : sorties console exactes vérifiées sur les 3 environnements et rapport final du `success_auditor`.
