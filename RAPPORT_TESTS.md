# Rapport de tests — GeoBan France (v1.4.0)

**Date d'exécution** : 2026-12-01  
**Suite automatisée** : `tests/test_geoban_france.py` (15 scénarios multi-assertions)  
**Environnements vérifiés** :
- **QGIS 3.40.5-Bratislava** (Python `3.12.9`, **Qt `5.15.13`**) : `Ran 15 tests in 3.902s -> OK`
- **QGIS 4.2.0** (Python `3.12.13`, **Qt `6.11.0`**) : `Ran 15 tests in 3.403s -> OK`
- **Contrôle statique AST / Sécurité** (`bare except`, `try/except/pass`, `eval/exec`, `urllib.request.urlopen`, `QVariant` direct) : `0` anomalie détectée.

---

## 1. Comparaison avant / après corrections (Tests de référence v1.3 vs v1.4.0)

Avant les corrections (sur la version v1.3 de référence), 9 tests ciblés (`baseline_tests.py`) et 6 tests complémentaires (`baseline_tests_part2.py`) ont mis en évidence les échecs suivants sur QGIS 3.40.5 et QGIS 4.2.0 :
- `test_02` (**FAIL**) : `exportKmlButton` absent de tout layout UI.
- `test_03` (**FAIL**) : conflit d'onglet index `6` retournant `historyListWidget` caché depuis l'onglet `Identifier`.
- `test_05` (**FAIL**) : filtre de section (`ZZ`) bloquant les recherches cadastrales en mode Adresse.
- `test_07` (**FAIL**) : perte d'accents sur CSV `CP1252` (`"12 Rue de l'glise Saint-Rmy"`).
- `test_09` (**FAIL**) : clic sur « Fermer » (`reject()`) ne nettoyant pas les marqueurs sur la carte.
- `test_10` (**ERROR**) : `AttributeError: 'NoneType' object has no attribute 'get'` dans `export_csv()` si un item de statut est sélectionné.
- `test_11` (**FAIL**) : colonne `Label` mise à `'Inconnu'` pour les parcelles cadastrales, ordre aléatoire des colonnes CSV et formule `=HYPERLINK(...)` non neutralisée.

---

## 2. Matrice détaillée des tests (post-corrections v1.4.0)

