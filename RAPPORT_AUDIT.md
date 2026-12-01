# Rapport d'audit complet — GeoBan France

**Date de l'audit** : 2026-12-01  
**Périmètre** : `e:\nouveau projet adresse qgis` (version initiale auditée : v1.3, commit `a573cae` + 3 modifications locales non commitées ; version corrigée : v1.4.0)  
**Auteur du plugin** : JOUINI Mohamed Wael (`mohamed.wael.jouini@gmail.com`)

---

## 1. Inventaire du dépôt et architecture

### 1.1 Structure du plugin actif (racine)
- `__init__.py` : point d'entrée QGIS (`classFactory(iface)`).
- `recherche_france.py` : cycle de vie QGIS (`RechercheFrance.initGui`, `unload`, actions menu/barre d'outils, enregistrement `BanLocatorFilter`).
- `api_client.py` : client HTTPS (`QgsBlockingNetworkRequest`), cache mémoire LRU/TTL, validation INSEE/PLM et threads `QThread` annulables (`BANSearchThread`, `CadastreSearchThread`, `ReverseGeocodingThread`, `StreetSnapThread`, `BatchGeocodeThread`).
- `ban_locator_filter.py` : filtre de recherche rapide dans la barre Locator globale QGIS (préfixe `ban`).
- `recherche_dialog.py` & `recherche_dialog_base.ui` : dialogue principal multi-onglets, outils SIG, coordonnées/conversion, import/géocodage en lot, identification cartographique, historique, paramètres, aide et exports.
- `metadata.txt`, `README.md`, `LICENSE`, `CHANGELOG.md`, `ROADMAP.md`, `PLAN_MAINTENANCE.md`, `CHECKLIST_PUBLICATION.md`, `RAPPORT_AUDIT.md`, `RAPPORT_TESTS.md`, `tests/test_geoban_france.py`, et ressources PNG (`icon.png`, `adresse.png`, `parcelle.png`, `parametres.png`, `help.png`).

### 1.2 Éléments hors plugin conservés sur disque (ignorés par Git)
- Dossiers historiques `v4/` à `v22/`, `GeoBan France v1.0.0/`, archives `*.zip`, jeux de test `*.csv`, `photos/`, `geoban_france/` (copie miroir locale), `flight_alert_tracker.py` (script autonome sans lien avec QGIS) et `symbology-style.db` (base de styles non utilisée, désormais désindexée de Git et ajoutée au `.gitignore`).

---

## 2. Tableau récapitulatif des anomalies détectées et corrigées

| ID | Gravité | Fichier | Ligne(s) (v1.3) | Description | Impact utilisateur | Correctif appliqué | Statut |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| A-01 | **Critique** | `recherche_france.py` | 8 | Import de `QAction` depuis `QtWidgets` | `ImportError` potentiel sous Qt6 / PyQt6 | Import `QtGui.QAction` avec repli `QtWidgets.QAction` | **Corrigé** |
| A-02 | **Critique** | `api_client.py`, `recherche_dialog.py` | 31-146 / 515-733 | `thread.quit(); thread.wait()` sans `exec()` ni `QgsFeedback` | Gel de l'UI QGIS lors des saisies rapides | Remplacé par `QgsFeedback.cancel()` + canaux `_start_channel_thread` sans `wait()` bloquant | **Corrigé** |
| A-03 | **Critique** | `recherche_dialog.py`, `recherche_france.py` | 1697 / 54-60 | `closeEvent()`, `reject()` et `unload()` ne stoppaient ni timers ni threads ni outils carte | Crash potentiel `QThread: Destroyed while thread is still running` et marqueurs persistants | Ajout de `cleanup()`, surcharge de `reject()`, nettoyage complet dans `unload()` | **Corrigé** |
| A-04 | **Critique** | `api_client.py` | 32, 61, 108 | Signal `finished` masquant le signal natif `QThread.finished()` | Risque d'instabilité Qt5/Qt6 sur cycle de vie `QThread` | Renommé en `results_ready` sur tous les threads | **Corrigé** |
| A-05 | **Critique** | `recherche_dialog.py`, `ban_locator_filter.py` | 842..2061 / 23, 49 | `QVariant.String/Int`, comparaisons `type() == 0`, `level=0`, `FlagFast` entier `1` | Avertissements de dépréciation et incompatibilités QGIS 4 / Qt6 | Helpers `make_qgs_field` (`QMetaType.Type`), `QgsWkbTypes.GeometryType`, `Qgis.MessageLevel`, `_locator_fast_flag` | **Corrigé** |
| A-06 | **Critique** | `api_client.py`, `ban_locator_filter.py`, `recherche_dialog.py` | 52, 122 / 55 / 1166 | Dépendance exclusive à `api-adresse.data.gouv.fr` | Risque de coupure après migration officielle vers Géoplateforme IGN | Migration vers `data.geopf.fr/geocodage/` avec repli automatique sur `api-adresse.data.gouv.fr` | **Corrigé** |
| A-07 | **Majeur** | `recherche_dialog.py` | 643, 745, 780, 1077, 1129 | Items de statut sans `UserRole` + `ogr_geom.ExportToWkt()` sans garde `None` | Crash `AttributeError` lors des exports / actions si un item statut est touché | Items statut non sélectionnables (`Qt_NoItemFlags`) + gardes strictes + helper `geojson_to_qgs_geometry` | **Corrigé** |
| A-08 | **Majeur** | `recherche_dialog.py` | 363, 377-386 | Bouton `Exporter KML` créé mais jamais ajouté à un layout | Fonctionnalité KML inaccessible dans l'UI | Barre inférieure sur 2 lignes incluant `Exporter KML` | **Corrigé** |
| A-09 | **Majeur** | `recherche_dialog.py` | 322, 803, 1050 | `historyListWidget` caché en conflit avec l'onglet index 6 (`Identifier`) | Nom de couche erroné et sélection d'éléments cachés sur l'onglet Identifier | Création d'un vrai onglet `Historique` + résolution par widget (`currentWidget()`) | **Corrigé** |
| A-10 | **Majeur** | `recherche_dialog.py` | 690-692, 748-761 | Filtre `sectionLineEdit` appliqué en modes Adresse/Lieu-dit + bouton inactif | Faux négatifs en recherche par adresse et bouton Cadastre muet en modes 1/2 | Filtre restreint au mode 0 (`A` == `0A`), bouton branché sur `perform_search_cadastre_address_ban` | **Corrigé** |
| A-11 | **Majeur** | `recherche_dialog.py` | 1818, 1889, 1956, 2047 | Lecture CSV UTF-8 `errors='ignore'` sans BOM ni CP1252, désalignement colonnes | Perte d'accents Excel France, `\ufeff` collé à la 1re colonne, décalage d'attributs | Lecture `utf-8-sig` -> `cp1252` -> `latin-1`, mapping uniforme et alignement des lignes | **Corrigé** |
| A-12 | **Majeur** | `recherche_dialog.py` | 1136-1158 | Export CSV sans neutralisation de formules (`=`, `+`, `-`, `@`), ordre aléatoire, label `Inconnu` | Risque CWE-1236 (CSV Formula Injection) et colonnes instables | `sanitize_csv_cell`, `utf-8-sig`, colonnes triées, repli `item.text()` | **Corrigé** |
| A-13 | **Majeur** | `ban_locator_filter.py` | 25-29, 58, 96-97 | `urllib.request.urlopen` hors pile réseau QGIS + absence `try/except` CRS | Contournement proxy/SSL QGIS et exception possible en reprojection | Migration sur `fetch_geocodage_features` (`QgsBlockingNetworkRequest`) + `try/except` | **Corrigé** |
| A-14 | **Majeur** | `recherche_dialog.py` | 1163-1177, 1205, 2279 | `get_nearest_street_coords()` synchrone bloquant sur le thread UI | Gel de QGIS à chaque clic Street View | Déporté dans `StreetSnapThread` asynchrone + ajout visionneuse ouverte Panoramax | **Corrigé** |
| A-15 | **Majeur** | `api_client.py` | 17-29, 80-98 | Paramètre `timeout` ignoré, pas de vérification HTTP 429/4xx/5xx, PLM `751xx` sans `code_arr`, pas de cache | Blocages longs, erreurs peu claires, échecs Paris/Lyon/Marseille sur APICarto | `setTransferTimeout`, contrôle HTTP 429/4xx/5xx, `normalize_insee_and_arr`, cache LRU/TTL | **Corrigé** |
| A-16 | **Majeur** | `recherche_dialog.py` | 838-853, 1391-1393 | SCR forcé à Lambert 93 (`EPSG:2154`) | Mesures et zones tampons erronées en DROM-COM (971-976) | Ellipsoïde GRS80 sur WGS 84 + `metric_crs_for_wgs84_point` automatique | **Corrigé** |
| A-17 | **Mineur** | `recherche_dialog.py` | 1261, 2157, 2207, 1686 | `setCenter()` dans `paint()`, bouton Identifier non restauré, `identifier_open_street_view` orphelin, `makeValid()` systématique | Surconsommation CPU, libellé figé, lenteur sélection spatiale | Nettoyage `paint()`, restauration texte bouton, câblage boutons, `QgsGeometryEngine.prepareGeometry()` | **Corrigé** |
| A-18 | **Mineur** | `recherche_dialog.py`, `recherche_dialog_base.ui` | divers | `detailsLabel` sans `PlainText`, URLs via f-string/`webbrowser`, `<tabstops>` absent, infobulles rares, anglicismes et fautes mineures | Risque RichText mineur, ergonomie clavier perfectible | `Qt_PlainText`, `urlencode` + `QDesktopServices`, `<tabstops>`, infobulles, français soigné | **Corrigé** |
| A-19 | **Mineur** | `LICENSE`, `metadata.txt`, `README.md`, `.gitignore` | — | `LICENSE` GPL v2 tronqué, changelog v1.2 inexact, `README.md` périmé, `symbology-style.db` suivi sans usage | Non-conformité documentaire et licence | `LICENSE` complet, doc/changelog alignés, `symbology-style.db` retiré de Git et ignoré | **Corrigé** |

---

## 2 bis. Durcissement complémentaire (Jalons 1 à 5 — Revue multi-rôles)

À l'issue de la revue croisée **Critic / Challenger**, **Security Auditor** et **UX Writer** sur la v1.4.0 initiale, les ajustements suivants ont été validés et intégrés :

| ID | Origine | Fichier(s) | Anomalie / Amélioration | Correctif appliqué | Statut |
| :--- | :--- | :--- | :--- | :--- | :--- |
| H-01 | **Security** | `api_client.py` | Redirection HTTP automatique potentielle hors hôte autorisé et `panoramax.ign.fr` inutilisé dans `ALLOWED_HOSTS` | `ALLOWED_HOSTS` réduit aux 4 hôtes actifs, rejet identifiants/port non-443, `RedirectPolicy.ManualRedirectPolicy`, vérification `reply.url()` après réponse | **Corrigé** |
| H-02 | **Security / Critic** | `api_client.py` | HTTP 400 / 429 déclenchant à tort un repli vers BAN legacy ; pause lot non interruptible | `NonRetryableAPIError` sans repli sur HTTP 400/429, validation `math.isfinite` des coordonnées, `_interruptible_pause` par tranches de 10 ms | **Corrigé** |
| H-03 | **Critic** | `api_client.py`, `recherche_dialog.py` | Signal `progress` de `BatchGeocodeThread` sans `request_id` et `cancel_batch_geocode()` sans incrément `_req_seq` | `progress = pyqtSignal(int, int, int)` filtré par `_req_seq` + incrément dans `cancel_batch_geocode()` | **Corrigé** |
| H-04 | **Critic** | `recherche_dialog.py`, `recherche_france.py` | `cleanup()` ne gardant pas `_req_seq`, références `tool.dialog` fortes, `unload()` sans garde `has_running_threads()` | Incrément `_req_seq`, `wait(2500)`, mise à `None` de `tool.dialog`, garde `has_running_threads()` avant `deleteLater()` | **Corrigé** |
| H-05 | **Critic** | `recherche_dialog.py` | CSV multi-lignes cassé par `splitlines()`, faux séparateur `' '`, `importRunButton` restant actif après erreur Excel, `auto_detect_crs_from_data` piégé par un point `(0,0)` | `io.StringIO` pour `csv.reader`, retrait de `' '` des séparateurs auto-détectés, désactivation préalable de `importRunButton`, seuil 90 % ignorant `(0,0)` | **Corrigé** |
| H-06 | **Critic** | `recherche_dialog.py` | KML mixte et `MultiPolygon`, `map_item.setCrs()` absent en mise en page, `zone=61` à `lon=180`, `isEmpty()` après `makeValid()`, `boundingRect()` de `dynaLocationMarker` sans marge | `MultiPolygon` + `NameField=Label` + séparation KML mixte, `map_item.setCrs(canvas_crs)`, `zone` bornée `[1, 60]`, garde `isEmpty()`, marge 4 px | **Corrigé** |
| H-07 | **UX / Accessibilité** | `recherche_dialog.py`, `recherche_dialog_base.ui`, `ban_locator_filter.py` | Fuite de sélection entre onglets, préfixe `1.`/`2.` obsolète, `<buddy>`/`<tabstops>` incomplets, zoom Locator figé, `QMessageBox` pendant la frappe BAN/Cadastre | Résolution stricte par onglet actif, `<buddy>` et `<tabstops>` complets, `QSettings('geoban/zoom_level')`, messages non bloquants dans la liste et `messageBar()`, aide enrichie | **Corrigé** |

---

## 3. Risques résiduels et recommandations

1. **Couche tuiles Google Street View (`mts2.google.com/mapslt`)** : conservée sur demande explicite avec ajout d'un avertissement utilisateur dans l'interface et la documentation, doublée d'une alternative libre et pérenne (**Panoramax IGN/OSM**). *Risque résiduel* : ce flux tiers Google non officiel peut être limité ou coupé unilatéralement par Google à l'avenir.
2. **Respect des limites de débit API (Géoplateforme IGN)** : le mode **Géocodage en lot** limite la cadence (~25 req/s max avec cache LRU), mais des fichiers très volumineux (> 2 000 lignes uniques) peuvent déclencher un HTTP 429 côté serveur IGN ; un cache disque persistant est inscrit en P2 dans `ROADMAP.md`.
3. **Lecture Excel `.xlsx` / `.xls`** : s'appuie sur le pilote OGR de l'installation QGIS locale ; certaines distributions QGIS dépourvues de pilote GDAL XLSX nécessiteront `openpyxl` en évolution future ou un export préalable en CSV.
4. **Publication** : conformément à vos consignes, aucune publication sur `plugins.qgis.org` ni aucun `git push` n'a été déclenché automatiquement.
