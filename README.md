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
- **BAN (Adresse)** : recherche d'adresses, voies, lieux-dits/hameaux et communes avec autocomplétion, filtrage par type de lieu, code postal et code INSEE commune.
- **IGN (Cadastre)** : recherche de parcelles par identifiant (INSEE, préfixe, section, numéro avec prise en charge automatique des arrondissements de Paris, Lyon et Marseille ainsi que la Corse `2A`/`2B` et les DROM-COM `97x`), par adresse ou par lieu-dit.
- **Filtre QGIS Locator** : recherche rapide depuis la barre globale de QGIS avec le préfixe `ban <adresse>`.

### Outils SIG, coordonnées et impression
- **Mesures géométriques** : affichage automatique de la position métrique (Lambert 93 ou UTM local Outre-mer) pour les points, et de la surface (m² / ha) + périmètre (m) sur ellipsoïde GRS80 pour les polygones.
- **Zone tampon (Buffer)** : génération de zones de voisinage en couche mémoire dans un SCR métrique adapté (métropole et DROM-COM).
- **Sélection spatiale** : sélection des entités d'une couche vectorielle active à l'aide d'un moteur géométrique préparé.
- **Mise en page A4 paysage** : création d'un composeur prêt à imprimer avec carte, titre, légende, flèche Nord, barre d'échelle adaptative et cartouche de sources.
- **Signets spatiaux & Historique** : création de signets QGIS et consultation des dernières recherches dans l'onglet dédié **Historique**.

### Coordonnées et Import CSV / Excel
- **Onglet Coordonnées** : placement animé sur la carte avec détection automatique WGS 84 / Lambert 93 (et alerte en cas d'inversion Lat/Lon), plus conversion vers n'importe quel SCR QGIS.
- **Onglet Import** :
  - **Mode Coordonnées X/Y** : lecture de fichiers CSV (`UTF-8 BOM`, `UTF-8`, `CP1252`, `Latin-1`, détection multi-lignes du séparateur) et Excel multi-feuilles (`.xlsx`, `.xls`).
  - **Mode Géocodage d'adresses en lot** : géocodage asynchrone annulable avec barre de progression et création de couche mémoire géolocalisée.

### Identification, Street View et Panoramax
- **Géocodage inverse interactif** : clic sur la carte affichant simultanément l'adresse BAN la plus proche et la parcelle cadastrale IGN.
- **Panoramax (IGN / OSM)** : ouverture de la visionneuse ouverte et libre aux coordonnées de la rue/photo la plus proche.
- **Google Street View & Itinéraire** : ouverture de Street View et d'un itinéraire Google Maps. *(Avertissement : la couche de tuiles bleues de couverture utilise un flux tiers non officiel susceptible d'évoluer.)*

### Exports
- **Couche mémoire QGIS** (séparation automatique par type de géométrie si sélection mixte), **CSV** (UTF-8 avec BOM et protection contre l'injection de formules), **KML** (Google Earth), **GeoJSON** et coordonnées dans le presse-papiers.

## Installation

1. Téléchargez ou générez l'archive ZIP contenant le dossier `geoban_france/`.
2. Dans QGIS, ouvrez **Extensions > Gérer/Installer les extensions**.
3. Sélectionnez **Installer depuis un fichier ZIP** puis choisissez l'archive.
4. Activez **GeoBan France** dans l'onglet **Installées**.

## Exécution des tests

```powershell
# Sous QGIS 3.x (Qt 5)
& "C:\Program Files\QGIS 3.40.5\bin\python-qgis-ltr.bat" tests\test_geoban_france.py

# Sous QGIS 4.x (Qt 6)
& "C:\Program Files\QGIS 4.2.0\bin\python-qgis.bat" tests\test_geoban_france.py
```

## Dépannage

- **Aucune réponse réseau / erreur proxy** : le plugin utilise `QgsBlockingNetworkRequest` et respecte automatiquement les paramètres réseau, proxys et certificats configurés dans QGIS (**Préférences > Options > Réseau**).
- **Parcelle introuvable à Paris / Lyon / Marseille** : saisissez librement le code d'arrondissement (ex. `75101`), le plugin le convertit automatiquement pour APICarto (`code_insee=75056` + `code_arr=101`).
- **Accents illisibles dans un CSV Excel** : utilisez l'onglet **Import**, qui détecte automatiquement l'encodage `CP1252` (Excel France) et `UTF-8 BOM`.

## Historique et feuille de route

- Voir [CHANGELOG.md](CHANGELOG.md) pour le détail des évolutions.
- Voir [ROADMAP.md](ROADMAP.md) pour les prochaines évolutions planifiées.
- Voir [RAPPORT_AUDIT.md](RAPPORT_AUDIT.md) et [RAPPORT_TESTS.md](RAPPORT_TESTS.md) pour l'audit complet et la couverture de tests.