| # | Fonctionnalité | Scénario & entrée | Résultat attendu | Résultat obtenu (QGIS 3.40.5 & 4.2.0) | Statut |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | Compilation Python | `py_compile.compile` sur les 5 modules `.py` actifs | Aucune `SyntaxError` | Compilation réussie (0 erreur) | **OK** |
| 02 | Cycle de vie QGIS | `classFactory` -> `initGui()` -> `run()` -> `unload()` | 3 actions menu, 1 Locator, nettoyage complet du dialogue et du Locator à `unload()` | `dialog=None`, `locator_filters=[]` | **OK** |
| 03 | Structure UI & KML | Instanciation `RechercheDialog` | 9 onglets ordonnés, `exportKmlButton` présent dans `extra_buttons_layout`, boutons Panoramax/Street View présents | 9 onglets exacts, `indexOf(exportKmlButton) != -1` | **OK** |
| 04 | Sécurité URL & JSON | Rejet `http://`, `file:///`, hôte tiers `evil.example.com`, JSON invalide | `ValueError` levée avant toute requête réseau | Toutes les entrées invalides rejetées | **OK** |
| 05 | INSEE, PLM, Corse, DOM | `75101`, `69383`, `13208`, `2a004`, `97105`, invalide `ABC`, préfixe `ZB` | Conversion PLM (`75056+101`, `69123+383`, `13055+208`), validation `2A004`/`97105`, rejet `ABC` | Toutes conversions et validations conformes | **OK** |
| 06 | Repli Géoplateforme / BAN | Simulation erreur HTTP 503 sur `data.geopf.fr` | Basculement transparent vers `api-adresse.data.gouv.fr` et retour de la feature | 1 feature retournée (`postcode=75004`) | **OK** |
| 07 | Cas limites BAN & Cadastre | Requête `< 3` car. (`"ab"`), résultat vide `[]`, mode Adresse avec `section="ZZ"`, `A` vs `0A` | Items statut non sélectionnables (`NoItemFlags`), `zoomButton` désactivé, pas de fuite filtre section en mode 1 | Comportement exact sur tous les cas | **OK** |
| 08 | Isolation onglets & Outils | Sélections simultanées BAN + Cadastre, bascule sur `Outils SIG` et `Historique` | `get_selected_items()` respecte la dernière sélection active sans conflit d'index | Sélection `Parcelle AB 12` conservée | **OK** |
| 09 | Zoom, DROM-COM & `reject()` | Zoom point/polygone, clic `Fermer`, buffer sur parcelle Guadeloupe `971` | Marqueurs créés, supprimés au clic `Fermer`, surface ellipsoïde GRS80, buffer `EPSG:5490` | `markers=0` après `closeButton.click()`, buffer en `EPSG:5490` | **OK** |
| 10 | Exports CSV / KML / Couche | Parcelle avec `nom_com="=HYPERLINK(...)"` + `null_field=None`, export CSV, KML, Couche | CSV UTF-8 BOM avec `'=HYPERLINK`, sans `Inconnu`, KML et couche créés | CSV sécurisé, KML présent, couche ajoutée | **OK** |
| 11 | Sélection spatiale & A4 | 1 point interne + 1 point externe à 0,35 m, mise en page `Extrait GeoBan`, signet | Seul le point interne (1/2) sélectionné, composeur A4 généré, signet créé | `selectedFeatureCount() == 1`, layout présent | **OK** |
| 12 | Coordonnées & Conversion | Inversion `48.8566 / 2.3522` puis `2.3522 / 48.8566` -> Lambert 93 + placement carte | Alerte inversion affichée, conversion `X > 600000`, copie et marqueur créés | Conversion, alerte et marqueur validés | **OK** |
| 13 | Import CSV CP1252/BOM & Lot | CSV `CP1252` (`Église`) avec colonne vide et ligne invalide ; CSV BOM + col `N` ; lot simulé | Accents préservés, `col_x='X'`, `col_y='Y'`, 1 point valide importé, couche `Geocode_test` créée | Tous les imports et le lot validés | **OK** |
| 14 | Identifier & Locator | `DialogReverseGeocodeTool` (BAN+Cadastre), `deactivate()`, `BanLocatorFilter` | Texte combiné affiché, libellé bouton restauré, type traduit `Numéro` dans Locator | Tout conforme | **OK** |
| 15 | Endpoints réels (Live) | Appels HTTP réels : `data.geopf.fr`, `apicarto.ign.fr` (`75101`), `reverse`, `api.panoramax.xyz` | Réponses JSON valides non vides sur les 4 services | 4/4 services répondent sans erreur | **OK** |

---

## 3. Commandes exactes pour rejouer les tests

```powershell
# Environnement QGIS 3.x (Qt 5)
$env:QGIS_PREFIX_PATH="C:\Program Files\QGIS 3.40.5\apps\qgis-ltr"
& "C:\Program Files\QGIS 3.40.5\bin\python-qgis-ltr.bat" "tests\test_geoban_france.py"

# Environnement QGIS 4.x (Qt 6)
$env:QGIS_PREFIX_PATH="C:\Program Files\QGIS 4.2.0\apps\qgis"
& "C:\Program Files\QGIS 4.2.0\bin\python-qgis.bat" "tests\test_geoban_france.py"
```

*(Note : les tests en conditions réelles `test_15_live_endpoints_smoke` requièrent un accès Internet sortant vers `data.geopf.fr`, `apicarto.ign.fr` et `api.panoramax.xyz`. En environnement hors-ligne, exécuter les tests 01 à 14.)*
