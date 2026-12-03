# Journal des modifications (CHANGELOG)

Toutes les modifications notables de **GeoBan France** sont documentées dans ce fichier.

## [1.4.0] - 2026-12-01

### Added
- Migration principale vers l'API **IGN Géoplateforme** (`https://data.geopf.fr/geocodage/`) avec repli automatique transparent vers `https://api-adresse.data.gouv.fr/`.
- Cache mémoire LRU borné (256 entrées, TTL 5 minutes) dans `api_client.py` pour accélérer les requêtes répétées et réduire les risques de HTTP 429.
- Intégration de la visionneuse libre **Panoramax (IGN / OSM)** dans la barre d'actions, dans l'onglet **Identifier** et via recalage asynchrone (`StreetSnapThread`).
- Résolution et suggestions croisées **Commune / Code postal / Code INSEE** (via `geo.api.gouv.fr` + Géoplateforme IGN, `CommuneLookupThread`) dans **BAN (Adresse)** et **IGN (Cadastre)** avec filtrage strict des adresses et parcelles.
- Extraction directe des coordonnées WGS 84 depuis un **lien Google Maps** (`extract_coords_from_google_maps_url`) dans l'onglet **Coordonnées** avec conversion automatique vers le SCR cible.
- Nouvel onglet **Aide** intégré directement dans le dialogue.
- Nouveau mode **Géocodage d'adresses en lot** dans l'onglet **Import** avec barre de progression, annulation `QgsFeedback` et export en couche mémoire `EPSG:4326`.
- Prise en charge des feuilles Excel multiples (`subLayers()`) dans l'onglet **Import**.
- Prise en charge automatique des arrondissements de **Paris, Lyon et Marseille** (`code_arr`) et validation INSEE métropole + Corse (`2A`/`2B`) + DROM-COM dans `api_client.py`.
- Sélection automatique du SCR métrique local pour les **DROM-COM** (Guadeloupe, Martinique, Guyane, La Réunion, Mayotte, Saint-Pierre-et-Miquelon) lors des mesures et zones tampons.
- Alerte automatique d'inversion potentielle Latitude/Longitude dans l'onglet **Coordonnées**.
- Suite de tests automatisés complète `tests/test_geoban_france.py` compatible QGIS 3.x (Qt 5) et QGIS 4.x (Qt 6).

