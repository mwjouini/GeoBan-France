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

from qgis.PyQt.QtCore import QT_VERSION_STR, Qt
from qgis.PyQt.QtWidgets import QFileDialog, QInputDialog, QListWidgetItem, QMainWindow, QMessageBox
from qgis.core import (
    QgsApplication,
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
        """Vérifie les 9 onglets, le bouton Exporter KML visible et la séparation Historique/Identifier."""
        from recherche_dialog import RechercheDialog
        dlg = RechercheDialog(self.iface, self.main_win)
        titles = [dlg.tabWidget.tabText(i) for i in range(dlg.tabWidget.count())]
        self.assertEqual(
            titles,
            ["BAN (Adresse)", "IGN (Cadastre)", "Outils SIG", "Coordonnées", "Import", "Identifier", "Historique", "Paramètres", "Aide"],
        )
        self.assertNotEqual(dlg.extra_buttons_layout.indexOf(dlg.exportKmlButton), -1)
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
        """Vérifie que l'onglet Identifier ne retourne pas Historique et que Outils SIG cible la sélection active."""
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

        dlg.tabWidget.setCurrentWidget(dlg.history_tab)
        self.assertEqual(dlg.get_selected_items()[0].text(), "Parcelle AB 12")  # fallback si history vide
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
        self.assertEqual(dlg.historyListWidget.count(), 1)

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
        buf_layers = QgsProject.instance().mapLayersByName("Périmètre 50m - GeoBan")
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
            content = open(csv_path, "r", encoding="utf-8-sig").read()
            self.assertIn("Parcelle 75056104AB0012", content)
            self.assertNotIn(",Inconnu,", content)
            self.assertIn("'=HYPERLINK", content)

            kml_path = os.path.join(tmp, "export.kml")
            with patch.object(QFileDialog, "getSaveFileName", return_value=(kml_path, "KML")):
                dlg.export_kml()
            self.assertTrue(os.path.exists(kml_path))

        dlg.export_to_layer()
        self.assertTrue(QgsProject.instance().mapLayersByName("Parcelle GeoBan"))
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

    def test_14_reverse_geocode_and_locator_filter(self):
        """Vérifie le formatage d'identification combinée BAN+Cadastre et le filtre Locator."""
        from ban_locator_filter import BanLocatorFilter
        from recherche_dialog import DialogReverseGeocodeTool, RechercheDialog

        dlg = RechercheDialog(self.iface, self.main_win)
        tool = DialogReverseGeocodeTool(self.canvas, dlg)
        tool.on_finished({"ban": SAMPLE_BAN_FEATURE, "cadastre": SAMPLE_CADASTRE_FEATURE})
        txt = dlg.identifierResultText.toPlainText()
        self.assertIn("ADRESSE BAN", txt)
        self.assertIn("PARCELLE CADASTRALE", txt)
        tool.deactivate()
        self.assertIn("1. Activer", dlg.activateIdentifierButton.text())

        plugin = MagicMock()
        plugin.iface = self.iface
        flt = BanLocatorFilter(plugin)
        self.assertIsNotNone(flt.flags())
        results = []
        flt.resultFetched.connect(results.append)
        with patch("ban_locator_filter.fetch_geocodage_features", return_value=[SAMPLE_BAN_FEATURE]):
            flt.fetchResults("8 Rue de Rivoli", QgsLocatorContext(), QgsFeedback())
        self.assertEqual(len(results), 1)
        self.assertIn("Numéro", results[0].description)
        flt.triggerResult(results[0])
        dlg.close()

    def test_15_live_endpoints_smoke(self):
        """Vérifie en conditions réelles les endpoints Géoplateforme IGN, APICarto et Panoramax."""
        from api_client import BANSearchThread, CadastreSearchThread, ReverseGeocodingThread, StreetSnapThread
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
