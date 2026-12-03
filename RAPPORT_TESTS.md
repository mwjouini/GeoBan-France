# Rapport de tests — GeoBan France (v1.4.0)

**Date d'exécution** : 2026-12-03  
**Suite automatisée** : `tests/test_geoban_france.py` (19 scénarios multi-assertions)  
**Environnements vérifiés** :
- **QGIS 3.40.5-Bratislava** (`Qt 5.15.13`) : `Ran 19 tests -> OK` (~4–5 s selon latence réseau)
- **QGIS 3.40.5-Bratislava (`--offline`)** (`Qt 5.15.13`) : `Ran 19 tests -> OK (skipped=1)` (~2–3 s)
- **QGIS 3.44.11** (`Qt 5.15.13`) : `Ran 19 tests -> OK` (~3–5 s)
- **QGIS 4.2.0** (`Qt 6.11.0`) : `Ran 19 tests -> OK` (~4–5 s)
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

## 2. Matrice détaillée des tests (post-durcissement v1.4.0)

| # | Fonctionnalité | Scénario & entrée | Résultat attendu | Résultat obtenu (3.40.5, 3.44.11 & 4.2.0) | Statut |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | Compilation Python | `py_compile.compile` sur les 5 modules `.py` actifs | Aucune `SyntaxError` | Compilation réussie (0 erreur) | **OK** |
| 02 | Cycle de vie QGIS | `classFactory` -> `initGui()` -> `run()` -> `unload()` | 3 actions menu, 1 Locator, nettoyage complet du dialogue et du Locator à `unload()` | `dialog=None`, `locator_filters=[]` | **OK** |
| 03 | Structure UI & KML | Instanciation `RechercheDialog` | 8 onglets visibles (`!usesScrollButtons()`, largeur >= 920), pas d'onglet `Historique`, `exportKmlButton` et nouveaux champs présents | 8 onglets visibles sans flèches, tous boutons/champs présents | **OK** |
| 04 | Sécurité URL & JSON | Rejet `http://`, `file:///`, hôte tiers `evil.example.com`, JSON invalide | `ValueError` levée avant toute requête réseau | Toutes les entrées invalides rejetées | **OK** |
| 05 | INSEE, PLM, Corse, DOM | `75101`, `69383`, `13208`, `2a004`, `97105`, invalide `ABC`, préfixe `ZB` | Conversion PLM (`75056+101`, `69123+383`, `13055+208`), validation `2A004`/`97105`, rejet `ABC` | Toutes conversions et validations conformes | **OK** |
| 06 | Repli Géoplateforme / BAN | Simulation erreur HTTP 503 sur `data.geopf.fr` | Basculement transparent vers `api-adresse.data.gouv.fr` et retour de la feature | 1 feature retournée (`postcode=75004`) | **OK** |
| 07 | Cas limites BAN & Cadastre | Requête `< 3` car. (`"ab"`), résultat vide `[]`, mode Adresse avec `section="ZZ"`, `A` vs `0A` | Items statut non sélectionnables (`NoItemFlags`), `zoomButton` désactivé, pas de fuite filtre section en mode 1 | Comportement exact sur tous les cas | **OK** |
| 08 | Isolation onglets & Outils | Sélections BAN + Cadastre, bascule sur `Outils SIG` puis `BAN (Adresse)` vide | `get_selected_items()` respecte `Outils SIG` et retourne `[]` sur `BAN` vide | Aucune fuite inter-onglets | **OK** |
| 09 | Zoom, DROM-COM & `reject()` | Zoom point/polygone, clic `Fermer`, buffer sur parcelle Guadeloupe `971` | Marqueurs créés, supprimés au clic `Fermer`, surface ellipsoïde GRS80, buffer `Périmètre 50 m - GeoBan` en `EPSG:5490` | `markers=0` après `closeButton.click()`, buffer en `EPSG:5490` | **OK** |
| 10 | Exports CSV / KML / Couches mixtes | Parcelle avec `nom_com="=HYPERLINK(...)"` + `null_field=None`, KML simple, puis sélection mixte Point+MultiPolygone dans `BAN` | CSV UTF-8 BOM avec `'=HYPERLINK`, sans `Inconnu`, KML simple + deux KML mixtes (`_point.kml`, `_multipolygon.kml`) + 2 couches mémoire | CSV sécurisé, 3 KML et couches conformes | **OK** |
| 11 | Sélection spatiale & A4 | 1 point interne + 1 point externe à 0,35 m, mise en page `Extrait GeoBan`, signet | Seul le point interne (1/2) sélectionné, composeur A4 généré, signet créé | `selectedFeatureCount() == 1`, layout présent | **OK** |
| 12 | Coordonnées & Conversion | Inversion `48.8566 / 2.3522` puis `2.3522 / 48.8566` -> Lambert 93 + placement carte | Alerte inversion affichée, conversion `X > 600000`, copie et marqueur créés | Conversion, alerte et marqueur validés | **OK** |
| 13 | Import CSV CP1252/BOM & Lot | CSV `CP1252` (`Église`) avec colonne vide et ligne invalide ; CSV BOM + col `N` ; lot simulé | Accents préservés, `col_x='X'`, `col_y='Y'`, 1 point valide importé, couche `Geocode_test` créée | Tous les imports et le lot validés | **OK** |
| 14 | Identifier, Street View & Locator | `DialogReverseGeocodeTool` (BAN+Cadastre), `DialogStreetViewDirectTool`, `BanLocatorFilter.clone()`, `< 3` car., `QSettings` zoom | Texte combiné, bouton restauré, clic Street View délégué sans réseau, 0 appel API sous 3 car., type `Numéro` | Tout conforme | **OK** |
| 15 | Sécurité réseau & UTM (Mocks) | Identifiants/port non-443, `lon=180` (`EPSG:32660`), `QgsFeedback` annulé, HTTP 429/400, redirection tierce, `reply=None` | `NonRetryableAPIError` sans repli sur 429/400 (1 seul appel réseau), `ValueError` sur redirection, `RuntimeError` si `reply=None` | 100 % des contrôles sécurité et erreurs validés | **OK** |
| 16 | Threads `QThread` réels & Lot | Deux `BANSearchThread.start()` concurrents avec `QEventLoop`, `BatchGeocodeThread.run()` (`progress(42, ...)`), `cancel_batch_geocode()`, `cleanup()` | Seule la requête la plus récente (`t2`) livrée, signaux `progress` datés par `request_id`, `_req_seq` incrémenté à l'annulation, 0 thread actif | Concurrence, annulation et `cleanup()` validés | **OK** |
| 17 | Import CSV complexe & Multi-sélection | Cellules CSV multi-lignes entre guillemets, CSV mono-colonne avec espaces, sélection spatiale multi-entités (2/3) | Cellule multi-ligne préservée, mono-colonne non scindée sur `' '`, 2/3 points cibles sélectionnés | Tout conforme | **OK** |
| 18 | Synchro Commune & Lien Maps | Extraction `@lat,lon`, `!3d!4d`, `?q=`, rejet `goo.gl`, conversion Lambert 93, synchro CP `75004`/INSEE `2A004`, filtrage strict BAN/Cadastre | Coordonnées extraites et converties, Commune/CP/INSEE synchronisés et filtrés | Tout conforme | **OK** |
| 19 | Endpoints réels (Live) | Appels HTTP réels : `geo.api.gouv.fr`, `data.geopf.fr`, `apicarto.ign.fr` (`75101`), `reverse`, `api.panoramax.xyz` | Réponses JSON valides non vides sur les 5 services (ignoré avec `--offline`) | 5/5 services répondent sans erreur | **OK** |

---

## 3. Commandes exactes pour rejouer les tests

```powershell
# Environnement QGIS 3.x (Qt 5) — suite complète (live inclus)
$env:QGIS_PREFIX_PATH="C:\Program Files\QGIS 3.40.5\apps\qgis-ltr"
& "C:\Program Files\QGIS 3.40.5\bin\python-qgis-ltr.bat" "tests\test_geoban_france.py"

# Mode hors-ligne (ignore uniquement test_18_live_endpoints_smoke)
& "C:\Program Files\QGIS 3.40.5\bin\python-qgis-ltr.bat" "tests\test_geoban_france.py" --offline

# Environnement QGIS 3.44.11 (Qt 5)
$env:QGIS_PREFIX_PATH="C:\Program Files\QGIS 3.44.11\apps\qgis-ltr"
& "C:\Program Files\QGIS 3.44.11\bin\python-qgis-ltr.bat" "tests\test_geoban_france.py"

# Environnement QGIS 4.2.0 (Qt 6)
$env:QGIS_PREFIX_PATH="C:\Program Files\QGIS 4.2.0\apps\qgis"
& "C:\Program Files\QGIS 4.2.0\bin\python-qgis.bat" "tests\test_geoban_france.py"
```
