# GeoBan France

**GeoBan France** est une extension QGIS permettant la recherche instantanée d'adresses en France via la **Géoplateforme IGN / Base Adresse Nationale (BAN)**, la consultation des parcelles cadastrales via **IGN APICarto**, l'import/géocodage CSV et Excel, la conversion de coordonnées et la production cartographique A4.

## Informations générales

- **Version** : 1.4.0
- **Compatibilité** : QGIS 3.0 à 4.99 (Qt 5 / PyQt5 et Qt 6 / PyQt6)
- **Auteur** : JOUINI Mohamed Wael
- **Contact** : mohamed.wael.jouini@gmail.com
- **Dépôt** : https://github.com/mwjouini/GeoBan-France
- **Licence** : GNU General Public License v2.0 or later (`GPL-2.0-or-later`)

## Fonctionnalités

### Recherche d'adresses et de parcelles
- **BAN (Adresse)** : recherche d'adresses, voies, lieux-dits/hameaux et communes avec suggestions et remplissage automatique croisé **Commune / Code postal / Code INSEE** (via Géoplateforme IGN et `geo.api.gouv.fr`) et filtrage strict sur la commune choisie.
- **IGN (Cadastre)** : recherche de parcelles par identifiant (Commune, Code postal, Code INSEE, préfixe, section, numéro avec arrondissements de Paris, Lyon, Marseille, Corse `2A`/`2B` et DROM-COM `97x`), ou par adresse / lieu-dit restreints à la commune filtrée.
- **Filtre QGIS Locator** : recherche rapide depuis la barre globale de QGIS avec le préfixe `ban <adresse>` (respecte le niveau d'échelle configuré dans **Paramètres**).

### Outils SIG, coordonnées et impression
- **Mesures géométriques** : affichage automatique de la position métrique (Lambert 93 ou UTM local Outre-mer) pour les points, et de la surface (m² / ha) + périmètre (m) sur ellipsoïde GRS80 pour les polygones.
- **Zone tampon (Buffer)** : génération de zones de voisinage en couche mémoire dans un SCR métrique adapté (métropole et DROM-COM).
- **Sélection spatiale** : sélection des entités d'une couche vectorielle active à l'aide d'un moteur géométrique préparé (simple ou multi-sélection).
- **Mise en page A4 paysage** : création d'un composeur prêt à imprimer avec carte (au SCR du projet), titre, légende, flèche Nord, barre d'échelle adaptative et cartouche de sources.
- **Signets spatiaux** : enregistrement rapide de l'emprise courante dans les signets QGIS.

### Coordonnées et Import CSV / Excel
- **Onglet Coordonnées** : extraction directe des coordonnées GPS en collant un **lien Google Maps** (et conversion immédiate), placement animé sur la carte avec détection automatique WGS 84 / Lambert 93 (alerte d'inversion Lat/Lon), et conversion vers n'importe quel SCR QGIS.
- **Onglet Import** :
  - **Mode Coordonnées X/Y** : lecture de fichiers CSV (`UTF-8 BOM`, `UTF-8`, `CP1252`, `Latin-1`, cellules multi-lignes, colonne unique) et Excel multi-feuilles (`.xlsx`, `.xls`).
  - **Mode Géocodage d'adresses en lot** : géocodage asynchrone annulable avec barre de progression et création de couche mémoire géolocalisée.

### Identification, Street View et Panoramax
- **Géocodage inverse interactif** : clic sur la carte affichant simultanément l'adresse BAN la plus proche et la parcelle cadastrale IGN.
- **Panoramax (IGN / OSM)** : ouverture de la visionneuse ouverte et libre aux coordonnées de la rue/photo la plus proche.
- **Google Street View & Itinéraire** : ouverture de Street View et d'un itinéraire Google Maps. *(Avertissement : la couche de tuiles bleues de couverture utilise un flux tiers non officiel susceptible d'évoluer.)*

### Exports
- **Couche mémoire QGIS** (séparation automatique par type géométrique en cas de sélection mixte), **CSV** (UTF-8 avec BOM et protection contre l'injection de formules CWE-1236), **KML** (Google Earth, avec nommage des entités et séparation par type si mixte), **GeoJSON** et coordonnées dans le presse-papiers.

## Exemples rapides d'utilisation

- **Paris / Lyon / Marseille (Cadastre)** : saisissez le code d'arrondissement `75101`, `69383` ou `13208` dans le champ INSEE — il est automatiquement converti pour APICarto (`code_insee` + `code_arr`).
- **Corse et DROM-COM** : codes `2A004`, `2B033`, `97105`, `97209`, `97302`, `97411`, `97608` pris en charge nativement avec calcul automatique de zones tampons en UTM local (`EPSG:5490`, `EPSG:2972`, `EPSG:2975`, `EPSG:4471`, etc.).
- **Barre globale QGIS (Locator)** : tapez `ban 8 rue de rivoli paris` puis double-cliquez sur le résultat pour centrer la carte au zoom configuré.
- **Import CSV / géocodage en lot** : importez un CSV séparé par `;` issu d'Excel France (`CP1252` ou `UTF-8 BOM`), choisissez « Géocoder une colonne d'adresses (via API BAN) » puis associez éventuellement la colonne Code postal / Commune.

## Installation & empaquetage

1. Téléchargez ou générez l'archive ZIP contenant uniquement le dossier racine `geoban_france/` (fichiers `.py`, `.ui`, `.png`, `metadata.txt`, `LICENSE`, `README.md`, en excluant `tests/`, `.git/`, `*.zip` et les dossiers historiques `v*/`, avec séparateurs POSIX `/`).
2. Dans QGIS, ouvrez **Extensions > Gérer/Installer les extensions**.
3. Sélectionnez **Installer depuis un fichier ZIP** puis choisissez l'archive.
4. Activez **GeoBan France** dans l'onglet **Installées**.

## Exécution des tests

```powershell
# Suite complète sous QGIS 3.x (Qt 5) — inclut les tests réseau live
& "C:\Program Files\QGIS 3.40.5\bin\python-qgis-ltr.bat" tests\test_geoban_france.py

# Mode hors-ligne (ignore uniquement le test réseau test_18_live_endpoints_smoke)
& "C:\Program Files\QGIS 3.40.5\bin\python-qgis-ltr.bat" tests\test_geoban_france.py --offline

# Suite complète sous QGIS 4.x (Qt 6)
& "C:\Program Files\QGIS 4.2.0\bin\python-qgis.bat" tests\test_geoban_france.py
```

## Dépannage

- **Aucune réponse réseau / erreur proxy** : le plugin utilise `QgsBlockingNetworkRequest` et respecte automatiquement les paramètres réseau, proxys et certificats configurés dans QGIS (**Préférences > Options > Réseau**).
- **Erreur HTTP 429 (Trop de requêtes)** : la Géoplateforme IGN limite la cadence des appels ; attendez quelques secondes avant de relancer, ou réduisez la taille du lot CSV à géocoder.
- **Lecture Excel `.xlsx` / `.xls` impossible** : le chargement Excel s'appuie sur le pilote GDAL/OGR de votre installation QGIS. Si votre distribution n'inclut pas le pilote XLSX/XLS, enregistrez votre classeur au format **CSV UTF-8** ou **CSV (séparateur : point-virgule)** avant l'import.
- **Accents illisibles dans un CSV Excel** : utilisez l'onglet **Import**, qui tente automatiquement `utf-8-sig`, `utf-8`, `cp1252` et `latin-1`.

## Pilotage, audit et publication

- [PLAN_MAINTENANCE.md](PLAN_MAINTENANCE.md) : plan de maintenance en 7 jalons, critères mesurables et preuves de validation.
- [RAPPORT_AUDIT.md](RAPPORT_AUDIT.md) et [RAPPORT_TESTS.md](RAPPORT_TESTS.md) : audit complet, durcissement et couverture de tests Qt5/Qt6.
- [CHECKLIST_PUBLICATION.md](CHECKLIST_PUBLICATION.md) : liste de contrôle avant création du ZIP et publication.
- [CHANGELOG.md](CHANGELOG.md) et [ROADMAP.md](ROADMAP.md) : journal des versions et feuille de route.
