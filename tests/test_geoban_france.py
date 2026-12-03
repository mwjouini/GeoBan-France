# -*- coding: utf-8 -*-
"""
GeoBan France - Suite de tests automatisés (unitaires, intégration, UI, sécurité, Qt5/Qt6)
Auteur : JOUINI Mohamed Wael
Licence : GNU GPL v2.0 or later
"""

import json
import os
import py_compile
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)

from qgis.PyQt.QtCore import QEventLoop, QPoint, QSettings, QT_VERSION_STR, QTimer, Qt
from qgis.PyQt.QtWidgets import QFileDialog, QInputDialog, QListWidgetItem, QMainWindow
from qgis.core import (
    QgsApplication,
    QgsBlockingNetworkRequest,
    QgsCoordinateReferenceSystem,
    QgsFeature,
    QgsFeedback,
    QgsGeometry,
    QgsLocatorContext,
    QgsPointXY,
    QgsProject,
    QgsVectorLayer,
)
from qgis.gui import QgsMapCanvas

QgsApplication.setPrefixPath(os.environ.get("QGIS_PREFIX_PATH", ""), True)
_QGS_APP = QgsApplication([], False)
_QGS_APP.initQgis()

USER_ROLE = getattr(getattr(Qt, 'ItemDataRole', Qt), 'UserRole', 32)
NO_FLAGS = getattr(getattr(Qt, 'ItemFlag', Qt), 'NoItemFlags', 0)


class MockInterface:
    """Faux iface QGIS minimaliste pour les tests hors interface complète."""

    def __init__(self, canvas, main_win):
        self._canvas = canvas
        self._main = main_win
        self.message_bar = MagicMock()
        self.menu_actions = []
        self.toolbar_actions = []
        self.locator_filters = []
        self._active_layer = None
        self.opened_layouts = []

    def mainWindow(self):
        return self._main

    def mapCanvas(self):
        return self._canvas

    def messageBar(self):
        return self.message_bar

    def addPluginToMenu(self, menu, action):
        self.menu_actions.append((menu, action))

    def removePluginMenu(self, menu, action):
        pass

    def addToolBarIcon(self, action):
        self.toolbar_actions.append(action)

    def removeToolBarIcon(self, action):
        pass

    def registerLocatorFilter(self, flt):
        self.locator_filters.append(flt)

    def deregisterLocatorFilter(self, flt):
        if flt in self.locator_filters:
            self.locator_filters.remove(flt)

    def activeLayer(self):
        return self._active_layer

    def openLayoutDesigner(self, layout):
        self.opened_layouts.append(layout)


SAMPLE_BAN_FEATURE = {
    "type": "Feature",
    "geometry": {"type": "Point", "coordinates": [2.3522, 48.8566]},
    "properties": {
        "id": "75104_8207_00008",
        "label": "8 Rue de Rivoli 75004 Paris",
        "context": "75, Paris, Île-de-France",
        "postcode": "75004",
        "citycode": "75104",
        "city": "Paris",
        "type": "housenumber",
        "distance": 4,
    },
}

SAMPLE_CADASTRE_FEATURE = {
    "type": "Feature",
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[2.3520, 48.8565], [2.3525, 48.8565], [2.3525, 48.8568], [2.3520, 48.8568], [2.3520, 48.8565]]],
    },
    "properties": {
        "id": "75056104AB0012",
        "code_insee": "75056",
        "code_dep": "75",
        "code_com": "056",
        "com_abs": "104",
        "section": "AB",
        "numero": "0012",
        "contenance": 450,
    },
}


class GeoBanFranceTestSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main_win = QMainWindow()
        cls.canvas = QgsMapCanvas()
        cls.canvas.setDestinationCrs(QgsCoordinateReferenceSystem("EPSG:2154"))
        cls.iface = MockInterface(cls.canvas, cls.main_win)

    def setUp(self):
        QgsProject.instance().clear()
        self.iface.message_bar.reset_mock()
        self.iface._active_layer = None

    def test_01_compilation_all_python_files(self):
        """Compile tous les fichiers Python actifs du plugin sans erreur de syntaxe."""
        for fname in ("__init__.py", "recherche_france.py", "api_client.py", "ban_locator_filter.py", "recherche_dialog.py"):
            py_compile.compile(os.path.join(PLUGIN_DIR, fname), doraise=True)

    def test_02_plugin_lifecycle_init_and_unload(self):
        """Vérifie initGui, ouverture dialogue, bascule Street View sans dialogue et unload propre."""
        import __init__ as plugin_init
        plugin = plugin_init.classFactory(self.iface)
        plugin.initGui()
        self.assertEqual(len(self.iface.menu_actions), 3)
        self.assertEqual(len(self.iface.locator_filters), 1)
        with patch("recherche_dialog.QgsRasterLayer") as mock_rlayer:
            mock_rlayer.return_value.isValid.return_value = False
            plugin.toggle_sv_layer()
            self.assertIsNone(plugin.dialog)
        plugin.run()
        self.assertIsNotNone(plugin.dialog)
        plugin.unload()
        self.assertIsNone(plugin.dialog)
        self.assertEqual(len(self.iface.locator_filters), 0)

    def test_03_dialog_tabs_and_kml_visibility(self):
        """Vérifie les 8 onglets visibles, le bouton KML, l'absence d'Historique et les nouveaux champs."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)
        titles = [dlg.tabWidget.tabText(i) for i in range(dlg.tabWidget.count())]
        self.assertEqual(
            titles,
            ["BAN (Adresse)", "IGN (Cadastre)", "Outils SIG", "Coordonnées", "Import", "Identifier", "Paramètres", "Aide"],
        )
        self.assertFalse(hasattr(dlg, "history_tab"))
        self.assertFalse(dlg.tabWidget.usesScrollButtons())
        self.assertGreaterEqual(dlg.width(), 920)
        self.assertNotEqual(dlg.extra_buttons_layout.indexOf(dlg.exportKmlButton), -1)
        self.assertTrue(hasattr(dlg, "communeLineEdit"))
        self.assertTrue(hasattr(dlg, "cadastreCommuneLineEdit"))
        self.assertTrue(hasattr(dlg, "cadastrePostcodeLineEdit"))
        self.assertTrue(hasattr(dlg, "gmapsUrlLineEdit"))
        self.assertTrue(hasattr(dlg, "gmapsExtractButton"))
        self.assertTrue(hasattr(dlg, "panoramaxButton"))
        self.assertTrue(hasattr(dlg, "identifierStreetViewButton"))
        self.assertTrue(hasattr(dlg, "identifierPanoramaxButton"))
        dlg.close()

    def test_04_url_validation_and_cache(self):
        """Vérifie le rejet des schémas/hôtes non autorisés et le cache mémoire LRU/TTL."""
        from api_client import _validate_https_url, clear_api_cache, fetch_json_checked
        with self.assertRaises(ValueError):
            _validate_https_url("http://data.geopf.fr/geocodage/search?q=paris")
        with self.assertRaises(ValueError):
            _validate_https_url("file:///etc/passwd")
        with self.assertRaises(ValueError):
            _validate_https_url("https://evil.example.com/test")
        _validate_https_url("https://data.geopf.fr/geocodage/search?q=paris")
        _validate_https_url("https://apicarto.ign.fr/api/cadastre/parcelle")

        clear_api_cache()
        from api_client import _API_CACHE
        _API_CACHE.set("https://data.geopf.fr/geocodage/search?q=cache", '{"features": []}')
        self.assertEqual(_API_CACHE.get("https://data.geopf.fr/geocodage/search?q=cache"), '{"features": []}')
        clear_api_cache()
        self.assertIsNone(_API_CACHE.get("https://data.geopf.fr/geocodage/search?q=cache"))
        with patch("api_client.safe_urlopen", return_value="invalid-json") as _:
            with self.assertRaises(ValueError):
                fetch_json_checked("https://data.geopf.fr/geocodage/search?q=test")

    def test_05_plm_and_insee_normalization(self):
        """Vérifie la validation INSEE (métropole, Corse 2A/2B, DOM) et le mapping PLM APICarto."""
        from api_client import build_cadastre_params, normalize_insee_and_arr
        self.assertEqual(normalize_insee_and_arr("75101"), ("75056", "101"))
        self.assertEqual(normalize_insee_and_arr("69383"), ("69123", "383"))
        self.assertEqual(normalize_insee_and_arr("13208"), ("13055", "208"))
        self.assertEqual(normalize_insee_and_arr("2a004"), ("2A004", ""))
        self.assertEqual(normalize_insee_and_arr("97105"), ("97105", ""))
        with self.assertRaises(ValueError):
            normalize_insee_and_arr("ABC")

        params = build_cadastre_params(code_insee="75104", prefixe="ZB", numero="12")
        self.assertEqual(params["code_insee"], "75056")
        self.assertEqual(params["code_arr"], "104")
        self.assertEqual(params["section"], "ZB")
        self.assertEqual(params["numero"], "0012")

    def test_06_ban_fallback_on_primary_failure(self):
        """Vérifie le basculement automatique sur l'API BAN historique si data.geopf.fr échoue."""
        from api_client import fetch_geocodage_features

        def fake_fetch(url, timeout=10000, feedback=None, force_refresh=False):
            if "data.geopf.fr" in url:
                raise RuntimeError("Erreur HTTP 503")
            return {"type": "FeatureCollection", "features": [SAMPLE_BAN_FEATURE]}

        with patch("api_client.fetch_json_checked", side_effect=fake_fetch):
            feats = fetch_geocodage_features("search", {"q": "8 rue de rivoli"})
        self.assertEqual(len(feats), 1)
        self.assertEqual(feats[0]["properties"]["postcode"], "75004")

    def test_07_ban_and_cadastre_ui_edge_cases(self):
        """Vérifie saisie < 3 car., statut non sélectionnable et absence de fuite de filtre section en mode Adresse."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)

        # Requête trop courte
        dlg.searchLineEdit.setText("ab")
        dlg.perform_search_ban()
        self.assertEqual(dlg.resultsListWidget.item(0).flags(), NO_FLAGS)

        # Résultat vide -> non sélectionnable
        dlg.on_ban_search_finished([])
        self.assertEqual(dlg.resultsListWidget.item(0).flags(), NO_FLAGS)
        self.assertFalse(dlg.zoomButton.isEnabled())

        # Cadastre mode Adresse avec section remplie -> ne doit pas filtrer !
        dlg.cadastreSearchModeCombo.setCurrentIndex(1)
        dlg.sectionLineEdit.setText("ZZ")
        dlg.on_cadastre_search_finished([SAMPLE_CADASTRE_FEATURE])
        self.assertEqual(dlg.cadastreListWidget.count(), 1)
        self.assertIn("75056104AB0012", dlg.cadastreListWidget.item(0).text())

        # Mode Identifiant avec section 'A' vs '0A'
        dlg.cadastreSearchModeCombo.setCurrentIndex(0)
        dlg.sectionLineEdit.setText("A")
        dlg.prefixeLineEdit.clear()
        feat_0a = json.loads(json.dumps(SAMPLE_CADASTRE_FEATURE))
        feat_0a["properties"]["section"] = "0A"
        dlg.on_cadastre_search_finished([feat_0a])
        self.assertEqual(dlg.cadastreListWidget.count(), 1)
        dlg.close()

    def test_08_tab_isolation_and_last_selection_for_tools(self):
        """Vérifie l'isolation entre onglets BAN/Cadastre et le ciblage par Outils SIG."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)

        item_addr = QListWidgetItem("8 Rue de Rivoli")
        item_addr.setData(USER_ROLE, SAMPLE_BAN_FEATURE)
        dlg.resultsListWidget.addItem(item_addr)
        item_addr.setSelected(True)

        item_cad = QListWidgetItem("Parcelle AB 12")
        item_cad.setData(USER_ROLE, SAMPLE_CADASTRE_FEATURE)
        dlg.cadastreListWidget.addItem(item_cad)
        item_cad.setSelected(True)
        dlg._last_search_list = dlg.cadastreListWidget

        dlg.tabWidget.setCurrentWidget(dlg.outils_tab)
        selected = dlg.get_selected_items()
        self.assertEqual(selected[0].text(), "Parcelle AB 12")

        dlg.tabWidget.setCurrentWidget(dlg.tabBAN)
        self.assertEqual(dlg.get_selected_items()[0].text(), "8 Rue de Rivoli")

        item_addr.setSelected(False)
        self.assertEqual(dlg.get_selected_items(), [])
        dlg.close()

    def test_09_zoom_markers_reject_cleanup_and_poly_stats(self):
        """Vérifie marqueur point, rubber band polygone, mesures ellipsoïde et nettoyage sur reject()."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)

        item_pt = QListWidgetItem("Adresse test")
        item_pt.setData(USER_ROLE, SAMPLE_BAN_FEATURE)
        dlg.resultsListWidget.addItem(item_pt)
        item_pt.setSelected(True)
        dlg.on_selection_changed()
        self.assertIn("EPSG:2154", dlg.geomStatsLabel.text())

        dlg.zoom_to_selected()
        self.assertEqual(len(dlg.markers), 1)

        # Fermeture par bouton Fermer (reject) -> doit nettoyer les repères
        dlg.closeButton.click()
        self.assertEqual(len(dlg.markers), 0)

        # Polygone + DROM-COM (Guadeloupe)
        drom_poly = json.loads(json.dumps(SAMPLE_CADASTRE_FEATURE))
        drom_poly["geometry"]["coordinates"] = [[[-61.55, 16.24], [-61.549, 16.24], [-61.549, 16.241], [-61.55, 16.241], [-61.55, 16.24]]]
        item_poly = QListWidgetItem("Parcelle 971")
        item_poly.setData(USER_ROLE, drom_poly)
        dlg.cadastreListWidget.addItem(item_poly)
        item_poly.setSelected(True)
        dlg.tabWidget.setCurrentWidget(dlg.tabCadastre)
        dlg.on_selection_changed()
        self.assertIn("Surface :", dlg.geomStatsLabel.text())
        dlg.generate_buffer()
        buf_layers = QgsProject.instance().mapLayersByName("Périmètre 50 m - GeoBan")
        self.assertTrue(buf_layers)
        self.assertEqual(buf_layers[0].crs().authid(), "EPSG:5490")
        dlg.close()

    def test_10_exports_csv_security_kml_and_layer(self):
        """Vérifie export CSV (CWE-1236, BOM, label cadastre), export KML et export couche mémoire mixte."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)

        evil_cad = json.loads(json.dumps(SAMPLE_CADASTRE_FEATURE))
        evil_cad["properties"]["nom_com"] = '=HYPERLINK("http://evil","x")'
        evil_cad["properties"]["null_field"] = None

        item_cad = QListWidgetItem("Parcelle 75056104AB0012")
        item_cad.setData(USER_ROLE, evil_cad)
        item_bad = QListWidgetItem("Aucun résultat trouvé.")
        item_bad.setFlags(NO_FLAGS)

        dlg.cadastreListWidget.addItem(item_cad)
        dlg.cadastreListWidget.addItem(item_bad)
        item_cad.setSelected(True)
        dlg.tabWidget.setCurrentWidget(dlg.tabCadastre)

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "export.csv")
            with patch.object(QFileDialog, "getSaveFileName", return_value=(csv_path, "CSV")):
                dlg.export_csv()
            with open(csv_path, "r", encoding="utf-8-sig") as fh:
                content = fh.read()
            self.assertIn("Parcelle 75056104AB0012", content)
            self.assertNotIn(",Inconnu,", content)
            self.assertIn("'=HYPERLINK", content)

            kml_path = os.path.join(tmp, "export.kml")
            with patch.object(QFileDialog, "getSaveFileName", return_value=(kml_path, "KML")):
                dlg.export_kml()
            self.assertTrue(os.path.exists(kml_path))

            dlg.export_to_layer()
            self.assertTrue(QgsProject.instance().mapLayersByName("Parcelle GeoBan"))

            # Sélection mixte Point + MultiPolygone depuis BAN -> deux KML + deux couches
            item_pt = QListWidgetItem("8 Rue de Rivoli")
            item_pt.setData(USER_ROLE, SAMPLE_BAN_FEATURE)
            item_mp = QListWidgetItem("Parcelle AB 12")
            item_mp.setData(USER_ROLE, evil_cad)
            dlg.resultsListWidget.addItem(item_pt)
            dlg.resultsListWidget.addItem(item_mp)
            item_pt.setSelected(True)
            item_mp.setSelected(True)
            dlg.tabWidget.setCurrentWidget(dlg.tabBAN)

            mixed_kml = os.path.join(tmp, "mixed.kml")
            with patch.object(QFileDialog, "getSaveFileName", return_value=(mixed_kml, "KML")):
                dlg.export_kml()
            self.assertTrue(os.path.exists(os.path.join(tmp, "mixed_point.kml")))
            self.assertTrue(os.path.exists(os.path.join(tmp, "mixed_multipolygon.kml")))

        dlg.export_to_layer()
        self.assertTrue(QgsProject.instance().mapLayersByName("Adresse GeoBan (Point)"))
        self.assertTrue(QgsProject.instance().mapLayersByName("Adresse GeoBan (MultiPolygon)"))
        dlg.close()

    def test_11_spatial_selection_and_print_layout(self):
        """Vérifie la sélection spatiale préparée et la génération de la mise en page A4."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)

        item_cad = QListWidgetItem("Parcelle Test")
        item_cad.setData(USER_ROLE, SAMPLE_CADASTRE_FEATURE)
        dlg.cadastreListWidget.addItem(item_cad)
        item_cad.setSelected(True)
        dlg.tabWidget.setCurrentWidget(dlg.tabCadastre)

        # Couche cible : une entité dedans, une mitoyenne dehors
        target = QgsVectorLayer("Point?crs=EPSG:4326", "Cible", "memory")
        pr = target.dataProvider()
        f_in = QgsFeature()
        f_in.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(2.3522, 48.8566)))
        f_out = QgsFeature()
        f_out.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(2.352505, 48.8566)))  # à 0.35 m dehors -> ne doit PAS être sur-sélectionnée !
        pr.addFeatures([f_in, f_out])
        target.updateExtents()
        QgsProject.instance().addMapLayer(target)
        self.iface._active_layer = target

        dlg.perform_spatial_selection()
        self.assertEqual(target.selectedFeatureCount(), 1)

        dlg.create_print_layout()
        layout = QgsProject.instance().layoutManager().layoutByName("Extrait GeoBan")
        self.assertIsNotNone(layout)
        self.assertEqual(len(self.iface.opened_layouts), 1)

        with patch.object(QInputDialog, "getText", return_value=("Signet Test", True)):
            dlg.create_bookmark()
        dlg.close()

    def test_12_coordinates_inversion_warning_and_conversion(self):
        """Vérifie la détection d'inversion Lat/Lon et la conversion de SCR."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)
        dlg.coordXLineEdit.setText("48.8566")
        dlg.coordYLineEdit.setText("2.3522")
        self.assertIn("inversion", dlg.coordAutoStatusLabel.text().lower())

        dlg.coordXLineEdit.setText("2.3522")
        dlg.coordYLineEdit.setText("48.8566")
        self.assertIn("EPSG:4326", dlg.coordAutoStatusLabel.text())
        dlg.convert_coordinates()
        self.assertFalse(dlg.convertResultFrame.isHidden())
        x_l93 = float(dlg.convertResultX.text())
        self.assertGreater(x_l93, 600000)
        dlg.copy_converted_coordinates()
        dlg.place_converted_coordinates()
        self.assertIsNotNone(dlg.marker)
        dlg.close()

    def test_13_import_csv_cp1252_bom_trap_and_batch_geocode(self):
        """Vérifie l'import CP1252 (accents), UTF-8 BOM + colonne 'N', et le mode géocodage en lot."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)

        with tempfile.TemporaryDirectory() as tmp:
            # 1. CP1252 avec accents et ligne invalide + colonne vide
            cp_path = os.path.join(tmp, "adresses_cp1252.csv")
            with open(cp_path, "w", encoding="cp1252") as fh:
                fh.write("Adresse;;X;Y;N\n")
                fh.write("12 Rue de l'Église Saint-Rémy;;2,35;48,85;1\n")
                fh.write("Ligne invalide;;abc;def;2\n")
            dlg.importFilePath.setText(cp_path)
            dlg.parse_import_file(cp_path)
            self.assertEqual(dlg.importColX.currentText(), "X")
            self.assertEqual(dlg.importColY.currentText(), "Y")
            dlg.run_import_layer()
            lyr = QgsProject.instance().mapLayersByName("Import_adresses_cp1252")
            self.assertTrue(lyr)
            self.assertEqual(lyr[0].featureCount(), 1)
            feat = next(lyr[0].getFeatures())
            self.assertIn("Église", feat["Adresse"])

            # 2. UTF-8 BOM
            bom_path = os.path.join(tmp, "bom.csv")
            with open(bom_path, "w", encoding="utf-8-sig") as fh:
                fh.write("X;Y;N\n2.35;48.85;9\n")
            dlg.importFilePath.setText(bom_path)
            dlg.parse_import_file(bom_path)
            self.assertEqual(dlg.importColX.currentText(), "X")
            self.assertEqual(dlg.importColY.currentText(), "Y")

            # 3. Géocodage en lot simulé
            dlg._batch_field_names = ["Adresse"]
            dlg._batch_layer_name = "Geocode_test"
            dlg._on_batch_geocode_finished([(["8 Rue de Rivoli"], 2.3522, 48.8566, "8 Rue de Rivoli 75004 Paris", 0.95)], 0)
            geo_lyr = QgsProject.instance().mapLayersByName("Geocode_test")
            self.assertTrue(geo_lyr)
            self.assertEqual(geo_lyr[0].featureCount(), 1)

        dlg.close()

    def test_14_reverse_geocode_streetview_tool_and_locator_filter(self):
        """Vérifie identification BAN+Cadastre, outil clic Street View et filtre Locator."""
        from ban_locator_filter import BanLocatorFilter
        from recherche_dialog import DialogReverseGeocodeTool, DialogStreetViewDirectTool, RechercheDialog

        dlg = RechercheDialog(self.iface, self.main_win)
        tool = DialogReverseGeocodeTool(self.canvas, dlg)
        tool.on_finished({"ban": SAMPLE_BAN_FEATURE, "cadastre": SAMPLE_CADASTRE_FEATURE})
        txt = dlg.identifierResultText.toPlainText()
        self.assertIn("ADRESSE BAN", txt)
        self.assertIn("PARCELLE CADASTRALE", txt)
        tool.deactivate()
        self.assertIn("Activer l'outil d'identification", dlg.activateIdentifierButton.text())

        # Outil clic Street View : vérifie transformation et délégation sans réseau
        sv_tool = DialogStreetViewDirectTool(self.canvas, dlg)
        self.canvas.setDestinationCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        with patch.object(dlg, "_open_street_view_async") as mock_open:
            fake_event = MagicMock()
            fake_event.pos.return_value = QPoint(10, 10)
            sv_tool.canvasReleaseEvent(fake_event)
        mock_open.assert_called_once()
        sv_tool.deactivate()

        plugin = MagicMock()
        plugin.iface = self.iface
        settings = QSettings()
        old_zoom = settings.value("geoban/zoom_level", None)
        settings.setValue("geoban/zoom_level", 1500)
        try:
            flt = BanLocatorFilter(plugin)
            cloned = flt.clone()
            self.assertIsInstance(cloned, BanLocatorFilter)
            self.assertIsNotNone(flt.flags())

            # Requête < 3 caractères -> 0 appel API
            short_results = []
            flt.resultFetched.connect(short_results.append)
            with patch("ban_locator_filter.fetch_geocodage_features") as mock_geo:
                flt.fetchResults("ab", QgsLocatorContext(), QgsFeedback())
            mock_geo.assert_not_called()
            self.assertEqual(short_results, [])

            results = []
            flt.resultFetched.connect(results.append)
            with patch("ban_locator_filter.fetch_geocodage_features", return_value=[SAMPLE_BAN_FEATURE]):
                flt.fetchResults("8 Rue de Rivoli", QgsLocatorContext(), QgsFeedback())
            self.assertEqual(len(results), 1)
            self.assertIn("Numéro", results[0].description)
            flt.triggerResult(results[0])
        finally:
            if old_zoom is None:
                settings.remove("geoban/zoom_level")
            else:
                settings.setValue("geoban/zoom_level", old_zoom)
        dlg.close()

    def test_15_network_errors_and_security_mocks(self):
        """Vérifie safe_urlopen (HTTP 429/400 sans repli, redirection bloquée, annulation, reply=None) et UTM."""
        from api_client import (
            NonRetryableAPIError,
            RequestCancelledError,
            _validate_https_url,
            clear_api_cache,
            fetch_geocodage_features,
            safe_urlopen,
        )
        from recherche_dialog import metric_crs_for_wgs84_point

        clear_api_cache()
        # Rejet identifiants et port non-443
        with self.assertRaises(ValueError):
            _validate_https_url("https://user:pass@data.geopf.fr/geocodage/search?q=paris")
        with self.assertRaises(ValueError):
            _validate_https_url("https://data.geopf.fr:8443/geocodage/search?q=paris")

        # Borne UTM à lon=180 -> EPSG:32660 (jamais 32661)
        self.assertEqual(metric_crs_for_wgs84_point(180.0, 10.0).authid(), "EPSG:32660")

        # Annulation préalable
        fb_canceled = QgsFeedback()
        fb_canceled.cancel()
        with self.assertRaises(RequestCancelledError):
            safe_urlopen("https://data.geopf.fr/geocodage/search?q=cancel", feedback=fb_canceled)

        # HTTP 429 -> NonRetryableAPIError et AUCUN repli vers api-adresse.data.gouv.fr
        fake_reply_429 = MagicMock()
        fake_reply_429.url.return_value.toString.return_value = "https://data.geopf.fr/geocodage/search?q=rate"
        fake_reply_429.attribute.return_value = 429
        fake_req_429 = MagicMock()
        fake_req_429.get.return_value = 1
        fake_req_429.reply.return_value = fake_reply_429
        with patch("api_client.QgsBlockingNetworkRequest", return_value=fake_req_429) as mock_cls:
            with self.assertRaises(NonRetryableAPIError):
                fetch_geocodage_features("search", {"q": "rate limit test"})
            self.assertEqual(mock_cls.call_count, 1)

        # HTTP 400 -> NonRetryableAPIError sans repli
        clear_api_cache()
        fake_reply_400 = MagicMock()
        fake_reply_400.url.return_value.toString.return_value = "https://data.geopf.fr/geocodage/search?q=bad"
        fake_reply_400.attribute.return_value = 400
        fake_req_400 = MagicMock()
        fake_req_400.get.return_value = 1
        fake_req_400.reply.return_value = fake_reply_400
        with patch("api_client.QgsBlockingNetworkRequest", return_value=fake_req_400) as mock_cls:
            with self.assertRaises(NonRetryableAPIError):
                fetch_geocodage_features("search", {"q": "bad request"})
            self.assertEqual(mock_cls.call_count, 1)

        # Redirection vers un hôte non autorisé -> ValueError
        clear_api_cache()
        fake_reply_redir = MagicMock()
        fake_reply_redir.url.return_value.toString.return_value = "https://evil.example.com/steal"
        fake_req_redir = MagicMock()
        fake_req_redir.get.return_value = 0
        fake_req_redir.reply.return_value = fake_reply_redir
        with patch("api_client.QgsBlockingNetworkRequest", return_value=fake_req_redir):
            with self.assertRaises(ValueError):
                safe_urlopen("https://data.geopf.fr/geocodage/search?q=redir")

        # reply=None avec erreur réseau -> RuntimeError propre (pas AttributeError)
        clear_api_cache()
        no_err = getattr(getattr(QgsBlockingNetworkRequest, "ErrorCode", QgsBlockingNetworkRequest), "NoError", 0)
        fake_req_none = MagicMock()
        fake_req_none.get.return_value = no_err + 1
        fake_req_none.reply.return_value = None
        fake_req_none.errorMessage.return_value = "Délai dépassé"
        with patch("api_client.QgsBlockingNetworkRequest", return_value=fake_req_none):
            with self.assertRaises(RuntimeError):
                safe_urlopen("https://data.geopf.fr/geocodage/search?q=timeout")

    def test_16_real_qthread_concurrency_and_batch_run(self):
        """Vérifie l'exécution asynchrone réelle QThread.start(), le filtrage _req_seq et BatchGeocodeThread.run()."""
        from api_client import BANSearchThread, BatchGeocodeThread
        from recherche_dialog import RechercheDialog

        import threading

        dlg = RechercheDialog(self.iface, self.main_win)
        t2_done = threading.Event()
        delivered = []
        errors = []
        loop = QEventLoop()

        def route_fetch(endpoint, params, **kwargs):
            q = (params or {}).get("q", "")
            feat = json.loads(json.dumps(SAMPLE_BAN_FEATURE))
            if q == "Paris 1":
                t2_done.wait(timeout=1.0)
                feat["properties"]["label"] = "Ancien résultat"
            else:
                feat["properties"]["label"] = "Nouveau résultat"
            return [feat]

        poller = QTimer()

        def _check_done():
            if not dlg._active_threads:
                poller.stop()
                loop.quit()

        poller.timeout.connect(_check_done)

        with patch("api_client.fetch_geocodage_features", side_effect=route_fetch):
            dlg._start_channel_thread(
                "ban_search",
                lambda rid: BANSearchThread("Paris 1", request_id=rid),
                lambda res: delivered.append(("t1", res[0]["properties"]["label"])),
                errors.append,
            )
            dlg._start_channel_thread(
                "ban_search",
                lambda rid: BANSearchThread("Paris 2", request_id=rid),
                lambda res: (delivered.append(("t2", res[0]["properties"]["label"])), t2_done.set()),
                lambda e: (errors.append(e), t2_done.set()),
            )
            poller.start(20)
            QTimer.singleShot(3000, loop.quit)
            loop.exec()
            poller.stop()

        self.assertEqual(dlg._active_threads, [])
        self.assertEqual(errors, [])
        self.assertEqual(delivered, [("t2", "Nouveau résultat")])

        # BatchGeocodeThread.run() réel avec progression (req_id, current, total) et annulation
        rows = [
            (["Ligne 1", "75004"], "8 Rue de Rivoli 75004"),
            (["Trop court", ""], "ab"),
        ]
        batch_thread = BatchGeocodeThread(rows, request_id=42)
        progress_events = []
        finished_events = []
        batch_thread.progress.connect(lambda rid, cur, tot: progress_events.append((rid, cur, tot)))
        batch_thread.results_ready.connect(lambda rid, ok_rows, ko: finished_events.append((rid, ok_rows, ko)))

        with patch("api_client.fetch_geocodage_features", return_value=[SAMPLE_BAN_FEATURE]):
            batch_thread.run()

        self.assertEqual(progress_events, [(42, 1, 2), (42, 2, 2)])
        self.assertEqual(len(finished_events), 1)
        self.assertEqual(finished_events[0][0], 42)
        self.assertEqual(len(finished_events[0][1]), 1)
        self.assertEqual(finished_events[0][2], 1)

        # cancel_batch_geocode incrémente _req_seq pour bloquer les progress résiduels
        before_seq = dlg._req_seq.get("batch_geocode", 0)
        dlg.importRunButton.setEnabled(False)
        dlg.cancel_batch_geocode()
        self.assertGreater(dlg._req_seq.get("batch_geocode", 0), before_seq)
        self.assertTrue(dlg.importRunButton.isEnabled())

        dlg.cleanup()
        self.assertTrue(dlg._is_cleaned_up)
        self.assertFalse(dlg.has_running_threads())
        dlg.close()

    def test_17_import_multiline_csv_single_col_and_spatial_multisel(self):
        """Vérifie CSV multi-lignes, colonne unique avec espaces et sélection spatiale multi-entités."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)

        with tempfile.TemporaryDirectory() as tmp:
            # 1. CSV multi-ligne entre guillemets
            ml_path = os.path.join(tmp, "multiline.csv")
            with open(ml_path, "w", encoding="utf-8", newline="") as fh:
                fh.write('Nom;Adresse;X;Y\n"Jean\nDupont";"8 Rue de Rivoli";2.3522;48.8566\n')
            dlg.importFilePath.setText(ml_path)
            dlg.parse_import_file(ml_path)
            dlg.run_import_layer()
            lyr_ml = QgsProject.instance().mapLayersByName("Import_multiline")
            self.assertTrue(lyr_ml)
            self.assertEqual(lyr_ml[0].featureCount(), 1)
            nom_val = next(lyr_ml[0].getFeatures())["Nom"]
            self.assertIn("Jean\nDupont", str(nom_val).replace("\r\n", "\n"))

            # 2. CSV mono-colonne contenant des espaces (ne doit PAS découper sur ' ')
            sc_path = os.path.join(tmp, "single_col.csv")
            with open(sc_path, "w", encoding="utf-8") as fh:
                fh.write("Adresse\n8 Rue de Rivoli 75004 Paris\n")
            dlg.importFilePath.setText(sc_path)
            dlg.parse_import_file(sc_path)
            self.assertEqual(dlg.importColAddr.count(), 1)
            self.assertEqual(dlg.importColAddr.currentText(), "Adresse")

        # 3. Sélection spatiale multi-entités (2 adresses distinctes)
        p1 = json.loads(json.dumps(SAMPLE_BAN_FEATURE))
        p2 = json.loads(json.dumps(SAMPLE_BAN_FEATURE))
        p2["geometry"]["coordinates"] = [2.3600, 48.8600]
        it1 = QListWidgetItem("Adresse 1")
        it1.setData(USER_ROLE, p1)
        it2 = QListWidgetItem("Adresse 2")
        it2.setData(USER_ROLE, p2)
        dlg.resultsListWidget.addItem(it1)
        dlg.resultsListWidget.addItem(it2)
        it1.setSelected(True)
        it2.setSelected(True)
        dlg.tabWidget.setCurrentWidget(dlg.tabBAN)
        dlg.on_selection_changed()
        self.assertIn("2 entités sélectionnées", dlg.geomStatsLabel.text())

        target = QgsVectorLayer("Point?crs=EPSG:4326", "Cible_Multi", "memory")
        pr = target.dataProvider()
        f1 = QgsFeature()
        f1.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(2.3522, 48.8566)))
        f2 = QgsFeature()
        f2.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(2.3600, 48.8600)))
        f3 = QgsFeature()
        f3.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(2.4000, 48.9000)))
        pr.addFeatures([f1, f2, f3])
        target.updateExtents()
        QgsProject.instance().addMapLayer(target)
        self.iface._active_layer = target

        dlg.perform_spatial_selection()
        self.assertEqual(target.selectedFeatureCount(), 2)
        dlg.close()

    def test_18_commune_sync_ban_cadastre_and_google_maps_coords(self):
        """Vérifie suggestions/synchro Commune-CP-INSEE (BAN + Cadastre) et extraction de lien Google Maps."""
        from api_client import _plm_entry_from_postcode, _plm_entry_from_insee
        from recherche_dialog import RechercheDialog, extract_coords_from_google_maps_url

        # 1. Parsing Google Maps URL (formats multiples)
        lon1, lat1 = extract_coords_from_google_maps_url("https://www.google.com/maps/@48.856614,2.3522219,17z")
        self.assertAlmostEqual(lon1, 2.3522219, places=5)
        self.assertAlmostEqual(lat1, 48.856614, places=5)

        # Pin !3d...!4d... prioritaire sur @caméra
        lon2, lat2 = extract_coords_from_google_maps_url(
            "https://www.google.com/maps/place/Paris/@48.85,2.34,15z/data=!3m1!4b1!4m5!3m4!8m2!3d48.855698!4d2.359364"
        )
        self.assertAlmostEqual(lon2, 2.359364, places=5)
        self.assertAlmostEqual(lat2, 48.855698, places=5)

        lon3, lat3 = extract_coords_from_google_maps_url("https://www.google.com/maps/search/?api=1&query=47.7199,-1.3912")
        self.assertAlmostEqual(lon3, -1.3912, places=4)
        self.assertAlmostEqual(lat3, 47.7199, places=4)

        with self.assertRaises(ValueError):
            extract_coords_from_google_maps_url("https://maps.app.goo.gl/abc123")

        dlg = RechercheDialog(self.iface, self.main_win)
        dlg.gmapsUrlLineEdit.setText("https://www.google.com/maps/@48.8566,2.3522,17z")
        self.assertAlmostEqual(float(dlg.coordXLineEdit.text()), 2.3522, places=4)
        self.assertAlmostEqual(float(dlg.coordYLineEdit.text()), 48.8566, places=4)
        self.assertFalse(dlg.convertResultFrame.isHidden())
        self.assertGreater(float(dlg.convertResultX.text()), 600000)

        # 2. Synchro CP unique -> remplit Commune et INSEE dans BAN et Cadastre
        p4 = _plm_entry_from_postcode("75004")
        self.assertEqual(p4["code"], "75104")
        with patch.object(dlg, "perform_search_ban") as mock_ban_search:
            dlg._on_location_lookup_finished("ban", "postcode", "75004", [p4])
            self.assertEqual(dlg.communeLineEdit.text(), "Paris 4e Arrondissement")
            self.assertEqual(dlg.citycodeLineEdit.text(), "75104")
            mock_ban_search.assert_called()

        # 3. Synchro INSEE Corse -> remplit Commune et CP dans Cadastre
        ajaccio = {"nom": "Ajaccio", "code": "2A004", "codesPostaux": ["20000", "20090"], "codeDepartement": "2A", "label": "Ajaccio (20000, 20090 — INSEE 2A004)"}
        dlg._on_location_lookup_finished("cadastre", "insee", "2A004", [ajaccio])
        self.assertEqual(dlg.cadastreCommuneLineEdit.text(), "Ajaccio")
        self.assertEqual(dlg.cadastrePostcodeLineEdit.text(), "20000")

        # 4. Filtrage strict BAN par citycode sélectionné
        other_feat = json.loads(json.dumps(SAMPLE_BAN_FEATURE))
        other_feat["properties"]["citycode"] = "99999"
        other_feat["properties"]["label"] = "Autre commune"
        dlg.on_ban_search_finished([SAMPLE_BAN_FEATURE, other_feat])
        self.assertEqual(dlg.resultsListWidget.count(), 1)
        self.assertIn("Rivoli", dlg.resultsListWidget.item(0).text())

        # 5. Cadastre mode Adresse utilise bien postcode + citycode actifs
        dlg.cadastreSearchModeCombo.setCurrentIndex(1)
        dlg.cadastreCommuneLineEdit.setText("Ajaccio")
        dlg.cadastrePostcodeLineEdit.setText("20000")
        dlg.inseeLineEdit.setText("2A004")
        dlg.cadastreAddressLineEdit.setText("Fesch")
        with patch("recherche_dialog.BANSearchThread") as mock_thread_cls:
            mock_inst = MagicMock()
            mock_thread_cls.return_value = mock_inst
            dlg.perform_search_cadastre_address_ban()
            args, kwargs = mock_thread_cls.call_args
            self.assertEqual(kwargs.get("postcode"), "20000")
            self.assertEqual(kwargs.get("citycode"), "2A004")

        # 6. PLM INSEE helper
        self.assertEqual(_plm_entry_from_insee("69383")["codesPostaux"], ["69003"])
        dlg.close()

    @unittest.skipIf(
        "--offline" in sys.argv or os.environ.get("GEOBAN_OFFLINE") == "1",
        "Test réseau ignoré en mode hors-ligne (--offline / GEOBAN_OFFLINE=1)",
    )
    def test_19_live_endpoints_smoke(self):
        """Vérifie en conditions réelles Géoplateforme IGN, GeoAPI communes, APICarto et Panoramax."""
        from api_client import BANSearchThread, CadastreSearchThread, ReverseGeocodingThread, StreetSnapThread, fetch_communes
        communes_cp = fetch_communes("44110", mode="postcode")
        self.assertGreater(len(communes_cp), 1)
        self.assertTrue(any(c["nom"] == "Châteaubriant" and c["code"] == "44036" for c in communes_cp))
        communes_insee = fetch_communes("2A004", mode="insee")
        self.assertEqual(communes_insee[0]["nom"], "Ajaccio")

        ban_res, ban_err = [], []
        t1 = BANSearchThread("8 Rue de Rivoli Paris")
        t1.results_ready.connect(lambda _id, f: ban_res.extend(f))
        t1.error.connect(lambda _id, e: ban_err.append(e))
        t1.run()
        self.assertFalse(ban_err, f"Erreur Géoplateforme: {ban_err}")
        self.assertGreater(len(ban_res), 0)

        cad_res, cad_err = [], []
        t2 = CadastreSearchThread(code_insee="75101", section="AB", numero="0001")
        t2.results_ready.connect(lambda _id, f: cad_res.extend(f))
        t2.error.connect(lambda _id, e: cad_err.append(e))
        t2.run()
        self.assertFalse(cad_err, f"Erreur APICarto: {cad_err}")
        self.assertGreater(len(cad_res), 0)

        rev_res, rev_err = [], []
        t3 = ReverseGeocodingThread(2.3522, 48.8566)
        t3.results_ready.connect(lambda _id, d: rev_res.append(d))
        t3.error.connect(lambda _id, e: rev_err.append(e))
        t3.run()
        self.assertFalse(rev_err, f"Erreur Reverse: {rev_err}")
        self.assertTrue(rev_res[0]["ban"] or rev_res[0]["cadastre"])

        pano_res = []
        t4 = StreetSnapThread(48.8566, 2.3522, provider="panoramax")
        t4.results_ready.connect(lambda _id, lat, lon, prov, pic: pano_res.append((lat, lon, prov, pic)))
        t4.run()
        self.assertEqual(len(pano_res), 1)
        self.assertEqual(pano_res[0][2], "panoramax")


if __name__ == "__main__":
    print(f"=== GeoBan France Test Suite | Qt={QT_VERSION_STR} ===")
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(unittest.defaultTestLoader.loadTestsFromTestCase(GeoBanFranceTestSuite))
    sys.stdout.flush()
    os._exit(0 if result.wasSuccessful() else 1)