### Changed
- Réorganisation logique des 8 onglets visibles d'un seul coup d'œil (`resize(980, 660)`, `setUsesScrollButtons(False)`, suppression de l'onglet `Historique` inutile) et mise sur 2 rangées de la barre d'actions inférieure, rendant le bouton **Exporter KML** visible et accessible.
- Remplacement des appels `thread.quit(); thread.wait()` bloquants par un système de canaux asynchrones annulables par `QgsFeedback` et identifiant de requête (`_start_channel_thread`), y compris sur la progression du géocodage en lot (`progress(req_id, current, total)`).
- Renommage du signal `finished` des `QThread` en `results_ready` pour éviter le masquage du signal natif `QThread.finished()`.
- Unification du client réseau du filtre Locator (`ban_locator_filter.py`) sur `QgsBlockingNetworkRequest` (respect des proxys et certificats QGIS), lecture du zoom paramétré dans `QSettings` et traduction française des types BAN.
- Calcul des surfaces et périmètres via `QgsDistanceArea` sur WGS 84 + ellipsoïde `GRS80` et zone UTM bornée `[1, 60]`.
- Sélection spatiale multi-entités optimisée via `QgsGeometryEngine.prepareGeometry()` + `unaryUnion` et garde `isEmpty()` après `makeValid()`.
- Séparation automatique par type géométrique en export KML mixte (avec `NameField=Label`), prise en charge `MultiPolygon` et propagation du SCR du canevas sur la carte de mise en page (`map_item.setCrs`).
- Harmonisation complète de l'ergonomie et accessibilité : titre de fenêtre unifié, infobulles dynamiques, `<buddy>` sur les champs Cadastre, `<tabstops>` incluant `banTypeCombo` et la barre inférieure, indicateur d'opacité en `%`, préfixe d'échelle `1 / ` et onglet **Aide** enrichi.
- Normalisation des géométries GeoJSON via le helper unique `geojson_to_qgs_geometry`.

### Fixed
- Compatibilité intégrale **QGIS 4.x / Qt 6** : import de `QAction` depuis `QtGui` avec repli `QtWidgets`, `make_qgs_field` (`QMetaType.Type`), comparaisons `QgsWkbTypes.GeometryType`, `Qgis.MessageLevel` pour `pushMessage()`, `QgsLocatorFilter.Flag.FlagFast` et `QgsVectorFileWriter.writeAsVectorFormatV3`.
- Nettoyage complet dans `cleanup()`, `reject()` (bouton **Fermer**) et `RechercheFrance.unload()` : arrêt des timers, annulation des threads, retrait des outils carte et suppression des repères/rubber bands sans fuite ni crash.
- Suppression du conflit d'index d'onglet `6` (`Identifier` vs `historyListWidget` caché).
- Correction du filtre section cadastre qui s'appliquait à tort en modes Adresse et Lieu-dit, ainsi que la correspondance `A` / `0A` et l'activation du bouton de recherche en modes 1 et 2.
- Correction de l'encodage à l'import CSV (`utf-8-sig`, `utf-8`, `cp1252`, `latin-1`), des cellules CSV multi-lignes (`io.StringIO`), des fichiers mono-colonne contenant des espaces, du décalage de colonnes en cas d'en-tête vide, et du faux positif des colonnes `'e'`/`'n'`.
- Correction du filtrage `_req_seq` lors de l'annulation du géocodage en lot (`cancel_batch_geocode`) et protection stricte de `get_selected_items()` contre toute fuite entre onglets (dont `Historique`).
- Correction du crash `AttributeError` lorsque la sélection inclut un item de statut sans données (`Qt_NoItemFlags` + garde stricte).
- Restauration du texte du bouton `activateIdentifierButton` à la désactivation de l'outil carte, branchement de `identifier_open_street_view`, suppression de `setCenter()` dans `dynaLocationMarker.paint()`, marge `boundingRect()`, rafraîchissement `on_color_changed()` et restauration de l'opacité nominale à l'arrêt de `animate_polygon()`.
- Déplacement de `get_nearest_street_coords` dans `StreetSnapThread` asynchrone pour supprimer le gel de l'interface QGIS.

### Security
- Validation stricte HTTPS + liste blanche d'hôtes autorisés réduite aux 4 services actifs dans `safe_urlopen`, rejet des URL avec identifiants ou port non-443, politique `ManualRedirectPolicy` avec contrôle post-réponse de `reply.url()`, absence de repli sur HTTP 400/429 (`NonRetryableAPIError`) et application du `timeout` via `setTransferTimeout()`.
- Protection de l'export CSV contre l'injection de formules (CWE-1236) et écriture en `utf-8-sig` avec colonnes triées.
- Forçage du mode `Qt.PlainText` sur `detailsLabel` pour prévenir toute interprétation HTML involontaire.
- Utilisation systématique d'encodage URL (`urllib.parse.urlencode`) et validation numérique des coordonnées pour les liens externes.

### Docs
- Texte intégral complet de la licence **GNU GPL v2.0** restauré dans `LICENSE` et déclaration `license=GPL-2.0-or-later` ajoutée dans `metadata.txt`.
- Correction des imprécisions du changelog v1.2 dans `metadata.txt`, mise à jour complète de `README.md` et rédaction de `PLAN_MAINTENANCE.md`, `CHECKLIST_PUBLICATION.md`, `RAPPORT_AUDIT.md`, `RAPPORT_TESTS.md` et `ROADMAP.md`.

## [1.3] - 2026-09-01

### Fixed
- Correction de `AttributeError: QgsMessageLog.INFO / Qgis.MessageLevel.Info` et premiers ajustements de compatibilité QGIS 3.x / 4.x.

## [1.2] - 2026-08-14

### Added
- Onglets **Import** (coordonnées X/Y CSV/Excel) et **Coordonnées** (placement et conversion de SCR).
- Couverture et clic direct **Google Street View**, filtre BAN par type de lieu et recherche Cadastre par adresse/lieu-dit.

## [1.0.0] - 2026-07-28

### Added
- Version initiale : recherche BAN, recherche cadastrale APICarto, géocodage inverse, zone tampon, sélection spatiale, mise en page A4, signets, exports et filtre Locator.
