# -*- coding: utf-8 -*-
"""
GeoBan France - Dialogue principal et outils SIG QGIS
Auteur : JOUINI Mohamed Wael
Licence : GNU GPL v2.0 or later
"""

import csv
import datetime
import io
import json
import math
import os
import re
import urllib.parse

from osgeo import ogr
from qgis.PyQt import uic
from qgis.PyQt.QtCore import (
    QObject,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSettings,
    QStringListModel,
    QTimer,
    QUrl,
    Qt,
    pyqtProperty,
)

try:
    from qgis.PyQt.QtCore import QVariant
except ImportError:
    QVariant = None
from qgis.PyQt.QtGui import QColor, QCursor, QDesktopServices, QFont, QIcon, QPainter
from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QCompleter,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from qgis.core import (
    Qgis,
    QgsApplication,
    QgsBookmark,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsCoordinateTransformContext,
    QgsDistanceArea,
    QgsFeature,
    QgsFeatureRequest,
    QgsField,
    QgsFillSymbol,
    QgsGeometry,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayoutItemShape,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsMapLayer,
    QgsMarkerSymbol,
    QgsMessageLog,
    QgsPointXY,
    QgsPrintLayout,
    QgsProject,
    QgsRasterLayer,
    QgsReferencedRectangle,
    QgsSingleSymbolRenderer,
    QgsUnitTypes,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsWkbTypes,
)
from qgis.gui import (
    QgsMapCanvasItem,
    QgsMapToolEmitPoint,
    QgsProjectionSelectionWidget,
    QgsRubberBand,
    QgsVertexMarker,
)

try:
    from qgis.PyQt.QtCore import QMetaType
except ImportError:
    QMetaType = None

try:
    from .api_client import (
        BAN_TYPE_LABELS_FR,
        INSEE_PATTERN,
        BANSearchThread,
        BatchGeocodeThread,
        CadastreSearchThread,
        CommuneLookupThread,
        ReverseGeocodingThread,
        StreetSnapThread,
        normalize_insee_and_arr,
    )
except (ImportError, ValueError):
    from api_client import (
        BAN_TYPE_LABELS_FR,
        INSEE_PATTERN,
        BANSearchThread,
        BatchGeocodeThread,
        CadastreSearchThread,
        CommuneLookupThread,
        ReverseGeocodingThread,
        StreetSnapThread,
        normalize_insee_and_arr,
    )

# Helpers de compatibilité Qt5 / Qt6 et QGIS 3.x / 4.x
Qt_UserRole = getattr(getattr(Qt, 'ItemDataRole', Qt), 'UserRole', 32)
Qt_Horizontal = getattr(getattr(Qt, 'Orientation', Qt), 'Horizontal', 1)
Qt_CaseInsensitive = getattr(getattr(Qt, 'CaseSensitivity', Qt), 'CaseInsensitive', 0)
Qt_MatchContains = getattr(getattr(Qt, 'MatchFlag', Qt), 'MatchContains', 1)
Qt_AlignVCenter = getattr(getattr(Qt, 'AlignmentFlag', Qt), 'AlignVCenter', 0x0080)
Qt_AlignLeft = getattr(getattr(Qt, 'AlignmentFlag', Qt), 'AlignLeft', 0x0001)
Qt_CrossCursor = getattr(getattr(Qt, 'CursorShape', Qt), 'CrossCursor', 2)
Qt_PlainText = getattr(getattr(Qt, 'TextFormat', Qt), 'PlainText', 0)
Qt_NoItemFlags = getattr(getattr(Qt, 'ItemFlag', Qt), 'NoItemFlags', 0)

SelectionMode_Extended = getattr(
    getattr(QAbstractItemView, 'SelectionMode', QAbstractItemView),
    'ExtendedSelection',
    3,
)
EchoMode_Normal = getattr(getattr(QLineEdit, 'EchoMode', QLineEdit), 'Normal', 0)
IconType_Cross = getattr(getattr(QgsVertexMarker, 'IconType', QgsVertexMarker), 'ICON_CROSS', 1)
RenderHint_Antialiasing = getattr(getattr(QPainter, 'RenderHint', QPainter), 'Antialiasing', 1)
FontWeight_Bold = getattr(getattr(QFont, 'Weight', QFont), 'Bold', 75)

GeomType_Point = getattr(getattr(QgsWkbTypes, 'GeometryType', QgsWkbTypes), 'PointGeometry', 0)
GeomType_Line = getattr(getattr(QgsWkbTypes, 'GeometryType', QgsWkbTypes), 'LineGeometry', 1)
GeomType_Polygon = getattr(getattr(QgsWkbTypes, 'GeometryType', QgsWkbTypes), 'PolygonGeometry', 2)
LayerType_Vector = getattr(getattr(QgsMapLayer, 'LayerType', QgsMapLayer), 'VectorLayer', 0)

LayoutUnit_Millimeters = getattr(getattr(QgsUnitTypes, 'LayoutUnit', QgsUnitTypes), 'LayoutMillimeters', 0)
DistUnit_Kilometers = getattr(getattr(QgsUnitTypes, 'DistanceUnit', QgsUnitTypes), 'DistanceKilometers', 1)
DistUnit_Meters = getattr(getattr(QgsUnitTypes, 'DistanceUnit', QgsUnitTypes), 'DistanceMeters', 0)
Shape_Rectangle = getattr(getattr(QgsLayoutItemShape, 'Shape', QgsLayoutItemShape), 'Rectangle', 1)
WriterError_NoError = getattr(getattr(QgsVectorFileWriter, 'WriterError', QgsVectorFileWriter), 'NoError', 0)

Qgis_Info = getattr(getattr(Qgis, 'MessageLevel', Qgis), 'Info', 0)
Qgis_Warning = getattr(getattr(Qgis, 'MessageLevel', Qgis), 'Warning', 1)
Qgis_Success = getattr(getattr(Qgis, 'MessageLevel', Qgis), 'Success', 3)

COLOR_MAP = {
    "Rouge": QColor(232, 65, 24),
    "Bleu": QColor(52, 152, 219),
    "Vert": QColor(46, 204, 113),
    "Noir": QColor(44, 62, 80),
}

FORM_CLASS, _ = uic.loadUiType(os.path.join(os.path.dirname(__file__), 'recherche_dialog_base.ui'))


def _detect_qmetatype_field_support():
    if QMetaType is None or not hasattr(QMetaType, 'Type'):
        return False
    try:
        QgsField("_probe", QMetaType.Type.QString)
        return True
    except TypeError:
        return False


_USE_QMETATYPE_FIELD = _detect_qmetatype_field_support()


def _read_plugin_version():
    meta_path = os.path.join(os.path.dirname(__file__), 'metadata.txt')
    try:
        with open(meta_path, 'r', encoding='utf-8') as fh:
            for line in fh:
                if line.startswith('version='):
                    return line.split('=', 1)[1].strip()
    except OSError as exc:
        QgsMessageLog.logMessage(f"GeoBan France - Lecture version metadata : {exc}", "GeoBan France", Qgis_Info)
    return "1.4.0"


def make_qgs_field(name, kind='string'):
    """Crée un QgsField compatible QGIS 3.x (Qt5) et QGIS 4.x (Qt6) sans avertissement."""
    if _USE_QMETATYPE_FIELD:
        mapping = {
            'string': QMetaType.Type.QString,
            'int': QMetaType.Type.Int,
            'double': QMetaType.Type.Double,
        }
        return QgsField(name, mapping.get(kind, QMetaType.Type.QString))
    vmap = {
        'string': getattr(QVariant, 'String', 10) if QVariant is not None else 10,
        'int': getattr(QVariant, 'Int', 2) if QVariant is not None else 2,
        'double': getattr(QVariant, 'Double', 6) if QVariant is not None else 6,
    }
    return QgsField(name, vmap.get(kind, 10))


def color_from_name(name):
    """Retourne un QColor à partir du nom de couleur configuré."""
    return QColor(COLOR_MAP.get(name, QColor(232, 65, 24)))


def geojson_to_qgs_geometry(geom_dict):
    """Convertit un dictionnaire GeoJSON en QgsGeometry valide, ou None si invalide."""
    if not isinstance(geom_dict, dict) or not geom_dict:
        return None
    try:
        ogr_geom = ogr.CreateGeometryFromJson(json.dumps(geom_dict))
        if not ogr_geom:
            return None
        wkt = ogr_geom.ExportToWkt()
        if not wkt:
            return None
        qgs_geom = QgsGeometry.fromWkt(wkt)
        if qgs_geom.isEmpty():
            return None
        return qgs_geom
    except Exception:
        return None


def clean_numeric_str(raw):
    """Nettoie une chaîne numérique française ou anglaise (espaces insécables, virgule décimale)."""
    text = (
        str(raw if raw is not None else '')
        .strip()
        .replace(' ', '')
        .replace('\xa0', '')
        .replace('\u202f', '')
    )
    if ',' in text and '.' not in text:
        text = text.replace(',', '.')
    elif ',' in text and '.' in text:
        if text.rfind(',') < text.rfind('.'):
            text = text.replace(',', '')
        else:
            text = text.replace('.', '').replace(',', '.')
    return text


def sanitize_csv_cell(value):
    """Protège les cellules CSV contre l'injection de formules (CWE-1236) sans altérer les nombres négatifs."""
    if value is None:
        return ''
    text = str(value)
    if not text:
        return ''
    stripped = text.lstrip(' \t\r\n')
    if stripped and stripped[0] in ('=', '+', '-', '@'):
        try:
            float(stripped)
            return text
        except ValueError:
            return "'" + text
    if text[0] in ('\t', '\r'):
        return "'" + text
    return text


def read_csv_lines_auto_encoding(filepath):
    """Lit un fichier CSV en détectant l'encodage (UTF-8 BOM, UTF-8, CP1252, Latin-1)."""
    for enc in ('utf-8-sig', 'utf-8', 'cp1252', 'latin-1'):
        try:
            with open(filepath, 'r', encoding=enc, newline='') as fh:
                return fh.read(), enc
        except UnicodeDecodeError:
            continue
    with open(filepath, 'r', encoding='latin-1', errors='replace', newline='') as fh:
        return fh.read(), 'latin-1'


def detect_csv_delimiter_from_text(text):
    """Détecte le séparateur CSV le plus cohérent sur plusieurs lignes (hors espace libre)."""
    lines = [ln for ln in text.splitlines()[:15] if ln.strip()]
    if not lines:
        return ';'

    candidates = [';', ',', '\t', '|']
    best_delim = ';'
    best_score = -1

    for delim in candidates:
        counts = []
        try:
            reader = csv.reader(io.StringIO("\n".join(lines)), delimiter=delim)
            counts = [len(row) for row in reader]
        except csv.Error as exc:
            QgsMessageLog.logMessage(f"GeoBan France - Détection séparateur CSV ({delim}) : {exc}", "GeoBan France", Qgis_Info)
            counts = []
        if not counts or max(counts) <= 1:
            continue
        consistent = 1 if len(set(counts)) == 1 else 0
        score = (consistent * 1000) + min(counts) * 10 + (1 if delim in (';', ',', '\t') else 0)
        if score > best_score:
            best_score = score
            best_delim = delim

    return best_delim


def metric_crs_for_wgs84_point(lon, lat):
    """Retourne un SCR métrique adapté (Lambert 93 en métropole, UTM adapté Outre-mer)."""
    # France métropolitaine + Corse
    if -6.5 <= lon <= 10.5 and 41.0 <= lat <= 51.5:
        return QgsCoordinateReferenceSystem("EPSG:2154")
    # Guadeloupe / Martinique / Saint-Martin / Saint-Barthélemy
    if -64.0 <= lon <= -60.0 and 14.0 <= lat <= 18.5:
        return QgsCoordinateReferenceSystem("EPSG:5490")
    # Guyane française
    if -55.0 <= lon <= -51.0 and 2.0 <= lat <= 6.5:
        return QgsCoordinateReferenceSystem("EPSG:2972")
    # La Réunion
    if 55.0 <= lon <= 56.2 and -21.5 <= lat <= -20.7:
        return QgsCoordinateReferenceSystem("EPSG:2975")
    # Mayotte
    if 44.8 <= lon <= 45.5 and -13.1 <= lat <= -12.5:
        return QgsCoordinateReferenceSystem("EPSG:4471")
    # Saint-Pierre-et-Miquelon
    if -56.6 <= lon <= -56.0 and 46.7 <= lat <= 47.2:
        return QgsCoordinateReferenceSystem("EPSG:4467")
    # Repli UTM automatique WGS84 (zone bornée [1, 60])
    zone = max(1, min(60, int((lon + 180.0) / 6.0) + 1))
    epsg_code = (32600 if lat >= 0 else 32700) + zone
    return QgsCoordinateReferenceSystem(f"EPSG:{epsg_code}")


def toggle_street_view_coverage_layer(iface, dialog=None, checked=None):
    """Ajoute ou supprime la couche XYZ de couverture Street View sans exiger l'ouverture complète du dialogue."""
    layer_name = "Couverture Google Street View"
    project = QgsProject.instance()
    existing_layers = [layer for layer in project.mapLayers().values() if layer.name() == layer_name]

    if checked is None or not isinstance(checked, bool):
        checked = not bool(existing_layers)

    if checked:
        if not existing_layers:
            uri = (
                "type=xyz&url=https://mts2.google.com/mapslt?"
                "lyrs%3Dsvv%26x%3D%7Bx%7D%26y%3D%7By%7D%26z%3D%7Bz%7D%26w%3D256%26h%3D256%26hl%3Dfr%26style%3D40,18"
                "&zmax=18&zmin=0&http-header:referer="
            )
            rlayer = QgsRasterLayer(uri, layer_name, 'wms')
            if rlayer.isValid():
                project.addMapLayer(rlayer)
                if dialog is not None and hasattr(dialog, 'streetViewCoverageButton'):
                    dialog.streetViewCoverageButton.setChecked(True)
                    dialog.streetViewCoverageButton.setText("Masquer la couverture Street View (lignes bleues)")
            else:
                msg = "Impossible de charger la couche de couverture Street View (service indisponible)."
                if dialog is not None:
                    QMessageBox.warning(dialog, "Couverture Street View", msg)
                elif iface and iface.messageBar():
                    iface.messageBar().pushMessage("GeoBan France", msg, level=Qgis_Warning, duration=4)
    else:
        if existing_layers:
            project.removeMapLayers([layer.id() for layer in existing_layers])
        if dialog is not None and hasattr(dialog, 'streetViewCoverageButton'):
            dialog.streetViewCoverageButton.setChecked(False)
            dialog.streetViewCoverageButton.setText("Afficher la couverture Street View (lignes bleues)")

    if iface and iface.mapCanvas():
        iface.mapCanvas().refresh()


def open_street_view_url(lat, lon):
    """Ouvre Google Street View via le format d'URL officiel Google Maps."""
    lat_f, lon_f = float(lat), float(lon)
    if not (math.isfinite(lat_f) and math.isfinite(lon_f)):
        return
    params = urllib.parse.urlencode({
        'api': '1',
        'map_action': 'pano',
        'viewpoint': f"{lat_f},{lon_f}",
    })
    QDesktopServices.openUrl(QUrl(f"https://www.google.com/maps/@?{params}"))


def open_panoramax_url(lat, lon, pic_id=''):
    """Ouvre la visionneuse ouverte Panoramax aux coordonnées ou sur la photo la plus proche."""
    lat_f, lon_f = float(lat), float(lon)
    if not (math.isfinite(lat_f) and math.isfinite(lon_f)):
        return
    url = f"https://api.panoramax.xyz/?map=19/{lat_f}/{lon_f}&focus=pic"
    if pic_id:
        url += f"&pic={urllib.parse.quote(str(pic_id))}"
    QDesktopServices.openUrl(QUrl(url))


_GMAPS_PIN_RE = re.compile(r'!3d(-?\d+(?:\.\d+)?)!4d(-?\d+(?:\.\d+)?)')
_GMAPS_AT_RE = re.compile(r'@(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)')
_GMAPS_PAIR_RE = re.compile(r'(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)')


def extract_coords_from_google_maps_url(url_text):
    """Extrait (longitude, latitude) en WGS 84 depuis un lien Google Maps complet."""
    raw = (url_text or '').strip()
    if not raw:
        raise ValueError("Veuillez coller un lien Google Maps.")

    if 'goo.gl' in raw.lower() and '@' not in raw and '!3d' not in raw:
        raise ValueError(
            "Lien court détecté (goo.gl). Ouvrez-le dans le navigateur puis copiez l'URL complète contenant « @lat,lon »."
        )

    lat_s = lon_s = None
    pin_matches = _GMAPS_PIN_RE.findall(raw)
    if pin_matches:
        lat_s, lon_s = pin_matches[-1]
    else:
        at_match = _GMAPS_AT_RE.search(raw)
        if at_match:
            lat_s, lon_s = at_match.group(1), at_match.group(2)
        else:
            parsed = urllib.parse.urlparse(raw)
            qs = urllib.parse.parse_qs(parsed.query)
            for key in ('q', 'query', 'll', 'sll', 'center', 'destination', 'viewpoint'):
                vals = qs.get(key)
                if not vals:
                    continue
                pair_m = _GMAPS_PAIR_RE.search(urllib.parse.unquote(vals[0]))
                if pair_m:
                    lat_s, lon_s = pair_m.group(1), pair_m.group(2)
                    break

    if lat_s is None or lon_s is None:
        raise ValueError(
            "Aucune coordonnée GPS trouvée dans ce lien Google Maps (attendu : « @lat,lon », « !3dlat!4dlon » ou « ?q=lat,lon »)."
        )

    lat_f, lon_f = float(lat_s), float(lon_s)
    if not (math.isfinite(lat_f) and math.isfinite(lon_f)) or not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
        raise ValueError("Les coordonnées extraites du lien Google Maps sont hors limites WGS 84.")
    return lon_f, lat_f


class RechercheDialog(QDialog, FORM_CLASS):
    """Fenêtre principale du plugin GeoBan France."""

    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.iface = iface
        self.setMinimumSize(920, 600)
        self.resize(980, 660)
        self.tabWidget.setUsesScrollButtons(False)
        self.tabWidget.tabBar().setExpanding(False)
        self.tabWidget.setStyleSheet("QTabBar::tab { padding: 5px 8px; }")

        self._active_threads = []
        self._channel_threads = {}
        self._req_seq = {}
        self._last_search_list = self.resultsListWidget
        self._import_cache = {}
        self._is_cleaned_up = False
        self._syncing_loc = False
        self._loc_maps = {'ban': {}, 'cadastre': {}}
        self._loc_scopes = {}

        self.markers = []
        self.polygon_rubber_bands = []
        self.marker = None
        self.identifier_tool = None
        self.streetview_tool = None

        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self.animate_polygon)
        self.animation_step = 0

        settings = QSettings()
        self.animations_enabled = settings.value("geoban/animations_enabled", True, type=bool)
        self.zoom_level = settings.value("geoban/zoom_level", 2500, type=int)
        self.polygon_opacity = settings.value("geoban/polygon_opacity", 50, type=int)
        self.marker_color = color_from_name(settings.value("geoban/marker_color", "Rouge", type=str))

        plugin_dir = os.path.dirname(__file__)
        self.setWindowIcon(QIcon(os.path.join(plugin_dir, 'icon.png')))
        self.tabWidget.setTabIcon(0, QIcon(os.path.join(plugin_dir, 'adresse.png')))
        self.tabWidget.setTabIcon(1, QIcon(os.path.join(plugin_dir, 'parcelle.png')))

        self._build_outils_tab()
        self._build_coords_tab()
        self._build_import_tab()
        self._build_identifier_tab()
        self._build_settings_tab(plugin_dir, settings)
        self._build_help_tab(plugin_dir)
        self._build_bottom_bar()
        self._setup_ban_and_cadastre_controls()
        self.setup_autocomplete()

    def _build_outils_tab(self):
        self.outils_tab = QWidget()
        self.outils_layout = QVBoxLayout(self.outils_tab)

        self.analyse_group = QGroupBox("Analyse et impression")
        self.analyse_layout = QVBoxLayout()

        self.geomStatsLabel = QLabel("Sélectionnez une adresse ou une parcelle pour afficher ses mesures.")
        self.geomStatsLabel.setStyleSheet("font-weight: bold; margin-bottom: 5px;")
        self.geomStatsLabel.setWordWrap(True)

        self.printLayoutButton = QPushButton("Créer une mise en page A4 (impression)")
        self.printLayoutButton.setToolTip("Génère automatiquement un composeur d'impression A4 paysage centré sur la sélection.")
        self.printLayoutButton.clicked.connect(self.create_print_layout)

        self.spatialSelectButton = QPushButton("Sélection spatiale sur la couche active")
        self.spatialSelectButton.setToolTip("Sélectionne les entités de la couche vectorielle active qui intersectent la sélection.")
        self.spatialSelectButton.clicked.connect(self.perform_spatial_selection)

        self.analyse_layout.addWidget(self.geomStatsLabel)
        self.analyse_layout.addWidget(self.printLayoutButton)
        self.analyse_layout.addWidget(self.spatialSelectButton)
        self.analyse_group.setLayout(self.analyse_layout)
        self.outils_layout.addWidget(self.analyse_group)

        self.buffer_group = QGroupBox("Zone tampon (périmètre de voisinage)")
        self.buffer_layout = QFormLayout()
        self.bufferSpinBox = QSpinBox()
        self.bufferSpinBox.setRange(1, 10000)
        self.bufferSpinBox.setValue(50)
        self.bufferSpinBox.setSuffix(" m")
        self.bufferSpinBox.setToolTip("Rayon de la zone tampon en mètres.")
        self.bufferButton = QPushButton("Générer la zone tampon")
        self.bufferButton.setToolTip("Crée une couche mémoire Polygon autour de la sélection dans un SCR métrique adapté.")
        self.bufferButton.clicked.connect(self.generate_buffer)
        self.buffer_layout.addRow("Distance :", self.bufferSpinBox)
        self.buffer_layout.addRow("", self.bufferButton)
        self.buffer_group.setLayout(self.buffer_layout)

        self.bookmark_group = QGroupBox("Signets spatiaux QGIS")
        self.bookmark_layout = QVBoxLayout()
        self.bookmarkButton = QPushButton("Créer un signet QGIS sur la sélection")
        self.bookmarkButton.setToolTip("Enregistre l'emprise courante dans les signets spatiaux du projet QGIS.")
        self.bookmarkButton.clicked.connect(self.create_bookmark)
        self.bookmark_layout.addWidget(self.bookmarkButton)
        self.bookmark_group.setLayout(self.bookmark_layout)

        self.outils_layout.addWidget(self.buffer_group)
        self.outils_layout.addWidget(self.bookmark_group)
        self.outils_layout.addStretch()

        self.tabWidget.addTab(self.outils_tab, "Outils SIG")
        self.tabWidget.setTabIcon(self.tabWidget.indexOf(self.outils_tab), QgsApplication.getThemeIcon("/mActionOptions.svg"))

    def _build_coords_tab(self):
        self.coords_tab = QWidget()
        self.coords_layout = QVBoxLayout(self.coords_tab)

        self.gmaps_group = QGroupBox("Extraction depuis un lien Google Maps")
        self.gmaps_row = QHBoxLayout(self.gmaps_group)
        self.gmapsUrlLineEdit = QLineEdit()
        self.gmapsUrlLineEdit.setPlaceholderText(
            "Collez un lien Google Maps (ex. https://www.google.com/maps/@48.8566,2.3522,17z)..."
        )
        self.gmapsUrlLineEdit.setToolTip(
            "Extrait automatiquement Latitude/Longitude en WGS 84 depuis un lien Google Maps puis lance la conversion."
        )
        self.gmapsExtractButton = QPushButton("Extraire et convertir")
        self.gmapsExtractButton.setToolTip("Extrait X/Y du lien et remplit automatiquement le résultat converti.")
        self.gmapsExtractButton.clicked.connect(self.extract_google_maps_coords)
        self.gmapsUrlLineEdit.returnPressed.connect(self.extract_google_maps_coords)
        self.gmapsUrlLineEdit.textChanged.connect(self._on_gmaps_url_changed)
        self.gmaps_row.addWidget(self.gmapsUrlLineEdit)
        self.gmaps_row.addWidget(self.gmapsExtractButton)

        self.coords_form = QFormLayout()
        self.coordXLineEdit = QLineEdit()
        self.coordXLineEdit.setPlaceholderText("Ex. 2.3488 ou 600123.45")
        self.coordXLineEdit.setToolTip("Coordonnée X ou longitude.")
        self.coordYLineEdit = QLineEdit()
        self.coordYLineEdit.setPlaceholderText("Ex. 48.8534 ou 6861234.56")
        self.coordYLineEdit.setToolTip("Coordonnée Y ou latitude.")

        self.coordAutoCrsCheckBox = QCheckBox("Détection automatique du système (WGS 84 / Lambert 93)")
        self.coordAutoCrsCheckBox.setChecked(True)
        self.coordAutoCrsCheckBox.toggled.connect(self.on_toggle_auto_crs)

        self.coordAutoStatusLabel = QLabel("Système : détection automatique active")
        self.coordAutoStatusLabel.setStyleSheet("font-weight: bold;")

        self.coordProjSelector = QgsProjectionSelectionWidget()
        self.coordProjSelector.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        self.coordProjSelector.setEnabled(False)

        self.coordXLineEdit.textChanged.connect(self.auto_detect_coords_crs)
        self.coordYLineEdit.textChanged.connect(self.auto_detect_coords_crs)
        self.coordXLineEdit.returnPressed.connect(self.search_by_coordinates)
        self.coordYLineEdit.returnPressed.connect(self.search_by_coordinates)

        self.coords_form.addRow("X / Longitude :", self.coordXLineEdit)
        self.coords_form.addRow("Y / Latitude :", self.coordYLineEdit)
        self.coords_form.addRow("", self.coordAutoCrsCheckBox)
        self.coords_form.addRow("Détection :", self.coordAutoStatusLabel)
        self.coords_form.addRow("Système :", self.coordProjSelector)

        self.searchCoordsButton = QPushButton("Placer sur la carte")
        self.searchCoordsButton.setIcon(QgsApplication.getThemeIcon("/mActionCapturePoint.svg"))
        self.searchCoordsButton.setToolTip("Zoome la carte et place un repère sur les coordonnées saisies.")
        self.searchCoordsButton.clicked.connect(self.search_by_coordinates)

        self.convertGroupBox = QGroupBox("Conversion de système de coordonnées")
        self.convertLayout = QVBoxLayout(self.convertGroupBox)

        self.convertForm = QFormLayout()
        self.convertProjSelector = QgsProjectionSelectionWidget()
        self.convertProjSelector.setCrs(QgsCoordinateReferenceSystem("EPSG:2154"))
        self.convertForm.addRow("Convertir vers :", self.convertProjSelector)

        self.convertCoordsButton = QPushButton("Calculer la conversion")
        self.convertCoordsButton.setIcon(QgsApplication.getThemeIcon("/mActionCalculateField.svg"))
        self.convertCoordsButton.clicked.connect(self.convert_coordinates)

        self.convertResultFrame = QFrame()
        self.convertResultLayout = QVBoxLayout(self.convertResultFrame)
        self.convertResultForm = QFormLayout()

        self.convertResultX = QLineEdit()
        self.convertResultX.setReadOnly(True)
        self.convertResultY = QLineEdit()
        self.convertResultY.setReadOnly(True)

        self.convertResultForm.addRow("Résultat X :", self.convertResultX)
        self.convertResultForm.addRow("Résultat Y :", self.convertResultY)

        self.convertButtonsLayout = QHBoxLayout()
        self.copyConvertedCoordsButton = QPushButton("Copier X, Y")
        self.copyConvertedCoordsButton.setIcon(QgsApplication.getThemeIcon("/mActionEditCopy.svg"))
        self.copyConvertedCoordsButton.clicked.connect(self.copy_converted_coordinates)

        self.placeConvertedCoordsButton = QPushButton("Placer le résultat sur la carte")
        self.placeConvertedCoordsButton.setIcon(QgsApplication.getThemeIcon("/mActionCapturePoint.svg"))
        self.placeConvertedCoordsButton.clicked.connect(self.place_converted_coordinates)

        self.convertButtonsLayout.addWidget(self.copyConvertedCoordsButton)
        self.convertButtonsLayout.addWidget(self.placeConvertedCoordsButton)

        self.convertResultLayout.addLayout(self.convertResultForm)
        self.convertResultLayout.addLayout(self.convertButtonsLayout)
        self.convertResultFrame.setVisible(False)

        self.convertLayout.addLayout(self.convertForm)
        self.convertLayout.addWidget(self.convertCoordsButton)
        self.convertLayout.addWidget(self.convertResultFrame)

        self.coords_layout.addWidget(self.gmaps_group)
        self.coords_layout.addLayout(self.coords_form)
        self.coords_layout.addWidget(self.searchCoordsButton)
        self.coords_layout.addWidget(self.convertGroupBox)
        self.coords_layout.addStretch()

        self.tabWidget.addTab(self.coords_tab, "Coordonnées")
        self.tabWidget.setTabIcon(self.tabWidget.indexOf(self.coords_tab), QgsApplication.getThemeIcon("/mActionCapturePoint.svg"))

    def _build_import_tab(self):
        self.import_tab = QWidget()
        self.import_layout = QVBoxLayout(self.import_tab)

        self.importFileButton = QPushButton("Parcourir un fichier (CSV / Excel)...")
        self.importFileButton.setIcon(QgsApplication.getThemeIcon("/mActionFileOpen.svg"))
        self.importFileButton.setToolTip("Sélectionnez un fichier CSV, XLSX ou XLS à importer dans QGIS.")
        self.importFileButton.clicked.connect(self.browse_import_file)
        self.importFilePath = QLineEdit()
        self.importFilePath.setReadOnly(True)
        self.importFilePath.setPlaceholderText("Aucun fichier sélectionné...")

        self.import_form = QFormLayout()
        self.importModeCombo = QComboBox()
        self.importModeCombo.addItems([
            "Coordonnées X / Y existantes",
            "Géocodage d'adresses en lot (Géoplateforme / BAN)",
        ])
        self.importModeCombo.setToolTip("Choisissez d'importer des points depuis des colonnes X/Y ou de géocoder une colonne d'adresse.")
        self.importModeCombo.currentIndexChanged.connect(self.on_import_mode_changed)

        self.importSheetCombo = QComboBox()
        self.importSheetCombo.setVisible(False)
        self.importSheetCombo.currentIndexChanged.connect(self.on_import_sheet_changed)
        self.importSheetLabel = QLabel("Feuille Excel :")
        self.importSheetLabel.setVisible(False)

        self.importDelimiterCombo = QComboBox()
        self.importDelimiterCombo.addItems([
            "Détection automatique",
            "Point-virgule (;)",
            "Virgule (,)",
            "Tabulation (Tab)",
            "Espace",
            "Barre verticale (|)",
        ])
        self.importDelimiterCombo.currentIndexChanged.connect(self.on_delimiter_changed)

        self.importStatusLabel = QLabel("Aucun fichier chargé")
        self.importStatusLabel.setStyleSheet("color: #666666; font-style: italic;")

        self.importColX = QComboBox()
        self.importColY = QComboBox()
        self.importColX.currentIndexChanged.connect(self.on_import_cols_changed)
        self.importColY.currentIndexChanged.connect(self.on_import_cols_changed)

        self.importColAddrLabel = QLabel("Colonne d'adresse :")
        self.importColAddr = QComboBox()
        self.importColPostalLabel = QLabel("Colonne code postal / commune (optionnel) :")
        self.importColPostal = QComboBox()
        self.importColAddrLabel.setVisible(False)
        self.importColAddr.setVisible(False)
        self.importColPostalLabel.setVisible(False)
        self.importColPostal.setVisible(False)

        self.importCrsLabel = QLabel("Système de coordonnées :")
        self.importCrsSelector = QgsProjectionSelectionWidget()
        self.importCrsSelector.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        self.importCrsSelector.setToolTip("Système de coordonnées de référence (SCR) des colonnes X et Y du fichier.")

        self.importCrsStatusLabel = QLabel("Système non vérifié")
        self.importCrsStatusLabel.setStyleSheet("color: #666666; font-style: italic;")

        self.import_form.addRow("Mode d'import :", self.importModeCombo)
        self.import_form.addRow(self.importSheetLabel, self.importSheetCombo)
        self.import_form.addRow("Séparateur (CSV) :", self.importDelimiterCombo)
        self.import_form.addRow("Analyse :", self.importStatusLabel)
        self.importColXLabel = QLabel("Colonne X / Longitude :")
        self.importColYLabel = QLabel("Colonne Y / Latitude :")
        self.importCrsDetLabel = QLabel("Détection SCR :")
        self.import_form.addRow(self.importColXLabel, self.importColX)
        self.import_form.addRow(self.importColYLabel, self.importColY)
        self.import_form.addRow(self.importCrsDetLabel, self.importCrsStatusLabel)
        self.import_form.addRow(self.importCrsLabel, self.importCrsSelector)
        self.import_form.addRow(self.importColAddrLabel, self.importColAddr)
        self.import_form.addRow(self.importColPostalLabel, self.importColPostal)

        self.importProgressBar = QProgressBar()
        self.importProgressBar.setVisible(False)

        import_btn_row = QHBoxLayout()
        self.importRunButton = QPushButton("Créer la couche de points")
        self.importRunButton.setIcon(QgsApplication.getThemeIcon("/mActionAddDelimitedTextLayer.svg"))
        self.importRunButton.setEnabled(False)
        self.importRunButton.clicked.connect(self.run_import_layer)

        self.importCancelButton = QPushButton("Annuler")
        self.importCancelButton.setVisible(False)
        self.importCancelButton.clicked.connect(self.cancel_batch_geocode)

        import_btn_row.addWidget(self.importRunButton)
        import_btn_row.addWidget(self.importCancelButton)

        self.import_layout.addWidget(self.importFileButton)
        self.import_layout.addWidget(self.importFilePath)
        self.import_layout.addLayout(self.import_form)
        self.import_layout.addWidget(self.importProgressBar)
        self.import_layout.addLayout(import_btn_row)
        self.import_layout.addStretch()

        self.tabWidget.addTab(self.import_tab, "Import")
        self.tabWidget.setTabIcon(self.tabWidget.indexOf(self.import_tab), QgsApplication.getThemeIcon("/mActionAddDelimitedTextLayer.svg"))

    def _build_identifier_tab(self):
        self.identifier_tab = QWidget()
        self.identifier_layout = QVBoxLayout(self.identifier_tab)

        self.activateIdentifierButton = QPushButton("Activer l'outil d'identification (clic carte)")
        self.activateIdentifierButton.setCheckable(True)
        self.activateIdentifierButton.setToolTip("Cliquez ensuite sur la carte pour identifier l'adresse et la parcelle cadastrale.")
        self.activateIdentifierButton.clicked.connect(self.toggle_identifier_tool)

        self.streetViewCoverageButton = QPushButton("Afficher la couverture Street View (lignes bleues)")
        self.streetViewCoverageButton.setCheckable(True)
        self.streetViewCoverageButton.setToolTip(
            "Affiche la couche de couverture Google Street View (flux de tuiles tiers non officiel)."
        )
        self.streetViewCoverageButton.clicked.connect(self.toggle_street_view_layer)

        self.activateStreetViewToolButton = QPushButton("Outil clic direct Street View (pointer sur la carte)")
        self.activateStreetViewToolButton.setCheckable(True)
        self.activateStreetViewToolButton.setToolTip("Cliquez sur une voie de la carte pour ouvrir Google Street View.")
        self.activateStreetViewToolButton.clicked.connect(self.toggle_street_view_tool)

        id_actions_row = QHBoxLayout()
        self.identifierStreetViewButton = QPushButton("Ouvrir Street View (dernier point)")
        self.identifierStreetViewButton.setEnabled(False)
        self.identifierStreetViewButton.setToolTip("Ouvre Google Street View sur le dernier point identifié.")
        self.identifierStreetViewButton.clicked.connect(self.identifier_open_street_view)

        self.identifierPanoramaxButton = QPushButton("Ouvrir Panoramax (libre IGN/OSM)")
        self.identifierPanoramaxButton.setEnabled(False)
        self.identifierPanoramaxButton.setToolTip("Ouvre la visionneuse libre Panoramax (IGN/OSM) sur le dernier point identifié.")
        self.identifierPanoramaxButton.clicked.connect(self.identifier_open_panoramax)

        id_actions_row.addWidget(self.identifierStreetViewButton)
        id_actions_row.addWidget(self.identifierPanoramaxButton)

        self.identifierResultText = QTextEdit()
        self.identifierResultText.setReadOnly(True)
        self.identifierResultText.setPlaceholderText("Activez l'outil ci-dessus puis cliquez sur la carte QGIS...")

        self.identifier_layout.addWidget(self.activateIdentifierButton)
        self.identifier_layout.addWidget(self.streetViewCoverageButton)
        self.identifier_layout.addWidget(self.activateStreetViewToolButton)
        self.identifier_layout.addLayout(id_actions_row)
        self.identifier_layout.addWidget(self.identifierResultText)

        self.tabWidget.addTab(self.identifier_tab, "Identifier")
        self.tabWidget.setTabIcon(self.tabWidget.indexOf(self.identifier_tab), QgsApplication.getThemeIcon("/mActionIdentify.svg"))

    def _build_settings_tab(self, plugin_dir, settings):
        self.settings_tab = QWidget()
        self.settings_layout = QVBoxLayout(self.settings_tab)

        self.anim_checkbox = QCheckBox("Activer les animations (repère et polygone)")
        self.anim_checkbox.setChecked(self.animations_enabled)
        self.anim_checkbox.setToolTip("Active ou désactive les animations visuelles des repères sur la carte.")
        self.anim_checkbox.toggled.connect(self.toggle_animations)
        self.settings_layout.addWidget(self.anim_checkbox)

        self.settings_form = QFormLayout()

        self.colorCombo = QComboBox()
        self.colorCombo.addItems(["Rouge", "Bleu", "Vert", "Noir"])
        self.colorCombo.setCurrentText(settings.value("geoban/marker_color", "Rouge", type=str))
        self.colorCombo.setToolTip("Couleur des marqueurs et bordures de polygones.")
        self.colorCombo.currentTextChanged.connect(self.on_color_changed)

        opacity_row = QHBoxLayout()
        self.opacitySlider = QSlider(Qt_Horizontal)
        self.opacitySlider.setRange(0, 100)
        self.opacitySlider.setValue(self.polygon_opacity)
        self.opacitySlider.setToolTip("Opacité de remplissage des parcelles surlignées sur la carte.")
        self.opacityValueLabel = QLabel(f"{self.polygon_opacity} %")
        self.opacitySlider.valueChanged.connect(self.on_color_changed)
        opacity_row.addWidget(self.opacitySlider)
        opacity_row.addWidget(self.opacityValueLabel)

        self.zoomSpinBox = QSpinBox()
        self.zoomSpinBox.setRange(100, 100000)
        self.zoomSpinBox.setSingleStep(500)
        self.zoomSpinBox.setPrefix("1 / ")
        self.zoomSpinBox.setValue(self.zoom_level)
        self.zoomSpinBox.setToolTip("Dénominateur de l'échelle cible lors du zoom sur une adresse.")
        self.zoomSpinBox.valueChanged.connect(self.on_zoom_changed)

        self.projSelector = QgsProjectionSelectionWidget()
        self.projSelector.setCrs(self.iface.mapCanvas().mapSettings().destinationCrs())
        self.projSelector.setToolTip("Système de coordonnées utilisé pour la copie de coordonnées et les zones tampons.")

        self.settings_form.addRow("Couleur du repère :", self.colorCombo)
        self.settings_form.addRow("Opacité des polygones :", opacity_row)
        self.settings_form.addRow("Échelle de zoom par défaut :", self.zoomSpinBox)
        self.settings_form.addRow("Système de coordonnées (SCR) :", self.projSelector)

        self.settings_layout.addLayout(self.settings_form)
        self.settings_layout.addStretch()

        self.tabWidget.addTab(self.settings_tab, "Paramètres")
        self.tabWidget.setTabIcon(self.tabWidget.indexOf(self.settings_tab), QIcon(os.path.join(plugin_dir, 'parametres.png')))

    def _build_help_tab(self, plugin_dir):
        self.help_tab = QWidget()
        self.help_layout = QVBoxLayout(self.help_tab)

        version_str = _read_plugin_version()
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setPlainText(
            f"GeoBan France — Aide rapide (v{version_str})\n"
            "=====================================\n\n"
            "1. Recherche BAN (Adresse)\n"
            "   - Filtrez ou auto-complétez par Commune, Code postal, Code INSEE ou Lieu-dit.\n"
            "   - Saisissez un code postal ou un code INSEE pour pré-remplir la commune.\n"
            "   - Barre globale QGIS Locator : saisissez « ban <adresse> ».\n\n"
            "2. IGN (Cadastre)\n"
            "   - Mode Identifiant : Commune / CP / INSEE (ex. 75101, 2A004, 97105),\n"
            "     préfixe, section et numéro. Paris/Lyon/Marseille gérés automatiquement.\n"
            "   - Modes Adresse / Lieu-dit : restreints à la commune choisie si renseignée.\n\n"
            "3. Outils SIG & Exports\n"
            "   - Mesures métriques (métropole et DROM-COM), zone tampon, sélection spatiale,\n"
            "     signet spatial QGIS et mise en page A4 paysage.\n"
            "   - Exports : Couche mémoire, CSV (UTF-8 BOM), KML, GeoJSON et coordonnées.\n\n"
            "4. Coordonnées & Import CSV / Excel\n"
            "   - Collez un lien Google Maps ou saisissez X/Y (détection WGS 84 / Lambert 93\n"
            "     et conversion vers tout SCR QGIS).\n"
            "   - Import X/Y (CSV UTF-8/CP1252, Excel multi-feuilles) et géocodage en lot.\n\n"
            "5. Identifier, Panoramax & Street View\n"
            "   - Clic carte combiné (adresse BAN + parcelle IGN).\n"
            "   - Panoramax (IGN / OSM) offre une alternative libre à Google Street View.\n"
            "   - Note : la couche de tuiles Street View utilise un flux tiers non officiel.\n\n"
            "Auteur : JOUINI Mohamed Wael (mohamed.wael.jouini@gmail.com)\n"
            "Dépôt : https://github.com/mwjouini/GeoBan-France\n"
            "Licence : GNU General Public License v2.0 or later"
        )
        self.help_layout.addWidget(help_text)

        self.tabWidget.addTab(self.help_tab, "Aide")
        help_icon_path = os.path.join(plugin_dir, 'help.png')
        if os.path.exists(help_icon_path):
            self.tabWidget.setTabIcon(self.tabWidget.indexOf(self.help_tab), QIcon(help_icon_path))

    def _build_bottom_bar(self):
        self.detailsLabel = QLabel("")
        self.detailsLabel.setTextFormat(Qt_PlainText)
        self.detailsLabel.setWordWrap(True)
        self.detailsLabel.setStyleSheet("color: #576574; font-style: italic;")
        self.layout().insertWidget(self.layout().count() - 1, self.detailsLabel)

        self.extra_buttons_layout = QHBoxLayout()
        self.toggleVisibilityCheckbox = QCheckBox("Afficher le repère")
        self.toggleVisibilityCheckbox.setChecked(True)
        self.toggleVisibilityCheckbox.setToolTip("Afficher ou masquer temporairement les repères sur la carte.")
        self.toggleVisibilityCheckbox.toggled.connect(self.toggle_visibility_realtime)

        self.copyCoordsButton = QPushButton("Copier coordonnées")
        self.copyGeoJsonButton = QPushButton("Copier GeoJSON")
        self.exportCsvButton = QPushButton("Exporter CSV")
        self.exportKmlButton = QPushButton("Exporter KML")
        self.exportLayerButton = QPushButton("Créer la couche")

        self.copyCoordsButton.setToolTip("Copie les coordonnées dans le SCR choisi dans Paramètres.")
        self.copyGeoJsonButton.setToolTip("Copie la géométrie et les attributs GeoJSON dans le presse-papiers.")
        self.exportCsvButton.setToolTip("Exporte les entités sélectionnées au format CSV (UTF-8 avec BOM).")
        self.exportKmlButton.setToolTip("Exporte les entités sélectionnées au format KML (Google Earth).")
        self.exportLayerButton.setToolTip("Ajoute les entités sélectionnées comme couche mémoire dans QGIS.")

        for btn in (
            self.copyCoordsButton,
            self.copyGeoJsonButton,
            self.exportCsvButton,
            self.exportKmlButton,
            self.exportLayerButton,
        ):
            btn.setEnabled(False)

        self.extra_buttons_layout.addWidget(self.toggleVisibilityCheckbox)
        self.extra_buttons_layout.addStretch()
        self.extra_buttons_layout.addWidget(self.copyGeoJsonButton)
        self.extra_buttons_layout.addWidget(self.copyCoordsButton)
        self.extra_buttons_layout.addWidget(self.exportCsvButton)
        self.extra_buttons_layout.addWidget(self.exportKmlButton)
        self.extra_buttons_layout.addWidget(self.exportLayerButton)
        self.layout().insertLayout(self.layout().count() - 1, self.extra_buttons_layout)

        # Ajouter Street View, Panoramax et Itinéraire dans la rangée du bas à gauche de Zoomer/Fermer
        self.streetViewButton = QPushButton("Street View")
        self.panoramaxButton = QPushButton("Panoramax")
        self.itineraryButton = QPushButton("Itinéraire")

        self.streetViewButton.setToolTip("Ouvre Google Street View à proximité de la sélection.")
        self.panoramaxButton.setToolTip("Ouvre la visionneuse libre Panoramax (IGN/OSM) à proximité de la sélection.")
        self.itineraryButton.setToolTip("Ouvre un itinéraire Google Maps vers la sélection.")

        self.streetViewButton.setEnabled(False)
        self.panoramaxButton.setEnabled(False)
        self.itineraryButton.setEnabled(False)

        bottom_row = self.horizontalLayout_2
        bottom_row.insertWidget(0, self.streetViewButton)
        bottom_row.insertWidget(1, self.panoramaxButton)
        bottom_row.insertWidget(2, self.itineraryButton)

    def _setup_ban_and_cadastre_controls(self):
        self.ban_timer = QTimer(self)
        self.ban_timer.setSingleShot(True)
        self.ban_timer.timeout.connect(self.perform_search_ban)

        self.cadastre_timer = QTimer(self)
        self.cadastre_timer.setSingleShot(True)
        self.cadastre_timer.timeout.connect(self.perform_search_cadastre)

        self.cadastre_address_timer = QTimer(self)
        self.cadastre_address_timer.setSingleShot(True)
        self.cadastre_address_timer.timeout.connect(self.perform_search_cadastre_address_ban)

        self.resultsListWidget.setSelectionMode(SelectionMode_Extended)
        self.cadastreListWidget.setSelectionMode(SelectionMode_Extended)

        self.cadastreSearchModeCombo.currentIndexChanged.connect(self.on_cadastre_mode_changed)
        self.on_cadastre_mode_changed(0)

        self.banTypeCombo = QComboBox()
        self.banTypeCombo.addItems([
            "Tous types (Adresse, Lieu-dit, Rue, Commune)",
            "Lieu-dit / Hameau",
            "Voie / Rue",
            "Numéro d'adresse",
            "Commune",
        ])
        self.banTypeCombo.setToolTip("Filtrer par type de lieu BAN.")
        self.banTypeCombo.currentIndexChanged.connect(self.perform_search_ban)

        if self.searchLineEdit.parentWidget() and self.searchLineEdit.parentWidget().layout():
            parent_lay = self.searchLineEdit.parentWidget().layout()
            idx = parent_lay.indexOf(self.searchLineEdit)
            if idx != -1:
                parent_lay.insertWidget(idx + 1, self.banTypeCombo)
                self.setTabOrder(self.searchLineEdit, self.banTypeCombo)
                self.setTabOrder(self.banTypeCombo, self.searchButton)

        self.setTabOrder(self.cadastreListWidget, self.toggleVisibilityCheckbox)
        self.setTabOrder(self.toggleVisibilityCheckbox, self.copyGeoJsonButton)
        self.setTabOrder(self.copyGeoJsonButton, self.copyCoordsButton)
        self.setTabOrder(self.copyCoordsButton, self.exportCsvButton)
        self.setTabOrder(self.exportCsvButton, self.exportKmlButton)
        self.setTabOrder(self.exportKmlButton, self.exportLayerButton)
        self.setTabOrder(self.exportLayerButton, self.streetViewButton)
        self.setTabOrder(self.streetViewButton, self.panoramaxButton)
        self.setTabOrder(self.panoramaxButton, self.itineraryButton)
        self.setTabOrder(self.itineraryButton, self.zoomButton)
        self.setTabOrder(self.zoomButton, self.closeButton)

        # Connexions BAN
        self.searchButton.clicked.connect(self.perform_search_ban)
        self.searchLineEdit.textChanged.connect(lambda: self.ban_timer.start(450))
        self.searchLineEdit.returnPressed.connect(self.perform_search_ban)
        if hasattr(self, 'lieuDitLineEdit'):
            self.lieuDitLineEdit.textChanged.connect(lambda: self.ban_timer.start(450))
            self.lieuDitLineEdit.returnPressed.connect(self.perform_search_ban)
        if hasattr(self, 'communeLineEdit'):
            self.communeLineEdit.returnPressed.connect(self.perform_search_ban)
        self.postcodeLineEdit.returnPressed.connect(self.perform_search_ban)
        self.citycodeLineEdit.returnPressed.connect(self.perform_search_ban)

        self.resultsListWidget.itemSelectionChanged.connect(self._on_ban_list_selected)
        self.resultsListWidget.itemDoubleClicked.connect(self.zoom_to_selected)

        # Connexions Cadastre
        self.searchCadastreButton.clicked.connect(self.perform_search_cadastre)
        for line_edit in (self.inseeLineEdit, self.prefixeLineEdit, self.sectionLineEdit, self.numeroLineEdit):
            line_edit.textChanged.connect(lambda: self._on_cadastre_field_edited())
            line_edit.returnPressed.connect(self.perform_search_cadastre)

        self.cadastreListWidget.itemSelectionChanged.connect(self._on_cadastre_list_selected)
        self.cadastreListWidget.itemDoubleClicked.connect(self.zoom_to_selected)

        self.cadastreAddressLineEdit.textChanged.connect(lambda: self.cadastre_address_timer.start(450))
        self.cadastreAddressLineEdit.returnPressed.connect(self.perform_search_cadastre_address_ban)
        self.cadastreAddressListWidget.itemClicked.connect(self.on_cadastre_address_selected)

        # Actions partagées
        self.zoomButton.clicked.connect(self.zoom_to_selected)
        self.copyCoordsButton.clicked.connect(self.copy_coordinates)
        self.copyGeoJsonButton.clicked.connect(self.copy_geojson)
        self.exportKmlButton.clicked.connect(self.export_kml)
        self.exportCsvButton.clicked.connect(self.export_csv)
        self.exportLayerButton.clicked.connect(self.export_to_layer)
        self.streetViewButton.clicked.connect(self.open_street_view)
        self.panoramaxButton.clicked.connect(self.open_panoramax)
        self.itineraryButton.clicked.connect(self.open_itinerary)

        self.tabWidget.currentChanged.connect(self.on_selection_changed)

    def _on_ban_list_selected(self):
        self._last_search_list = self.resultsListWidget
        self.on_selection_changed()

    def _on_cadastre_list_selected(self):
        self._last_search_list = self.cadastreListWidget
        self.on_selection_changed()

    def _on_cadastre_field_edited(self):
        if not self._syncing_loc and self.cadastreSearchModeCombo.currentIndex() == 0:
            self.cadastre_timer.start(500)

    # ------------------------------------------------------------------
    # Gestion asynchrone sécurisée des threads (sans blocage UI)
    # ------------------------------------------------------------------

    def _start_channel_thread(self, channel, thread_factory, on_ready, on_error):
        """Démarre une requête sur un canal nommé en annulant la précédente sans bloquer l'UI."""
        old_thread = self._channel_threads.get(channel)
        if old_thread is not None and hasattr(old_thread, 'cancel'):
            old_thread.cancel()

        req_id = self._req_seq.get(channel, 0) + 1
        self._req_seq[channel] = req_id

        thread = thread_factory(req_id)
        self._channel_threads[channel] = thread
        self._active_threads.append(thread)

        def _handle_ready(tid, *args):
            if self._is_cleaned_up or tid != self._req_seq.get(channel):
                return
            on_ready(*args)

        def _handle_error(tid, err_msg):
            if self._is_cleaned_up or tid != self._req_seq.get(channel):
                return
            on_error(err_msg)

        def _cleanup_thread():
            if thread in self._active_threads:
                self._active_threads.remove(thread)
            if self._channel_threads.get(channel) is thread:
                self._channel_threads[channel] = None
            thread.deleteLater()

        thread.results_ready.connect(_handle_ready)
        thread.error.connect(_handle_error)
        thread.finished.connect(_cleanup_thread)
        thread.start()
        return thread

    # ------------------------------------------------------------------
    # Autocomplétion et résolution croisée Commune / Code postal / INSEE
    # ------------------------------------------------------------------

    def setup_autocomplete(self):
        self.lieu_dit_model = QStringListModel(self)
        self.lieu_dit_completer = self._create_completer(self.lieu_dit_model)
        if hasattr(self, 'lieuDitLineEdit'):
            self.lieuDitLineEdit.setCompleter(self.lieu_dit_completer)
            self.lieu_dit_suggest_timer = QTimer(self)
            self.lieu_dit_suggest_timer.setSingleShot(True)
            self.lieu_dit_suggest_timer.setInterval(300)
            self.lieu_dit_suggest_timer.timeout.connect(self.fetch_lieu_dit_suggestions)
            self.lieuDitLineEdit.textChanged.connect(lambda: self.lieu_dit_suggest_timer.start())
            self.lieu_dit_completer.activated[str].connect(
                lambda _txt: QTimer.singleShot(0, self.perform_search_ban)
            )

        self.addr_model = QStringListModel(self)
        self.addr_completer = self._create_completer(self.addr_model)
        if hasattr(self, 'searchLineEdit'):
            self.searchLineEdit.setCompleter(self.addr_completer)
            self.addr_suggest_timer = QTimer(self)
            self.addr_suggest_timer.setSingleShot(True)
            self.addr_suggest_timer.setInterval(300)
            self.addr_suggest_timer.timeout.connect(self.fetch_address_suggestions)
            self.searchLineEdit.textChanged.connect(lambda: self.addr_suggest_timer.start())
            self.addr_completer.activated[str].connect(
                lambda _txt: QTimer.singleShot(0, self.perform_search_ban)
            )

        if hasattr(self, 'cadastreAddressLineEdit'):
            self.cadastre_addr_model = QStringListModel(self)
            self.cadastre_addr_completer = self._create_completer(self.cadastre_addr_model)
            self.cadastreAddressLineEdit.setCompleter(self.cadastre_addr_completer)
            self.cadastre_addr_suggest_timer = QTimer(self)
            self.cadastre_addr_suggest_timer.setSingleShot(True)
            self.cadastre_addr_suggest_timer.setInterval(300)
            self.cadastre_addr_suggest_timer.timeout.connect(self.fetch_cadastre_address_suggestions)
            self.cadastreAddressLineEdit.textChanged.connect(lambda: self.cadastre_addr_suggest_timer.start())
            self.cadastre_addr_completer.activated[str].connect(
                lambda _txt: QTimer.singleShot(0, self.perform_search_cadastre_address_ban)
            )

        if hasattr(self, 'communeLineEdit'):
            self._setup_location_scope('ban', self.communeLineEdit, self.postcodeLineEdit, self.citycodeLineEdit)
        if hasattr(self, 'cadastreCommuneLineEdit'):
            self._setup_location_scope('cadastre', self.cadastreCommuneLineEdit, self.cadastrePostcodeLineEdit, self.inseeLineEdit)

    def _create_completer(self, model):
        completer = QCompleter(model, self)
        completer.setCaseSensitivity(Qt_CaseInsensitive)
        completer.setFilterMode(Qt_MatchContains)
        completer.setMaxVisibleItems(12)
        return completer

    def _setup_location_scope(self, scope, commune_edit, postcode_edit, insee_edit):
        """Configure l'autocomplétion et le remplissage croisé Commune / CP / INSEE."""
        scope_cfg = {
            'commune': commune_edit,
            'postcode': postcode_edit,
            'insee': insee_edit,
            'models': {},
            'completers': {},
            'timers': {},
        }
        widgets = {'name': commune_edit, 'postcode': postcode_edit, 'insee': insee_edit}
        for kind, widget in widgets.items():
            model = QStringListModel(self)
            completer = self._create_completer(model)
            widget.setCompleter(completer)
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.setInterval(260)
            timer.timeout.connect(lambda s=scope, k=kind: self._trigger_location_lookup(s, k))
            widget.textChanged.connect(lambda _t, s=scope, k=kind, t=timer: self._on_loc_text_changed(s, k, t))
            completer.activated[str].connect(lambda label, s=scope, k=kind: QTimer.singleShot(0, lambda: self._on_loc_suggestion_picked(s, k, label)))
            scope_cfg['models'][kind] = model
            scope_cfg['completers'][kind] = completer
            scope_cfg['timers'][kind] = timer

        self._loc_scopes[scope] = scope_cfg

    def _on_loc_text_changed(self, scope, kind, timer):
        if self._syncing_loc:
            return
        timer.start()

    def _active_location_filters(self, scope):
        cfg = self._loc_scopes.get(scope, {})
        commune = cfg.get('commune').text().strip() if cfg.get('commune') else ''
        postcode = cfg.get('postcode').text().strip() if cfg.get('postcode') else ''
        insee = cfg.get('insee').text().strip().upper() if cfg.get('insee') else ''
        return commune, postcode, insee

    def _trigger_location_lookup(self, scope, kind):
        if self._is_cleaned_up:
            return
        cfg = self._loc_scopes.get(scope)
        if not cfg:
            return
        widget = {'name': cfg['commune'], 'postcode': cfg['postcode'], 'insee': cfg['insee']}[kind]
        text = widget.text().strip()
        if not text:
            return
        if kind == 'name' and len(text) < 2:
            return
        if kind == 'postcode' and (not text.isdigit() or len(text) < 2):
            return
        if kind == 'insee' and not INSEE_PATTERN.match(text.upper()):
            return

        self._start_channel_thread(
            f'loc_{scope}_{kind}',
            lambda rid: CommuneLookupThread(text, mode=kind, limit=25, request_id=rid),
            lambda items, s=scope, k=kind, q=text: self._on_location_lookup_finished(s, k, q, items),
            self.on_suggestion_error,
        )

    def _on_loc_suggestion_picked(self, scope, kind, text_val):
        cfg = self._loc_scopes.get(scope)
        if not cfg:
            return
        entry = self._loc_maps.get(scope, {}).get(text_val)
        if entry is not None:
            self._apply_commune_entry(scope, entry, auto_search=True)
        elif kind == 'postcode' and text_val.isdigit() and len(text_val) == 5:
            self._apply_location_field_sync(cfg['postcode'], text_val)
            self._on_location_resolved(scope)

    def _apply_location_field_sync(self, widget, value):
        widget.setText(value)

    def _apply_commune_entry(self, scope, entry, auto_search=True):
        """Remplit Commune, Code postal et Code INSEE à partir d'une fiche commune."""
        cfg = self._loc_scopes.get(scope)
        if not cfg:
            return
        cps = entry.get('codesPostaux') or []
        current_cp = cfg['postcode'].text().strip()
        target_cp = current_cp if current_cp in cps else (cps[0] if cps else '')

        self._syncing_loc = True
        try:
            cfg['commune'].setText(entry.get('nom', ''))
            if target_cp:
                cfg['postcode'].setText(target_cp)
            cfg['insee'].setText(entry.get('code', ''))
            if cps:
                cfg['models']['postcode'].setStringList(cps)
        finally:
            self._syncing_loc = False

        if auto_search:
            self._on_location_resolved(scope)

    def _on_location_resolved(self, scope):
        if scope == 'ban':
            self.perform_search_ban()
        elif scope == 'cadastre':
            mode = self.cadastreSearchModeCombo.currentIndex()
            if mode == 0:
                if self.sectionLineEdit.text().strip() or self.numeroLineEdit.text().strip():
                    self.perform_search_cadastre()
            elif len(self.cadastreAddressLineEdit.text().strip()) >= 2:
                self.perform_search_cadastre_address_ban()

    def _on_location_lookup_finished(self, scope, kind, query_text, items):
        cfg = self._loc_scopes.get(scope)
        if not cfg:
            return
        labels = []
        loc_map = self._loc_maps.setdefault(scope, {})
        for entry in items:
            lbl = entry.get('label', '')
            if lbl:
                labels.append(lbl)
                loc_map[lbl] = entry

        model = cfg['models'][kind]
        model.setStringList(labels)

        target_widget = {'name': cfg['commune'], 'postcode': cfg['postcode'], 'insee': cfg['insee']}[kind]
        completer = cfg['completers'][kind]

        if kind == 'postcode' and query_text.isdigit() and len(query_text) == 5:
            if len(items) == 1:
                self._apply_commune_entry(scope, items[0], auto_search=True)
                return
            if len(items) > 1:
                # Si l'utilisateur n'a pas encore choisi l'une des communes du code postal, effacer les champs divergents
                cur_insee = cfg['insee'].text().strip().upper()
                valid_codes = {it.get('code') for it in items}
                if cur_insee and cur_insee not in valid_codes:
                    self._syncing_loc = True
                    try:
                        cfg['commune'].clear()
                        cfg['insee'].clear()
                    finally:
                        self._syncing_loc = False
                if scope == 'ban' and not self.searchLineEdit.text().strip() and not self.lieuDitLineEdit.text().strip():
                    self.perform_search_ban()
        elif kind == 'insee' and items:
            self._apply_commune_entry(scope, items[0], auto_search=True)
            return

        if labels and target_widget.hasFocus():
            completer.complete()

    def _show_completer_if_focused(self, widget, completer, suggestions):
        if suggestions and widget is not None and widget.hasFocus():
            completer.complete()

    def _filter_features_by_location(self, scope, features):
        """Filtre les résultats retournés selon le code INSEE ou code postal actif."""
        commune, postcode, insee = self._active_location_filters(scope)
        if not features or not (insee or (postcode and len(postcode) == 5)):
            return features

        if insee and INSEE_PATTERN.match(insee):
            base_insee, _ = normalize_insee_and_arr(insee)
            exact = [
                f for f in features
                if str(f.get('properties', {}).get('citycode', '')).strip().upper() == insee
            ]
            if exact:
                return exact
            parent = [
                f for f in features
                if str(f.get('properties', {}).get('citycode', '')).strip().upper() == base_insee
            ]
            if parent:
                return parent
            if postcode and len(postcode) == 5:
                return [
                    f for f in features
                    if not str(f.get('properties', {}).get('citycode', '')).strip()
                    and str(f.get('properties', {}).get('postcode', '')).strip() == postcode
                ]
            return []

        if postcode and len(postcode) == 5:
            return [
                f for f in features
                if str(f.get('properties', {}).get('postcode', '')).strip() == postcode
            ]
        return features

    def fetch_lieu_dit_suggestions(self):
        text = self.lieuDitLineEdit.text().strip() if hasattr(self, 'lieuDitLineEdit') else ''
        commune, postcode, citycode = self._active_location_filters('ban')
        min_len = 2 if (commune or postcode or citycode) else 3
        if len(text) < min_len:
            return
        q = f"{text} {commune}".strip() if (commune and not postcode and not citycode) else text
        cp_arg = postcode if (postcode.isdigit() and len(postcode) == 5) else None
        insee_arg = citycode if INSEE_PATTERN.match(citycode) else None
        self._start_channel_thread(
            'suggest_lieu',
            lambda rid: BANSearchThread(q, postcode=cp_arg, citycode=insee_arg, search_type='locality', limit=10, request_id=rid),
            self.on_lieu_dit_suggestions_finished,
            self.on_suggestion_error,
        )

    def on_lieu_dit_suggestions_finished(self, features):
        filtered = self._filter_features_by_location('ban', features)
        suggestions = []
        for feat in filtered:
            props = feat.get('properties', {})
            label = props.get('label') or props.get('name')
            if label and label not in suggestions:
                suggestions.append(label)
        self.lieu_dit_model.setStringList(suggestions)
        self._show_completer_if_focused(getattr(self, 'lieuDitLineEdit', None), self.lieu_dit_completer, suggestions)

    def fetch_address_suggestions(self):
        text = self.searchLineEdit.text().strip() if hasattr(self, 'searchLineEdit') else ''
        commune, postcode, citycode = self._active_location_filters('ban')
        min_len = 2 if (commune or postcode or citycode) else 3
        if len(text) < min_len:
            return
        q = f"{text} {commune}".strip() if (commune and not postcode and not citycode) else text
        cp_arg = postcode if (postcode.isdigit() and len(postcode) == 5) else None
        insee_arg = citycode if INSEE_PATTERN.match(citycode) else None
        self._start_channel_thread(
            'suggest_addr',
            lambda rid: BANSearchThread(q, postcode=cp_arg, citycode=insee_arg, limit=10, request_id=rid),
            self.on_address_suggestions_finished,
            self.on_suggestion_error,
        )

    def on_address_suggestions_finished(self, features):
        filtered = self._filter_features_by_location('ban', features)
        suggestions = []
        for feat in filtered:
            label = feat.get('properties', {}).get('label')
            if label and label not in suggestions:
                suggestions.append(label)
        self.addr_model.setStringList(suggestions)
        self._show_completer_if_focused(getattr(self, 'searchLineEdit', None), self.addr_completer, suggestions)

    def fetch_cadastre_address_suggestions(self):
        text = self.cadastreAddressLineEdit.text().strip() if hasattr(self, 'cadastreAddressLineEdit') else ''
        commune, postcode, citycode = self._active_location_filters('cadastre')
        min_len = 2 if (commune or postcode or citycode) else 3
        if len(text) < min_len:
            return
        mode_idx = self.cadastreSearchModeCombo.currentIndex()
        if mode_idx == 0:
            return
        stype = 'locality' if mode_idx == 2 else None
        q = f"{text} {commune}".strip() if (commune and not postcode and not citycode) else text
        cp_arg = postcode if (postcode.isdigit() and len(postcode) == 5) else None
        insee_arg = citycode if INSEE_PATTERN.match(citycode) else None
        self._start_channel_thread(
            'suggest_cadastre_addr',
            lambda rid: BANSearchThread(q, postcode=cp_arg, citycode=insee_arg, search_type=stype, limit=10, request_id=rid),
            self.on_cadastre_addr_suggestions_finished,
            self.on_suggestion_error,
        )

    def on_cadastre_addr_suggestions_finished(self, features):
        filtered = self._filter_features_by_location('cadastre', features)
        suggestions = []
        for feat in filtered:
            label = feat.get('properties', {}).get('label')
            if label and label not in suggestions:
                suggestions.append(label)
        self.cadastre_addr_model.setStringList(suggestions)
        self._show_completer_if_focused(getattr(self, 'cadastreAddressLineEdit', None), self.cadastre_addr_completer, suggestions)

    def on_suggestion_error(self, err_msg):
        QgsMessageLog.logMessage(f"GeoBan France - Suggestion autocomplétion : {err_msg}", "GeoBan France", Qgis_Info)

    # ------------------------------------------------------------------
    # Recherche BAN et Cadastre
    # ------------------------------------------------------------------

    def _add_status_item(self, list_widget, text):
        item = QListWidgetItem(text)
        item.setFlags(Qt_NoItemFlags)
        list_widget.addItem(item)

    def on_cadastre_mode_changed(self, index):
        if index == 0:
            self.cadastreIdWidget.setVisible(True)
            self.cadastreAddressWidget.setVisible(False)
            self.searchCadastreButton.setText("Rechercher la parcelle")
            self.searchCadastreButton.setToolTip("Interroger le service cadastral APICarto de l'IGN.")
        elif index == 1:
            self.cadastreIdWidget.setVisible(False)
            self.cadastreAddressWidget.setVisible(True)
            self.cadastreAddressLineEdit.setPlaceholderText("Saisissez une adresse puis cliquez sur un résultat ci-dessous...")
            self.searchCadastreButton.setText("Rechercher les adresses correspondantes")
            self.searchCadastreButton.setToolTip("Rechercher l'adresse via la Géoplateforme / BAN puis localiser la parcelle au clic.")
        elif index == 2:
            self.cadastreIdWidget.setVisible(False)
            self.cadastreAddressWidget.setVisible(True)
            self.cadastreAddressLineEdit.setPlaceholderText("Saisissez un lieu-dit ou hameau puis cliquez sur un résultat ci-dessous...")
            self.searchCadastreButton.setText("Rechercher les lieux-dits correspondants")
            self.searchCadastreButton.setToolTip("Rechercher le lieu-dit via la Géoplateforme / BAN puis localiser la parcelle au clic.")

    def perform_search_ban(self):
        query = self.searchLineEdit.text().strip()
        lieu_dit = self.lieuDitLineEdit.text().strip() if hasattr(self, 'lieuDitLineEdit') else ''
        commune, postcode_raw, citycode_raw = self._active_location_filters('ban')

        search_types = [None, 'locality', 'street', 'housenumber', 'municipality']
        type_idx = self.banTypeCombo.currentIndex() if hasattr(self, 'banTypeCombo') else 0
        search_type = search_types[type_idx] if type_idx < len(search_types) else None

        postcode = postcode_raw or None
        citycode = citycode_raw or None
        if postcode and (not postcode.isdigit() or len(postcode) != 5):
            self.resultsListWidget.clear()
            self._add_status_item(self.resultsListWidget, "Code postal incomplet : saisissez 5 chiffres (ex. 44110).")
            return
        if citycode and not INSEE_PATTERN.match(citycode):
            self.resultsListWidget.clear()
            self._add_status_item(self.resultsListWidget, "Code INSEE commune incomplet : saisissez 5 caractères (ex. 44036 ou 2A004).")
            return

        has_loc_filter = bool(commune or postcode or citycode)
        min_len = 2 if has_loc_filter else 3

        if not query and lieu_dit:
            query = lieu_dit
            if search_type is None:
                search_type = 'locality'
        elif query and lieu_dit:
            query = f"{query} {lieu_dit}"
        elif not query and not lieu_dit:
            if commune and len(commune) >= 2:
                query = commune
                if search_type is None:
                    search_type = 'municipality'
            elif postcode:
                query = postcode
                if search_type is None:
                    search_type = 'municipality'
            elif citycode:
                self._trigger_location_lookup('ban', 'insee')
                self.resultsListWidget.clear()
                self._add_status_item(self.resultsListWidget, "Résolution de la commune depuis le code INSEE...")
                return
            else:
                self.resultsListWidget.clear()
                self._add_status_item(self.resultsListWidget, "Saisissez une adresse, un lieu-dit, une commune ou un code postal.")
                return

        if len(query) < min_len:
            self.resultsListWidget.clear()
            self._add_status_item(self.resultsListWidget, f"Saisissez au moins {min_len} caractères pour lancer la recherche.")
            return

        if commune and not postcode and not citycode and commune.lower() not in query.lower():
            query = f"{query} {commune}"

        self.searchButton.setEnabled(False)
        self.searchButton.setText("Recherche en cours...")
        self.resultsListWidget.clear()
        self._add_status_item(self.resultsListWidget, "Recherche en cours...")

        self._start_channel_thread(
            'search_ban',
            lambda rid: BANSearchThread(query, postcode=postcode, citycode=citycode, search_type=search_type, request_id=rid),
            self.on_ban_search_finished,
            self.on_search_error,
        )

    def on_ban_search_finished(self, features):
        self.searchButton.setEnabled(True)
        self.searchButton.setText("Rechercher")
        self.resultsListWidget.clear()

        filtered = self._filter_features_by_location('ban', features)
        if not filtered:
            self._add_status_item(self.resultsListWidget, "Aucun résultat trouvé.")
            return

        for feature in filtered:
            props = feature.get('properties', {})
            label = props.get('label', 'Adresse inconnue')
            context = props.get('context', '')
            ftype = props.get('type', '')
            type_label = BAN_TYPE_LABELS_FR.get(ftype, '')
            prefix = f"[{type_label}] " if type_label else ""

            display_text = f"{prefix}{label}" + (f" ({context})" if context else "")
            item = QListWidgetItem(display_text)
            item.setData(Qt_UserRole, feature)
            self.resultsListWidget.addItem(item)

    def perform_search_cadastre(self):
        mode = self.cadastreSearchModeCombo.currentIndex()
        if mode != 0:
            self.perform_search_cadastre_address_ban()
            return

        insee = self.inseeLineEdit.text().strip().upper()
        prefixe = self.prefixeLineEdit.text().strip().upper()
        section = self.sectionLineEdit.text().strip().upper()
        numero = self.numeroLineEdit.text().strip()

        if not insee or len(insee) < 5:
            self.cadastreListWidget.clear()
            self._add_status_item(self.cadastreListWidget, "Saisissez un code INSEE complet (5 caractères, ex. 75101 ou 2A004).")
            return

        self.searchCadastreButton.setEnabled(False)
        self.searchCadastreButton.setText("Recherche en cours...")
        self.cadastreListWidget.clear()
        self._add_status_item(self.cadastreListWidget, "Interrogation du cadastre IGN...")

        self._start_channel_thread(
            'search_cadastre',
            lambda rid: CadastreSearchThread(
                code_insee=insee,
                section=section,
                numero=numero.zfill(4) if numero else '',
                prefixe=prefixe,
                request_id=rid,
            ),
            self.on_cadastre_search_finished,
            self.on_cadastre_error,
        )

    def perform_search_cadastre_address_ban(self):
        query = self.cadastreAddressLineEdit.text().strip()
        commune, postcode_raw, citycode_raw = self._active_location_filters('cadastre')
        has_loc_filter = bool(commune or postcode_raw or citycode_raw)
        min_len = 2 if has_loc_filter else 3

        if len(query) < min_len:
            self.cadastreAddressListWidget.clear()
            self._add_status_item(self.cadastreAddressListWidget, f"Saisissez au moins {min_len} caractères.")
            return

        postcode = postcode_raw if (postcode_raw.isdigit() and len(postcode_raw) == 5) else None
        citycode = citycode_raw if INSEE_PATTERN.match(citycode_raw) else None
        if commune and not postcode and not citycode and commune.lower() not in query.lower():
            query = f"{query} {commune}"

        mode_idx = self.cadastreSearchModeCombo.currentIndex()
        stype = 'locality' if mode_idx == 2 else None

        self.cadastreAddressListWidget.clear()
        self._add_status_item(self.cadastreAddressListWidget, "Recherche des adresses correspondantes...")

        self._start_channel_thread(
            'cadastre_ban',
            lambda rid: BANSearchThread(query, postcode=postcode, citycode=citycode, search_type=stype, limit=15, request_id=rid),
            self.on_cadastre_address_ban_list_finished,
            self.on_cadastre_error,
        )

    def on_cadastre_address_ban_list_finished(self, features):
        self.cadastreAddressListWidget.clear()
        filtered = self._filter_features_by_location('cadastre', features)
        if not filtered:
            self._add_status_item(self.cadastreAddressListWidget, "Aucune adresse correspondante.")
            return

        suggestions = []
        for feature in filtered:
            label = feature.get('properties', {}).get('label', 'Sans libellé')
            if label and label not in suggestions:
                suggestions.append(label)
            item = QListWidgetItem(label)
            item.setData(Qt_UserRole, feature)
            self.cadastreAddressListWidget.addItem(item)

        if hasattr(self, 'cadastre_addr_model'):
            self.cadastre_addr_model.setStringList(suggestions)

    def on_cadastre_address_selected(self, item):
        feature = item.data(Qt_UserRole)
        if not feature:
            return

        coords = feature.get('geometry', {}).get('coordinates', [])
        if not isinstance(coords, list) or len(coords) < 2:
            return

        lon, lat = coords[0], coords[1]
        self.searchCadastreButton.setText("Recherche de la parcelle...")
        self.searchCadastreButton.setEnabled(False)
        self.cadastreListWidget.clear()
        self._add_status_item(self.cadastreListWidget, "Recherche cadastrale en cours...")

        self._start_channel_thread(
            'search_cadastre',
            lambda rid: CadastreSearchThread(lon=lon, lat=lat, request_id=rid),
            self.on_cadastre_search_finished,
            self.on_cadastre_error,
        )

    def on_cadastre_search_finished(self, features):
        self.searchCadastreButton.setEnabled(True)
        self.on_cadastre_mode_changed(self.cadastreSearchModeCombo.currentIndex())
        self.cadastreListWidget.clear()

        if not features:
            self._add_status_item(self.cadastreListWidget, "Aucune parcelle trouvée.")
            return

        mode_idx = self.cadastreSearchModeCombo.currentIndex()
        target_sec = ""
        if mode_idx == 0:
            search_sec = self.sectionLineEdit.text().strip().upper()
            search_pref = self.prefixeLineEdit.text().strip().upper()
            target_sec = search_sec or (search_pref if search_pref and not search_pref.isdigit() else "")

        target_sec_norm = target_sec.lstrip('0') if target_sec else ""
        count_added = 0

        for feature in features:
            props = feature.get('properties', {})
            id_parcelle = props.get('id', '') or props.get('idu', '')
            section = str(props.get('section', '')).strip().upper()
            numero = str(props.get('numero', '')).strip()
            code_dep = str(props.get('code_dep', '')).strip()
            code_com = str(props.get('code_com', '')).strip()
            com_abs = str(props.get('com_abs', '')).strip()

            if target_sec_norm:
                sec_norm = section.lstrip('0')
                if section != target_sec and sec_norm != target_sec_norm:
                    continue

            if not id_parcelle and code_com and section and numero:
                id_parcelle = f"{code_dep}{code_com}{com_abs}{section}{numero}"
            if not id_parcelle:
                id_parcelle = "Parcelle sans identifiant"

            contenance = props.get('contenance', '')
            texte = f"Parcelle {id_parcelle} (Sec. {section}, n° {numero})"
            if contenance:
                texte += f" - {contenance} m²"

            item = QListWidgetItem(texte)
            item.setData(Qt_UserRole, feature)
            self.cadastreListWidget.addItem(item)
            count_added += 1

        if count_added == 0:
            self._add_status_item(self.cadastreListWidget, "Aucune parcelle ne correspond aux critères saisis.")

    def on_search_error(self, error_msg):
        self.searchButton.setEnabled(True)
        self.searchButton.setText("Rechercher")
        self.resultsListWidget.clear()
        self._add_status_item(self.resultsListWidget, f"Erreur : {error_msg}")
        if self.iface and self.iface.messageBar():
            self.iface.messageBar().pushMessage("Recherche BAN", error_msg, level=Qgis_Warning, duration=4)

    def on_cadastre_error(self, error_msg):
        self.searchCadastreButton.setEnabled(True)
        self.on_cadastre_mode_changed(self.cadastreSearchModeCombo.currentIndex())
        self.cadastreListWidget.clear()
        self._add_status_item(self.cadastreListWidget, f"Erreur : {error_msg}")
        if self.iface and self.iface.messageBar():
            self.iface.messageBar().pushMessage("Recherche cadastrale", error_msg, level=Qgis_Warning, duration=4)

    # ------------------------------------------------------------------
    # Sélection courante et statistiques géométriques
    # ------------------------------------------------------------------

    def get_selected_items(self):
        current_widget = self.tabWidget.currentWidget()
        mapping = {
            self.tabBAN: self.resultsListWidget,
            self.tabCadastre: self.cadastreListWidget,
        }

        if current_widget in mapping:
            return [it for it in mapping[current_widget].selectedItems() if it.data(Qt_UserRole)]

        ordered_lists = [self._last_search_list, self.resultsListWidget, self.cadastreListWidget]
        seen = set()
        for lw in ordered_lists:
            if lw is None or id(lw) in seen:
                continue
            seen.add(id(lw))
            selected = [it for it in lw.selectedItems() if it.data(Qt_UserRole)]
            if selected:
                return selected
        return []

    def on_selection_changed(self):
        selected = self.get_selected_items()
        has_selection = bool(selected)

        for btn in (
            self.zoomButton,
            self.exportLayerButton,
            self.streetViewButton,
            self.panoramaxButton,
            self.itineraryButton,
            self.copyCoordsButton,
            self.copyGeoJsonButton,
            self.exportKmlButton,
            self.exportCsvButton,
            self.bufferButton,
            self.bookmarkButton,
            self.printLayoutButton,
            self.spatialSelectButton,
        ):
            btn.setEnabled(has_selection)

        if has_selection and len(selected) == 1:
            feat_data = selected[0].data(Qt_UserRole)
            qgs_geom = geojson_to_qgs_geometry(feat_data.get('geometry', {}))
            if qgs_geom is not None:
                crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
                if qgs_geom.type() == GeomType_Point:
                    pt_wgs = qgs_geom.asPoint()
                    crs_metric = metric_crs_for_wgs84_point(pt_wgs.x(), pt_wgs.y())
                    transform = QgsCoordinateTransform(crs_wgs84, crs_metric, QgsProject.instance())
                    try:
                        pt_m = transform.transform(pt_wgs)
                        self.geomStatsLabel.setText(
                            f"Position ({crs_metric.authid()}) : X = {pt_m.x():,.2f} m | Y = {pt_m.y():,.2f} m".replace(',', ' ')
                        )
                    except Exception:
                        self.geomStatsLabel.setText(f"Position (WGS 84) : Lon = {pt_wgs.x():.6f} | Lat = {pt_wgs.y():.6f}")
                else:
                    da = QgsDistanceArea()
                    da.setSourceCrs(crs_wgs84, QgsProject.instance().transformContext())
                    da.setEllipsoid('GRS80')
                    area_m2 = da.measureArea(qgs_geom)
                    perimeter_m = da.measurePerimeter(qgs_geom)
                    ha = area_m2 / 10000.0
                    self.geomStatsLabel.setText(
                        f"Surface : {area_m2:,.1f} m² ({ha:,.2f} ha) | Périmètre : {perimeter_m:,.1f} m".replace(',', ' ')
                    )
        elif len(selected) > 1:
            self.geomStatsLabel.setText(f"{len(selected)} entités sélectionnées (mesures individuelles disponibles pour une sélection simple).")
        else:
            self.geomStatsLabel.setText("Sélectionnez une adresse ou une parcelle pour afficher ses mesures.")

        if has_selection and len(selected) == 1:
            props = selected[0].data(Qt_UserRole).get('properties', {})
            contenance = props.get('contenance')
            if contenance:
                parcel_id = props.get('id') or props.get('idu') or selected[0].text()
                self.detailsLabel.setText(f"Détails : {parcel_id} — contenance cadastrale de {contenance} m²")
            else:
                self.detailsLabel.setText(f"Détails : {selected[0].text()}")
        elif len(selected) > 1:
            self.detailsLabel.setText(f"Détails : {len(selected)} éléments sélectionnés")
        else:
            self.detailsLabel.setText("")

    # ------------------------------------------------------------------
    # Repères et zoom carte
    # ------------------------------------------------------------------

    def toggle_animations(self, state):
        self.animations_enabled = bool(state)
        QSettings().setValue("geoban/animations_enabled", self.animations_enabled)
        if self.get_selected_items():
            self._redraw_selection_markers(adjust_zoom=False)

    def on_zoom_changed(self, value):
        QSettings().setValue("geoban/zoom_level", int(value))
        self.zoom_level = int(value)

    def _remove_canvas_item_safe(self, item):
        if item is None:
            return
        if hasattr(item, 'anim'):
            try:
                item.anim.stop()
            except RuntimeError as err:
                QgsMessageLog.logMessage(f"GeoBan France - Arrêt animation : {err}", "GeoBan France", Qgis_Info)
        if isinstance(item, QgsRubberBand):
            try:
                item.reset()
            except RuntimeError as err:
                QgsMessageLog.logMessage(f"GeoBan France - Reset rubber band : {err}", "GeoBan France", Qgis_Info)
        try:
            scene = self.iface.mapCanvas().scene()
            if scene is not None and item.scene() is scene:
                scene.removeItem(item)
        except RuntimeError as err:
            QgsMessageLog.logMessage(f"GeoBan France - Retrait item scène : {err}", "GeoBan France", Qgis_Info)
        try:
            item.hide()
            if isinstance(item, QObject):
                item.deleteLater()
        except RuntimeError as err:
            QgsMessageLog.logMessage(f"GeoBan France - Libération item : {err}", "GeoBan France", Qgis_Info)

    def clear_rubber_bands(self):
        self.animation_timer.stop()
        for marker in self.markers:
            self._remove_canvas_item_safe(marker)
        self.markers.clear()

        for rb in self.polygon_rubber_bands:
            self._remove_canvas_item_safe(rb)
        self.polygon_rubber_bands.clear()

        if self.marker is not None:
            self._remove_canvas_item_safe(self.marker)
            self.marker = None

        if self.iface and self.iface.mapCanvas():
            self.iface.mapCanvas().refresh()

    def toggle_visibility_realtime(self, checked):
        for marker in self.markers:
            marker.setVisible(checked)
        for rb in self.polygon_rubber_bands:
            rb.setVisible(checked)
        if self.marker is not None:
            self.marker.setVisible(checked)
        self.iface.mapCanvas().refresh()

    def _create_point_marker(self, point_map, marker_color):
        if self.animations_enabled:
            return dynaLocationMarker(self.iface.mapCanvas(), point_map.x(), point_map.y(), marker_color)
        marker = QgsVertexMarker(self.iface.mapCanvas())
        marker.setCenter(point_map)
        marker.setColor(marker_color)
        marker.setPenWidth(3)
        marker.setIconType(IconType_Cross)
        marker.setIconSize(15)
        return marker

    def zoom_to_selected(self):
        selected_items = self.get_selected_items()
        if not selected_items:
            return

        self._redraw_selection_markers(adjust_zoom=True)

    def _redraw_selection_markers(self, adjust_zoom=True):
        selected_items = self.get_selected_items()
        if not selected_items:
            return

        self.clear_rubber_bands()

        settings = QSettings()
        color_name = settings.value("geoban/marker_color", "Rouge", type=str)
        self.marker_color = color_from_name(color_name)
        self.zoom_level = settings.value("geoban/zoom_level", 2500, type=int)
        self.polygon_opacity = settings.value("geoban/polygon_opacity", 50, type=int)

        crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        crs_map = self.iface.mapCanvas().mapSettings().destinationCrs()
        transform = QgsCoordinateTransform(crs_wgs84, crs_map, QgsProject.instance())

        combined_extent = None
        has_polygons = False

        for item in selected_items:
            feature = item.data(Qt_UserRole)
            if not feature:
                continue

            qgs_geom = geojson_to_qgs_geometry(feature.get('geometry', {}))
            if qgs_geom is None:
                continue

            try:
                qgs_geom.transform(transform)
            except Exception as err:
                QgsMessageLog.logMessage(f"GeoBan France - Reprojection marqueur : {err}", "GeoBan France", Qgis_Warning)
                continue

            bbox = qgs_geom.boundingBox()
            if combined_extent is None:
                combined_extent = bbox
            else:
                combined_extent.combineExtentWith(bbox)

            if qgs_geom.type() == GeomType_Point:
                point_map = qgs_geom.asPoint()
                marker = self._create_point_marker(point_map, self.marker_color)
                marker.setVisible(self.toggleVisibilityCheckbox.isChecked())
                self.markers.append(marker)
            elif qgs_geom.type() in (GeomType_Line, GeomType_Polygon):
                has_polygons = True
                geom_kind = GeomType_Line if qgs_geom.type() == GeomType_Line else GeomType_Polygon
                rb = QgsRubberBand(self.iface.mapCanvas(), geom_kind)
                rb.setToGeometry(qgs_geom, None)
                rb.setColor(self.marker_color)
                rb.setWidth(3)

                alpha_color = QColor(self.marker_color)
                alpha_color.setAlpha(int((self.polygon_opacity / 100.0) * 255))
                rb.setFillColor(alpha_color)
                rb.setVisible(self.toggleVisibilityCheckbox.isChecked())
                rb.show()
                self.polygon_rubber_bands.append(rb)

        if adjust_zoom and combined_extent is not None:
            is_single_point = (combined_extent.width() == 0 and combined_extent.height() == 0)
            if is_single_point or (len(selected_items) == 1 and len(self.markers) == 1):
                self.iface.mapCanvas().setCenter(combined_extent.center())
                if self.iface.mapCanvas().scale() > self.zoom_level:
                    self.iface.mapCanvas().zoomScale(self.zoom_level)
            else:
                self.iface.mapCanvas().setExtent(combined_extent)
                self.iface.mapCanvas().zoomByFactor(1.2)

        if has_polygons and self.animations_enabled:
            self.animation_step = 0
            self.animation_timer.start(50)

        self.iface.mapCanvas().refresh()

    def trigger_animation_on_point(self, point_map):
        self.iface.mapCanvas().setCenter(point_map)
        if self.iface.mapCanvas().scale() > getattr(self, 'zoom_level', 2500):
            self.iface.mapCanvas().zoomScale(getattr(self, 'zoom_level', 2500))

        if self.marker is not None:
            self._remove_canvas_item_safe(self.marker)
            self.marker = None

        color_name = QSettings().value("geoban/marker_color", "Rouge", type=str)
        marker_color = color_from_name(color_name)
        self.marker = self._create_point_marker(point_map, marker_color)
        self.marker.setVisible(self.toggleVisibilityCheckbox.isChecked())
        self.iface.mapCanvas().refresh()

    def animate_polygon(self):
        self.animation_step += 1
        val = math.sin(self.animation_step * 0.2)
        base_opacity = int((getattr(self, 'polygon_opacity', 50) / 100.0) * 255)
        alpha = min(255, max(0, base_opacity - 50 + int((val + 1) * 40)))

        anim_color = QColor(getattr(self, 'marker_color', QColor(232, 65, 24)))
        anim_color.setAlpha(alpha)

        for rb in self.polygon_rubber_bands:
            rb.setFillColor(anim_color)

        if self.animation_step > 200:
            self.animation_timer.stop()
            nominal = QColor(getattr(self, 'marker_color', QColor(232, 65, 24)))
            nominal.setAlpha(base_opacity)
            for rb in self.polygon_rubber_bands:
                rb.setFillColor(nominal)

    def on_color_changed(self, value=None):
        settings = QSettings()
        color_name = self.colorCombo.currentText()
        settings.setValue("geoban/marker_color", color_name)

        opacity = self.opacitySlider.value()
        settings.setValue("geoban/polygon_opacity", opacity)
        self.polygon_opacity = opacity
        if hasattr(self, 'opacityValueLabel'):
            self.opacityValueLabel.setText(f"{opacity} %")
        self.marker_color = color_from_name(color_name)
        alpha_val = int((self.polygon_opacity / 100.0) * 255)

        for marker in self.markers:
            if hasattr(marker, 'setColor'):
                marker.setColor(self.marker_color)
            elif hasattr(marker, 'color'):
                marker.color = self.marker_color
                marker.update()

        if self.marker is not None:
            if hasattr(self.marker, 'setColor'):
                self.marker.setColor(self.marker_color)
            elif hasattr(self.marker, 'color'):
                self.marker.color = self.marker_color
                self.marker.update()

        for rb in self.polygon_rubber_bands:
            rb.setColor(self.marker_color)
            alpha_color = QColor(self.marker_color)
            alpha_color.setAlpha(alpha_val)
            rb.setFillColor(alpha_color)

        if self.iface and self.iface.mapCanvas():
            self.iface.mapCanvas().refresh()

    # ------------------------------------------------------------------
    # Exports, presse-papiers et vues immersives
    # ------------------------------------------------------------------

    def _build_features_by_geom_kind(self, selected):
        """Regroupe les géométries valides par type (Point / LineString / MultiPolygon) pour éviter toute perte mixte."""
        groups = {'Point': [], 'LineString': [], 'MultiPolygon': []}
        for item in selected:
            feat_data = item.data(Qt_UserRole)
            if not feat_data:
                continue
            qgs_geom = geojson_to_qgs_geometry(feat_data.get('geometry', {}))
            if qgs_geom is None:
                continue
            if qgs_geom.type() == GeomType_Point:
                groups['Point'].append((item, qgs_geom))
            elif qgs_geom.type() == GeomType_Line:
                groups['LineString'].append((item, qgs_geom))
            else:
                groups['MultiPolygon'].append((item, qgs_geom))
        return {k: v for k, v in groups.items() if v}

    def export_to_layer(self):
        selected = self.get_selected_items()
        if not selected:
            return

        current_widget = self.tabWidget.currentWidget()
        if current_widget == self.tabBAN:
            base_name = "Adresse GeoBan"
        elif current_widget == self.tabCadastre:
            base_name = "Parcelle GeoBan"
        else:
            base_name = "Sélection GeoBan"

        grouped = self._build_features_by_geom_kind(selected)
        if not grouped:
            QMessageBox.warning(self, "Export impossible", "Aucune géométrie valide à exporter.")
            return

        total_exported = 0
        created_layers = []
        for gtype, items_geoms in grouped.items():
            layer_name = base_name if len(grouped) == 1 else f"{base_name} ({gtype})"
            layer = QgsVectorLayer(f"{gtype}?crs=EPSG:4326", layer_name, "memory")
            pr = layer.dataProvider()
            pr.addAttributes([make_qgs_field("Label", 'string')])
            layer.updateFields()

            features_to_add = []
            for item, qgs_geom in items_geoms:
                feat = QgsFeature()
                feat.setGeometry(qgs_geom)
                feat.setAttributes([item.text()])
                features_to_add.append(feat)

            pr.addFeatures(features_to_add)
            layer.updateExtents()
            QgsProject.instance().addMapLayer(layer)
            created_layers.append(layer.name())
            total_exported += len(features_to_add)

        self.iface.messageBar().pushMessage(
            "Couche créée",
            f"{', '.join(created_layers)} ajoutée(s) avec {total_exported} entité(s).",
            level=Qgis_Success,
            duration=4,
        )

    def copy_coordinates(self):
        selected = self.get_selected_items()
        if not selected:
            return

        crs_dest = self.projSelector.crs()
        crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        transform = QgsCoordinateTransform(crs_wgs84, crs_dest, QgsProject.instance())

        coords_list = []
        for item in selected:
            feat_data = item.data(Qt_UserRole)
            if not feat_data:
                continue
            qgs_geom = geojson_to_qgs_geometry(feat_data.get('geometry', {}))
            if qgs_geom is None:
                continue
            try:
                qgs_geom.transform(transform)
                pt = qgs_geom.asPoint() if qgs_geom.type() == GeomType_Point else qgs_geom.centroid().asPoint()
                coords_list.append(f"{pt.x()}, {pt.y()}")
            except Exception as err:
                QgsMessageLog.logMessage(f"GeoBan France - Erreur calcul coordonnées : {err}", "GeoBan France", Qgis_Info)

        if not coords_list:
            QMessageBox.warning(self, "Copie impossible", "Impossible de calculer les coordonnées dans ce SCR.")
            return

        QApplication.clipboard().setText("\n".join(coords_list))
        self.iface.messageBar().pushMessage(
            "Copié",
            f"Coordonnées copiées dans le presse-papiers ({crs_dest.authid()}).",
            level=Qgis_Info,
            duration=3,
        )

    def export_csv(self):
        selected = self.get_selected_items()
        if not selected:
            return

        keys_set = set()
        valid_items = []
        for item in selected:
            feat_data = item.data(Qt_UserRole)
            if not feat_data:
                continue
            valid_items.append((item, feat_data))
            props = feat_data.get('properties', {})
            if isinstance(props, dict):
                keys_set.update(props.keys())

        if not valid_items:
            QMessageBox.warning(self, "Export CSV", "Aucune entité valide sélectionnée.")
            return

        keys = sorted(keys_set)
        filepath, _ = QFileDialog.getSaveFileName(self, "Exporter en CSV", "", "Fichiers CSV (*.csv)")
        if not filepath:
            return

        try:
            with open(filepath, mode='w', newline='', encoding='utf-8-sig') as fh:
                writer = csv.writer(fh, delimiter=';')
                writer.writerow(["ID", "Label", "Longitude", "Latitude"] + [sanitize_csv_cell(k) for k in keys])
                for item, feature in valid_items:
                    props = feature.get('properties', {})
                    feat_id = props.get('id') or props.get('idu') or ''
                    label = props.get('label') or item.text()
                    qgs_geom = geojson_to_qgs_geometry(feature.get('geometry', {}))
                    lon, lat = "", ""
                    if qgs_geom is not None:
                        pt = qgs_geom.asPoint() if qgs_geom.type() == GeomType_Point else qgs_geom.centroid().asPoint()
                        lon, lat = pt.x(), pt.y()

                    row = [sanitize_csv_cell(feat_id), sanitize_csv_cell(label), lon, lat]
                    for k in keys:
                        val = props.get(k)
                        row.append('' if val is None else sanitize_csv_cell(val))
                    writer.writerow(row)

            self.iface.messageBar().pushMessage(
                "Export CSV réussi",
                f"Fichier enregistré : {os.path.basename(filepath)}",
                level=Qgis_Success,
                duration=4,
            )
        except Exception as exc:
            QMessageBox.warning(self, "Erreur d'export CSV", f"Impossible d'enregistrer le fichier CSV :\n{exc}")

    def export_kml(self):
        selected = self.get_selected_items()
        if not selected:
            return

        filepath, _ = QFileDialog.getSaveFileName(self, "Exporter en KML", "", "Fichiers KML (*.kml)")
        if not filepath:
            return

        grouped = self._build_features_by_geom_kind(selected)
        if not grouped:
            QMessageBox.warning(self, "Export KML", "Aucune géométrie valide à exporter.")
            return

        transform_ctx = QgsProject.instance().transformContext() if QgsProject.instance() else QgsCoordinateTransformContext()
        base_no_ext, ext = os.path.splitext(filepath)
        ext = ext or ".kml"

        exported_files = []
        for idx, (gtype, items_geoms) in enumerate(grouped.items()):
            target_path = filepath if len(grouped) == 1 else f"{base_no_ext}_{gtype.lower()}{ext}"
            temp_layer = QgsVectorLayer(f"{gtype}?crs=EPSG:4326", "temp_kml", "memory")
            pr = temp_layer.dataProvider()
            pr.addAttributes([make_qgs_field("Label", 'string')])
            temp_layer.updateFields()

            features_to_add = []
            for item, qgs_geom in items_geoms:
                feat = QgsFeature()
                feat.setGeometry(qgs_geom)
                feat.setAttributes([item.text()])
                features_to_add.append(feat)
            pr.addFeatures(features_to_add)

            options = QgsVectorFileWriter.SaveVectorOptions()
            options.driverName = "KML"
            options.datasourceOptions = ["NameField=Label"]
            if hasattr(QgsVectorFileWriter, 'writeAsVectorFormatV3'):
                res = QgsVectorFileWriter.writeAsVectorFormatV3(temp_layer, target_path, transform_ctx, options)
                err, err_msg = res[0], res[1]
            else:
                err, err_msg = QgsVectorFileWriter.writeAsVectorFormatV2(temp_layer, target_path, transform_ctx, options)

            if err != WriterError_NoError:
                QMessageBox.warning(self, "Erreur d'export KML", f"Impossible de générer le fichier KML :\n{err_msg}")
                return
            exported_files.append(os.path.basename(target_path))

        msg = f"Fichier KML généré : {', '.join(exported_files)}"
        if len(grouped) > 1:
            msg += " (sélection mixte séparée par type géométrique)"
        self.iface.messageBar().pushMessage("Export KML réussi", msg, level=Qgis_Success, duration=4)

    def _open_street_view_async(self, lat, lon, provider='streetview'):
        """Lance le recalage voie la plus proche en arrière-plan puis ouvre Street View ou Panoramax."""
        self._start_channel_thread(
            'street_snap',
            lambda rid: StreetSnapThread(lat, lon, provider=provider, request_id=rid),
            self._on_street_snap_ready,
            lambda err_msg: QgsMessageLog.logMessage(f"GeoBan France - Vue rue : {err_msg}", "GeoBan France", Qgis_Info),
        )

    def _on_street_snap_ready(self, snap_lat, snap_lon, provider, pic_id):
        if provider == 'panoramax':
            open_panoramax_url(snap_lat, snap_lon, pic_id)
        else:
            open_street_view_url(snap_lat, snap_lon)

    def _selected_wgs84_centroid(self):
        selected = self.get_selected_items()
        if not selected:
            return None
        feat_data = selected[0].data(Qt_UserRole)
        if not feat_data:
            return None
        qgs_geom = geojson_to_qgs_geometry(feat_data.get('geometry', {}))
        if qgs_geom is None:
            return None
        pt = qgs_geom.asPoint() if qgs_geom.type() == GeomType_Point else qgs_geom.centroid().asPoint()
        return pt.y(), pt.x()

    def open_street_view(self):
        coords = self._selected_wgs84_centroid()
        if not coords:
            return
        lat, lon = coords
        self._open_street_view_async(lat, lon, provider='streetview')

    def open_panoramax(self):
        coords = self._selected_wgs84_centroid()
        if not coords:
            return
        lat, lon = coords
        self._open_street_view_async(lat, lon, provider='panoramax')

    def identifier_open_street_view(self):
        if hasattr(self, 'identifier_lon') and hasattr(self, 'identifier_lat'):
            if hasattr(self, 'identifier_street_lat') and hasattr(self, 'identifier_street_lon'):
                open_street_view_url(self.identifier_street_lat, self.identifier_street_lon)
            else:
                self._open_street_view_async(self.identifier_lat, self.identifier_lon, provider='streetview')

    def identifier_open_panoramax(self):
        if hasattr(self, 'identifier_lon') and hasattr(self, 'identifier_lat'):
            self._open_street_view_async(self.identifier_lat, self.identifier_lon, provider='panoramax')

    def open_itinerary(self):
        coords = self._selected_wgs84_centroid()
        if not coords:
            return
        lat, lon = coords
        if not (math.isfinite(lat) and math.isfinite(lon)):
            return
        params = urllib.parse.urlencode({'api': '1', 'destination': f"{lat},{lon}"})
        QDesktopServices.openUrl(QUrl(f"https://www.google.com/maps/dir/?{params}"))

    def copy_geojson(self):
        selected = self.get_selected_items()
        if not selected:
            return
        feature_data = selected[0].data(Qt_UserRole)
        geojson_str = json.dumps(feature_data, indent=2, ensure_ascii=False)
        QApplication.clipboard().setText(geojson_str)
        self.iface.messageBar().pushMessage("Copié", "GeoJSON copié dans le presse-papiers.", level=Qgis_Info, duration=2)

    # ------------------------------------------------------------------
    # Outils carte : Identification et Street View
    # ------------------------------------------------------------------

    def toggle_identifier_tool(self, checked):
        if checked:
            if self.streetview_tool is not None and self.iface.mapCanvas().mapTool() == self.streetview_tool:
                self.iface.mapCanvas().unsetMapTool(self.streetview_tool)
                self.activateStreetViewToolButton.setChecked(False)
                self.activateStreetViewToolButton.setText("Outil clic direct Street View (pointer sur la carte)")

            if self.identifier_tool is None:
                self.identifier_tool = DialogReverseGeocodeTool(self.iface.mapCanvas(), self)
            self.iface.mapCanvas().setMapTool(self.identifier_tool)
            self.activateIdentifierButton.setText("Outil d'identification actif (cliquez sur la carte)")
        else:
            if self.identifier_tool is not None and self.iface.mapCanvas().mapTool() == self.identifier_tool:
                self.iface.mapCanvas().unsetMapTool(self.identifier_tool)
            self.activateIdentifierButton.setText("Activer l'outil d'identification (clic carte)")

    def toggle_street_view_layer(self, checked=None):
        """Ajoute ou retire le calque de couverture Google Street View."""
        toggle_street_view_coverage_layer(self.iface, dialog=self, checked=checked)

    def toggle_street_view_tool(self, checked):
        if checked:
            if self.identifier_tool is not None and self.iface.mapCanvas().mapTool() == self.identifier_tool:
                self.iface.mapCanvas().unsetMapTool(self.identifier_tool)
                self.activateIdentifierButton.setChecked(False)
                self.activateIdentifierButton.setText("Activer l'outil d'identification (clic carte)")

            self.toggle_street_view_layer(True)
            if self.streetview_tool is None:
                self.streetview_tool = DialogStreetViewDirectTool(self.iface.mapCanvas(), self)
            self.iface.mapCanvas().setMapTool(self.streetview_tool)
            self.activateStreetViewToolButton.setText("Outil Street View actif (cliquez sur une voie)")
        else:
            if self.streetview_tool is not None and self.iface.mapCanvas().mapTool() == self.streetview_tool:
                self.iface.mapCanvas().unsetMapTool(self.streetview_tool)
            self.activateStreetViewToolButton.setText("Outil clic direct Street View (pointer sur la carte)")

    # ------------------------------------------------------------------
    # Outils SIG : Signet, Tampon, Impression A4, Sélection spatiale
    # ------------------------------------------------------------------

    def create_bookmark(self):
        selected = self.get_selected_items()
        if not selected:
            QMessageBox.warning(self, "Signet spatial", "Veuillez sélectionner un élément d'abord.")
            return

        self.zoom_to_selected()
        extent = self.iface.mapCanvas().extent()
        crs = self.iface.mapCanvas().mapSettings().destinationCrs()

        name, ok = QInputDialog.getText(self, "Signet spatial", "Nom du signet :", EchoMode_Normal, selected[0].text())
        if ok and name:
            bookmark_manager = QgsProject.instance().bookmarkManager()
            bookmark = QgsBookmark()
            bookmark.setName(name)
            bookmark.setExtent(QgsReferencedRectangle(extent, crs))
            bookmark_manager.addBookmark(bookmark)
            self.iface.messageBar().pushMessage("Succès", f"Signet « {name} » créé.", level=Qgis_Success, duration=3)

    def generate_buffer(self):
        selected = self.get_selected_items()
        if not selected:
            QMessageBox.warning(self, "Zone tampon", "Veuillez sélectionner un élément d'abord.")
            return

        dist = self.bufferSpinBox.value()
        crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        crs_dest = self.projSelector.crs()

        # Si le SCR sélectionné est géographique ou Lambert 93 pour un point hors métropole, choisir le SCR métrique local
        first_geom = geojson_to_qgs_geometry(selected[0].data(Qt_UserRole).get('geometry', {}))
        if first_geom is not None:
            pt = first_geom.asPoint() if first_geom.type() == GeomType_Point else first_geom.centroid().asPoint()
            local_metric = metric_crs_for_wgs84_point(pt.x(), pt.y())
            if crs_dest.isGeographic() or (crs_dest.authid() == "EPSG:2154" and local_metric.authid() != "EPSG:2154"):
                crs_dest = local_metric
        elif crs_dest.isGeographic():
            crs_dest = QgsCoordinateReferenceSystem("EPSG:2154")

        transform = QgsCoordinateTransform(crs_wgs84, crs_dest, QgsProject.instance())
        layer = QgsVectorLayer(f"Polygon?crs={crs_dest.authid()}", f"Périmètre {dist} m - GeoBan", "memory")
        pr = layer.dataProvider()
        pr.addAttributes([make_qgs_field("Label", 'string'), make_qgs_field("Distance", 'int')])
        layer.updateFields()

        features_to_add = []
        for item in selected:
            feat_data = item.data(Qt_UserRole)
            if not feat_data:
                continue
            qgs_geom = geojson_to_qgs_geometry(feat_data.get('geometry', {}))
            if qgs_geom is None:
                continue
            try:
                qgs_geom.transform(transform)
                buffered_geom = qgs_geom.buffer(dist, 16)
                if buffered_geom and not buffered_geom.isEmpty():
                    feat = QgsFeature()
                    feat.setGeometry(buffered_geom)
                    feat.setAttributes([item.text(), dist])
                    features_to_add.append(feat)
            except Exception as err:
                QgsMessageLog.logMessage(f"GeoBan France - Erreur création zone tampon : {err}", "GeoBan France", Qgis_Warning)

        if features_to_add:
            pr.addFeatures(features_to_add)
            layer.updateExtents()
            QgsProject.instance().addMapLayer(layer)
            self.iface.messageBar().pushMessage(
                "Zone tampon créée",
                f"Périmètre de {dist} m généré ({len(features_to_add)} entité(s), {crs_dest.authid()}).",
                level=Qgis_Success,
                duration=4,
            )
        else:
            QMessageBox.warning(self, "Zone tampon", "Impossible de générer la zone tampon. Vérifiez la géométrie.")

    def create_print_layout(self):
        selected = self.get_selected_items()
        if not selected:
            QMessageBox.warning(self, "Mise en page", "Veuillez sélectionner un élément.")
            return

        self.zoom_to_selected()

        project = QgsProject.instance()
        for old_layer in project.mapLayersByName("Sélection GeoBan (Impression)"):
            project.removeMapLayer(old_layer)

        grouped = self._build_features_by_geom_kind(selected)
        for gtype, items_geoms in grouped.items():
            lyr_name = "Sélection GeoBan (Impression)" if len(grouped) == 1 else f"Sélection GeoBan (Impression - {gtype})"
            for old_layer in project.mapLayersByName(lyr_name):
                project.removeMapLayer(old_layer)
            highlight_layer = QgsVectorLayer(f"{gtype}?crs=EPSG:4326", lyr_name, "memory")
            pr = highlight_layer.dataProvider()
            pr.addAttributes([make_qgs_field("Label", 'string')])
            highlight_layer.updateFields()

            features_to_add = []
            for item, qgs_geom in items_geoms:
                feat = QgsFeature()
                feat.setGeometry(qgs_geom)
                feat.setAttributes([item.text()])
                features_to_add.append(feat)

            pr.addFeatures(features_to_add)
            highlight_layer.updateExtents()

            if gtype == "Point":
                symbol = QgsMarkerSymbol.createSimple({
                    'name': 'circle',
                    'color': '232,65,24,255',
                    'outline_color': '255,255,255,255',
                    'size': '5.0',
                    'outline_width': '0.8',
                })
            else:
                symbol = QgsFillSymbol.createSimple({
                    'color': '232,65,24,75',
                    'outline_color': '232,65,24,255',
                    'outline_width': '0.8',
                })

            highlight_layer.setRenderer(QgsSingleSymbolRenderer(symbol))
            highlight_layer.triggerRepaint()
            project.addMapLayer(highlight_layer)

        manager = project.layoutManager()
        layout_name = "Extrait GeoBan"
        existing = manager.layoutByName(layout_name)
        if existing:
            manager.removeLayout(existing)

        layout = QgsPrintLayout(project)
        layout.initializeDefaults()
        layout.setName(layout_name)
        manager.addLayout(layout)

        canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
        map_item = QgsLayoutItemMap(layout)
        map_item.setRect(0, 0, 205, 168)
        map_item.setCrs(canvas_crs)
        map_item.setExtent(self.iface.mapCanvas().extent())
        map_item.setFrameEnabled(True)
        map_item.attemptMove(QgsLayoutPoint(10, 30, LayoutUnit_Millimeters))
        map_item.attemptResize(QgsLayoutSize(205, 168, LayoutUnit_Millimeters))
        layout.addLayoutItem(map_item)

        title_item = QgsLayoutItemLabel(layout)
        title_item.setText("Extrait cartographique - " + selected[0].text())
        title_item.setFont(QFont("Arial", 14, FontWeight_Bold))
        title_item.setVAlign(Qt_AlignVCenter)
        title_item.setHAlign(Qt_AlignLeft)
        title_item.attemptMove(QgsLayoutPoint(10, 8, LayoutUnit_Millimeters))
        title_item.attemptResize(QgsLayoutSize(277, 18, LayoutUnit_Millimeters))
        layout.addLayoutItem(title_item)

        sidebar_shape = QgsLayoutItemShape(layout)
        sidebar_shape.setShapeType(Shape_Rectangle)
        sidebar_shape.setFrameEnabled(True)
        sidebar_shape.attemptMove(QgsLayoutPoint(220, 30, LayoutUnit_Millimeters))
        sidebar_shape.attemptResize(QgsLayoutSize(67, 168, LayoutUnit_Millimeters))
        layout.addLayoutItem(sidebar_shape)

        north_arrow = QgsLayoutItemPicture(layout)
        found_svg = ""
        for svg_dir in QgsApplication.svgPaths():
            for arrow_name in ("NorthArrow_02.svg", "NorthArrow_04.svg"):
                candidate = os.path.join(svg_dir, "arrows", arrow_name)
                if os.path.exists(candidate):
                    found_svg = candidate
                    break
            if found_svg:
                break
        if found_svg:
            north_arrow.setPicturePath(found_svg)
        north_arrow.attemptMove(QgsLayoutPoint(243.5, 33, LayoutUnit_Millimeters))
        north_arrow.attemptResize(QgsLayoutSize(20, 20, LayoutUnit_Millimeters))
        layout.addLayoutItem(north_arrow)

        legend_item = QgsLayoutItemLegend(layout)
        legend_item.setLinkedMap(map_item)
        legend_item.setTitle("Légende")
        legend_item.attemptMove(QgsLayoutPoint(223, 58, LayoutUnit_Millimeters))
        legend_item.attemptResize(QgsLayoutSize(61, 65, LayoutUnit_Millimeters))
        layout.addLayoutItem(legend_item)

        scalebar = QgsLayoutItemScaleBar(layout)
        scalebar.setLinkedMap(map_item)
        scalebar.setStyle('Single Box')
        scalebar.setNumberOfSegments(2)

        extent = map_item.extent()
        width_m = extent.width()
        if self.iface.mapCanvas().mapSettings().destinationCrs().isGeographic():
            center_lat = (extent.yMinimum() + extent.yMaximum()) / 2.0
            width_m = extent.width() * 111000.0 * max(0.01, math.cos(math.radians(center_lat)))

        raw_segment = width_m / 8.0
        nice_steps = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000]
        best_units = 100
        for step in nice_steps:
            best_units = step
            if step >= raw_segment:
                break

        if best_units >= 1000:
            scalebar.setUnits(DistUnit_Kilometers)
            scalebar.setUnitsPerSegment(best_units / 1000.0)
            scalebar.setUnitLabel("km")
        else:
            scalebar.setUnits(DistUnit_Meters)
            scalebar.setUnitsPerSegment(best_units)
            scalebar.setUnitLabel("m")

        scalebar.attemptMove(QgsLayoutPoint(223, 128, LayoutUnit_Millimeters))
        layout.addLayoutItem(scalebar)

        today_str = datetime.date.today().strftime("%d/%m/%Y")
        crs_authid = self.iface.mapCanvas().mapSettings().destinationCrs().authid()

        source_item = QgsLayoutItemLabel(layout)
        source_item.setText(
            f"Sources des données :\n"
            f"• Géoplateforme / BAN\n"
            f"• APICarto Cadastre (IGN)\n\n"
            f"Projection : {crs_authid}\n"
            f"Date : {today_str}\n"
            f"Outil : GeoBan France (QGIS)"
        )
        source_item.setFont(QFont("Arial", 8))
        source_item.attemptMove(QgsLayoutPoint(223, 146, LayoutUnit_Millimeters))
        source_item.attemptResize(QgsLayoutSize(61, 50, LayoutUnit_Millimeters))
        layout.addLayoutItem(source_item)

        self.iface.openLayoutDesigner(layout)

    def perform_spatial_selection(self):
        active_layer = self.iface.activeLayer()
        if not active_layer or active_layer.type() != LayerType_Vector:
            QMessageBox.warning(
                self,
                "Sélection spatiale",
                "Veuillez d'abord sélectionner une couche vectorielle dans le panneau des couches de QGIS.",
            )
            return

        selected = self.get_selected_items()
        if not selected:
            QMessageBox.warning(self, "Sélection spatiale", "Veuillez sélectionner un élément.")
            return

        geoms_valid = []
        for item in selected:
            feat_data = item.data(Qt_UserRole)
            if not feat_data:
                continue
            gm = geojson_to_qgs_geometry(feat_data.get('geometry', {}))
            if gm is None or gm.isEmpty():
                continue
            if gm.type() == GeomType_Point:
                gm = gm.buffer(0.00001, 4)
            geoms_valid.append(gm)

        if not geoms_valid:
            return

        qgs_geom = geoms_valid[0] if len(geoms_valid) == 1 else QgsGeometry.unaryUnion(geoms_valid)
        if qgs_geom is None or qgs_geom.isEmpty():
            return

        crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        if crs_wgs84 != active_layer.crs():
            transform = QgsCoordinateTransform(crs_wgs84, active_layer.crs(), QgsProject.instance())
            try:
                qgs_geom.transform(transform)
            except Exception as err:
                QMessageBox.warning(self, "Sélection spatiale", f"Impossible de reprojeter la sélection : {err}")
                return

        if not qgs_geom.isGeosValid():
            qgs_geom = qgs_geom.makeValid()
        if qgs_geom is None or qgs_geom.isEmpty():
            return

        engine = QgsGeometry.createGeometryEngine(qgs_geom.constGet())
        engine.prepareGeometry()

        request = QgsFeatureRequest().setFilterRect(qgs_geom.boundingBox())
        selected_ids = []
        for feat in active_layer.getFeatures(request):
            feat_geom = feat.geometry()
            if feat_geom.isEmpty():
                continue
            if not feat_geom.isGeosValid():
                feat_geom = feat_geom.makeValid()
            if feat_geom is None or feat_geom.isEmpty():
                continue
            if engine.intersects(feat_geom.constGet()):
                selected_ids.append(feat.id())

        active_layer.selectByIds(selected_ids)
        count = active_layer.selectedFeatureCount()
        self.iface.messageBar().pushMessage(
            "Sélection spatiale",
            f"{count} entité(s) sélectionnée(s) dans « {active_layer.name()} ».",
            level=Qgis_Info,
            duration=4,
        )

    # ------------------------------------------------------------------
    # Cycle de vie et nettoyage propre
    # ------------------------------------------------------------------

    def has_running_threads(self):
        return any(t.isRunning() for t in self._active_threads)

    def cleanup(self):
        """Arrête proprement timers, requêtes asynchrones, outils carte et marqueurs."""
        self._is_cleaned_up = True
        for ch in list(self._req_seq):
            self._req_seq[ch] += 1
        self._channel_threads.clear()

        for timer_attr in (
            'animation_timer',
            'ban_timer',
            'cadastre_timer',
            'cadastre_address_timer',
            'lieu_dit_suggest_timer',
            'addr_suggest_timer',
            'cadastre_addr_suggest_timer',
        ):
            timer = getattr(self, timer_attr, None)
            if timer is not None:
                timer.stop()

        for scope_cfg in self._loc_scopes.values():
            for loc_timer in scope_cfg.get('timers', {}).values():
                loc_timer.stop()

        for thread in list(self._active_threads):
            if hasattr(thread, 'cancel'):
                thread.cancel()
            if thread.isRunning():
                thread.wait(2500)

        canvas = self.iface.mapCanvas() if self.iface else None
        for tool_attr in ('identifier_tool', 'streetview_tool'):
            tool = getattr(self, tool_attr, None)
            if tool is not None:
                if canvas is not None and canvas.mapTool() == tool:
                    canvas.unsetMapTool(tool)
                tool.dialog = None
                setattr(self, tool_attr, None)

        self.clear_rubber_bands()

    def reject(self):
        self.cleanup()
        super().reject()

    def closeEvent(self, event):
        self.cleanup()
        super().closeEvent(event)

    def showEvent(self, event):
        self._is_cleaned_up = False
        super().showEvent(event)

    # ------------------------------------------------------------------
    # Coordonnées & Conversion
    # ------------------------------------------------------------------

    def on_toggle_auto_crs(self, checked):
        self.coordProjSelector.setEnabled(not checked)
        if checked:
            self.auto_detect_coords_crs()
        else:
            self.coordAutoStatusLabel.setText("Système : sélection manuelle active")
            self.coordAutoStatusLabel.setStyleSheet("color: #666666;")

    def _apply_extracted_wgs84_coords(self, lon_f, lat_f):
        self.coordXLineEdit.blockSignals(True)
        self.coordYLineEdit.blockSignals(True)
        try:
            self.coordXLineEdit.setText(f"{lon_f:.7f}")
            self.coordYLineEdit.setText(f"{lat_f:.7f}")
        finally:
            self.coordXLineEdit.blockSignals(False)
            self.coordYLineEdit.blockSignals(False)
        self.coordProjSelector.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        if self.coordAutoCrsCheckBox.isChecked():
            self.auto_detect_coords_crs()
        self.convert_coordinates()

    def _on_gmaps_url_changed(self, text):
        raw = (text or '').strip()
        if not any(tok in raw for tok in ('@', '!3d', 'q=', 'query=', 'll=')):
            return
        try:
            lon_f, lat_f = extract_coords_from_google_maps_url(raw)
        except ValueError:
            return
        self._apply_extracted_wgs84_coords(lon_f, lat_f)

    def extract_google_maps_coords(self):
        try:
            lon_f, lat_f = extract_coords_from_google_maps_url(self.gmapsUrlLineEdit.text())
        except ValueError as err:
            QMessageBox.warning(self, "Lien Google Maps", str(err))
            return
        self._apply_extracted_wgs84_coords(lon_f, lat_f)
        if self.iface and self.iface.messageBar():
            self.iface.messageBar().pushMessage(
                "Coordonnées extraites",
                f"WGS 84 : Lon = {lon_f:.6f}, Lat = {lat_f:.6f} (converties vers {self.convertProjSelector.crs().authid()}).",
                level=Qgis_Success,
                duration=4,
            )

    def auto_detect_coords_crs(self):
        if not hasattr(self, 'coordAutoCrsCheckBox') or not self.coordAutoCrsCheckBox.isChecked():
            return
        x_str = clean_numeric_str(self.coordXLineEdit.text())
        y_str = clean_numeric_str(self.coordYLineEdit.text())
        if not x_str or not y_str:
            self.coordAutoStatusLabel.setText("Saisissez X et Y pour détecter le système")
            self.coordAutoStatusLabel.setStyleSheet("color: #888888;")
            return
        try:
            x = float(x_str)
            y = float(y_str)
        except ValueError:
            self.coordAutoStatusLabel.setText("Coordonnées non numériques")
            self.coordAutoStatusLabel.setStyleSheet("color: #cc0000;")
            return

        if -180 <= x <= 180 and -90 <= y <= 90:
            crs = QgsCoordinateReferenceSystem("EPSG:4326")
            self.coordProjSelector.setCrs(crs)
            # Avertir si X ressemble à une latitude France métropolitaine et Y à une longitude
            if 41.0 <= x <= 51.5 and -6.0 <= y <= 10.5:
                self.coordAutoStatusLabel.setText("⚠️ WGS 84 détecté — vérifiez une possible inversion Lat/Lon")
                self.coordAutoStatusLabel.setStyleSheet("color: #cc6600; font-weight: bold;")
            else:
                self.coordAutoStatusLabel.setText("✔ Détecté : WGS 84 (EPSG:4326)")
                self.coordAutoStatusLabel.setStyleSheet("color: #008800; font-weight: bold;")
        elif 100000 <= x <= 1300000 and 6000000 <= y <= 7200000:
            crs = QgsCoordinateReferenceSystem("EPSG:2154")
            self.coordProjSelector.setCrs(crs)
            self.coordAutoStatusLabel.setText("✔ Détecté : Lambert 93 (EPSG:2154)")
            self.coordAutoStatusLabel.setStyleSheet("color: #008800; font-weight: bold;")
        elif abs(x) > 180 or abs(y) > 90:
            self.coordAutoStatusLabel.setText("Coordonnées projetées (vérifiez le SCR choisi)")
            self.coordAutoStatusLabel.setStyleSheet("color: #cc6600;")
        else:
            self.coordAutoStatusLabel.setText("Système non déterminé")
            self.coordAutoStatusLabel.setStyleSheet("color: #888888;")

    def search_by_coordinates(self):
        x_str = clean_numeric_str(self.coordXLineEdit.text())
        y_str = clean_numeric_str(self.coordYLineEdit.text())
        if not x_str or not y_str:
            QMessageBox.warning(self, "Coordonnées", "Veuillez saisir les coordonnées X et Y.")
            return

        try:
            x, y = float(x_str), float(y_str)
        except ValueError:
            QMessageBox.warning(self, "Coordonnées", "Les coordonnées doivent être des valeurs numériques valides.")
            return

        crs_src = self.coordProjSelector.crs()
        crs_map = self.iface.mapCanvas().mapSettings().destinationCrs()
        transform = QgsCoordinateTransform(crs_src, crs_map, QgsProject.instance())

        try:
            point_map = transform.transform(QgsPointXY(x, y))
        except Exception as err:
            QMessageBox.warning(self, "Erreur de projection", f"Impossible de projeter ces coordonnées :\n{err}")
            return

        self.trigger_animation_on_point(point_map)

    def convert_coordinates(self):
        x_str = clean_numeric_str(self.coordXLineEdit.text())
        y_str = clean_numeric_str(self.coordYLineEdit.text())
        if not x_str or not y_str:
            QMessageBox.warning(self, "Conversion", "Veuillez saisir les coordonnées X et Y.")
            return
        try:
            x, y = float(x_str), float(y_str)
        except ValueError:
            QMessageBox.warning(self, "Conversion", "Les coordonnées doivent être des valeurs numériques valides.")
            return

        crs_src = self.coordProjSelector.crs()
        crs_dest = self.convertProjSelector.crs()
        transform = QgsCoordinateTransform(crs_src, crs_dest, QgsProject.instance())
        try:
            pt = transform.transform(QgsPointXY(x, y))
            self.converted_pt = pt
            self.converted_crs = crs_dest
            decimals = 6 if crs_dest.isGeographic() else 2
            self.convertResultX.setText(f"{pt.x():.{decimals}f}")
            self.convertResultY.setText(f"{pt.y():.{decimals}f}")
            self.convertResultFrame.setVisible(True)
        except Exception as err:
            QMessageBox.warning(self, "Erreur de conversion", f"Conversion impossible entre {crs_src.authid()} et {crs_dest.authid()} :\n{err}")

    def copy_converted_coordinates(self):
        x = self.convertResultX.text()
        y = self.convertResultY.text()
        if x and y:
            text = f"{x}, {y}"
            QApplication.clipboard().setText(text)
            self.iface.messageBar().pushMessage("Copié", f"Coordonnées copiées dans le presse-papiers : {text}", level=Qgis_Info, duration=3)

    def place_converted_coordinates(self):
        if hasattr(self, 'converted_pt') and hasattr(self, 'converted_crs'):
            crs_map = self.iface.mapCanvas().mapSettings().destinationCrs()
            transform = QgsCoordinateTransform(self.converted_crs, crs_map, QgsProject.instance())
            try:
                point_map = transform.transform(self.converted_pt)
                self.trigger_animation_on_point(point_map)
            except Exception as err:
                QMessageBox.warning(self, "Erreur de projection", f"Impossible de placer ce point sur la carte :\n{err}")

    # ------------------------------------------------------------------
    # Import CSV / Excel (Coordonnées X/Y ou Géocodage d'adresses en lot)
    # ------------------------------------------------------------------

    def on_import_mode_changed(self, index):
        is_xy = (index == 0)
        for w in (self.importColXLabel, self.importColX, self.importColYLabel, self.importColY, self.importCrsDetLabel, self.importCrsStatusLabel, self.importCrsLabel, self.importCrsSelector):
            w.setVisible(is_xy)
        for w in (self.importColAddrLabel, self.importColAddr, self.importColPostalLabel, self.importColPostal):
            w.setVisible(not is_xy)
        self.importRunButton.setText("Créer la couche de points" if is_xy else "Géocoder et créer la couche")

    def detect_csv_delimiter(self, filepath):
        try:
            text, _ = read_csv_lines_auto_encoding(filepath)
            return detect_csv_delimiter_from_text(text)
        except Exception as err:
            QgsMessageLog.logMessage(f"GeoBan France - Détection séparateur : {err}", "GeoBan France", Qgis_Info)
        return ';'

    def get_selected_delimiter_char(self, filepath):
        idx = self.importDelimiterCombo.currentIndex()
        if idx == 0:
            return self.detect_csv_delimiter(filepath)
        mapping = {1: ';', 2: ',', 3: '\t', 4: ' ', 5: '|'}
        return mapping.get(idx, ';')

    def on_delimiter_changed(self):
        filepath = self.importFilePath.text()
        if filepath and filepath.lower().endswith('.csv'):
            self.parse_import_file(filepath)

    def on_import_sheet_changed(self):
        filepath = self.importFilePath.text()
        if filepath and not filepath.lower().endswith('.csv'):
            self.parse_import_file(filepath, preserve_sheets=True)

    def browse_import_file(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Sélectionner un fichier",
            "",
            "Fichiers tabulaires (*.csv *.xlsx *.xls)",
        )
        if filepath:
            self.importFilePath.setText(filepath)
            self._import_cache.clear()
            self.parse_import_file(filepath)

    def _excel_layer_uri(self, filepath):
        if self.importSheetCombo.isVisible() and self.importSheetCombo.currentData():
            return self.importSheetCombo.currentData()
        return filepath

    def _normalize_headers(self, raw_header):
        """Retourne une liste de paires (index_colonne, nom_normalise) sans décalage d'indice."""
        result = []
        seen = {}
        for idx, col in enumerate(raw_header):
            name = str(col).lstrip('\ufeff').strip(' "\'\t\r\n')
            if not name:
                continue
            if name in seen:
                seen[name] += 1
                name = f"{name}_{seen[name]}"
            else:
                seen[name] = 1
            result.append((idx, name))
        return result

    def on_import_cols_changed(self):
        filepath = self.importFilePath.text()
        col_x = self.importColX.currentText()
        col_y = self.importColY.currentText()
        if not filepath or not col_x or not col_y or self.importModeCombo.currentIndex() != 0:
            return

        delim = self.get_selected_delimiter_char(filepath) if filepath.lower().endswith('.csv') else ';'
        detected_crs = self.auto_detect_crs_from_data(filepath, delim, col_x, col_y)

        if detected_crs == "EPSG:4326":
            self.importCrsSelector.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
            self.importCrsStatusLabel.setText("✔ Détecté : WGS 84 (EPSG:4326)")
            self.importCrsStatusLabel.setStyleSheet("color: #27ae60; font-weight: bold;")
        elif detected_crs == "EPSG:2154":
            self.importCrsSelector.setCrs(QgsCoordinateReferenceSystem("EPSG:2154"))
            self.importCrsStatusLabel.setText("✔ Détecté : Lambert 93 (EPSG:2154)")
            self.importCrsStatusLabel.setStyleSheet("color: #27ae60; font-weight: bold;")
        else:
            self.importCrsStatusLabel.setText("⚠️ Système non détecté — choisissez le SCR manuellement")
            self.importCrsStatusLabel.setStyleSheet("color: #e67e22; font-weight: bold;")

    def auto_detect_crs_from_data(self, filepath, delim, col_x, col_y):
        x_vals, y_vals = [], []
        try:
            if filepath.lower().endswith('.csv'):
                text, _ = read_csv_lines_auto_encoding(filepath)
                reader = csv.reader(io.StringIO(text), delimiter=delim)
                raw_header = next(reader, None)
                if not raw_header:
                    return "UNKNOWN"
                norm_pairs = self._normalize_headers(raw_header)
                col_map = {name: idx for idx, name in norm_pairs}
                if col_x not in col_map or col_y not in col_map:
                    return "UNKNOWN"
                x_idx, y_idx = col_map[col_x], col_map[col_y]

                for i, row in enumerate(reader):
                    if i >= 50:
                        break
                    if len(row) > max(x_idx, y_idx):
                        try:
                            vx = float(clean_numeric_str(row[x_idx]))
                            vy = float(clean_numeric_str(row[y_idx]))
                            if math.isfinite(vx) and math.isfinite(vy) and not (vx == 0.0 and vy == 0.0):
                                x_vals.append(vx)
                                y_vals.append(vy)
                        except ValueError:
                            continue
            else:
                layer = QgsVectorLayer(self._excel_layer_uri(filepath), "sample", "ogr")
                if layer.isValid():
                    fields = [f.name() for f in layer.fields()]
                    if col_x in fields and col_y in fields:
                        for i, feat in enumerate(layer.getFeatures()):
                            if i >= 50:
                                break
                            try:
                                vx = float(clean_numeric_str(feat[col_x]))
                                vy = float(clean_numeric_str(feat[col_y]))
                                if math.isfinite(vx) and math.isfinite(vy) and not (vx == 0.0 and vy == 0.0):
                                    x_vals.append(vx)
                                    y_vals.append(vy)
                            except ValueError:
                                continue
        except Exception as err:
            QgsMessageLog.logMessage(f"GeoBan France - Détection SCR import : {err}", "GeoBan France", Qgis_Info)

        if not x_vals or not y_vals:
            return "UNKNOWN"
        total = len(x_vals)
        wgs_count = sum(1 for x, y in zip(x_vals, y_vals) if -180.0 <= x <= 180.0 and -90.0 <= y <= 90.0)
        if wgs_count >= 0.9 * total:
            return "EPSG:4326"
        l93_count = sum(1 for x, y in zip(x_vals, y_vals) if 100000.0 <= x <= 1300000.0 and 6000000.0 <= y <= 7200000.0)
        if l93_count >= 0.9 * total:
            return "EPSG:2154"
        return "UNKNOWN"

    def parse_import_file(self, filepath, preserve_sheets=False):
        self.importRunButton.setEnabled(False)
        for cb in (self.importColX, self.importColY, self.importColAddr, self.importColPostal):
            cb.blockSignals(True)
            cb.clear()

        col_names = []
        try:
            if filepath.lower().endswith('.csv'):
                self.importDelimiterCombo.setEnabled(True)
                self.importSheetLabel.setVisible(False)
                self.importSheetCombo.setVisible(False)
                text, enc = read_csv_lines_auto_encoding(filepath)
                delim = self.get_selected_delimiter_char(filepath)
                delim_disp = {
                    "\t": "Tabulation",
                    ";": "Point-virgule (;)",
                    ",": "Virgule (,)",
                    " ": "Espace",
                    "|": "Barre verticale (|)",
                }.get(delim, delim)
                reader = csv.reader(io.StringIO(text), delimiter=delim)
                raw_header = next(reader, [])
                norm_pairs = self._normalize_headers(raw_header)
                col_names = [name for _, name in norm_pairs]
                self.importStatusLabel.setText(f"Séparateur : {delim_disp} | Encodage : {enc} ({len(col_names)} colonnes)")
                self.importStatusLabel.setStyleSheet("color: #008800; font-weight: bold;")
            else:
                self.importDelimiterCombo.setEnabled(False)
                if not preserve_sheets:
                    self.importSheetCombo.blockSignals(True)
                    self.importSheetCombo.clear()
                    probe = QgsVectorLayer(filepath, "probe", "ogr")
                    sublayers = probe.dataProvider().subLayers() if probe.isValid() else []
                    if len(sublayers) > 1:
                        for sub in sublayers:
                            parts = sub.split('!!::!!')
                            sheet_name = parts[1] if len(parts) > 1 else sub
                            self.importSheetCombo.addItem(sheet_name, f"{filepath}|layername={sheet_name}")
                        self.importSheetLabel.setVisible(True)
                        self.importSheetCombo.setVisible(True)
                    else:
                        self.importSheetLabel.setVisible(False)
                        self.importSheetCombo.setVisible(False)
                    self.importSheetCombo.blockSignals(False)

                layer = QgsVectorLayer(self._excel_layer_uri(filepath), "preview", "ogr")
                if layer.isValid():
                    col_names = [field.name() for field in layer.fields()]
                    self.importStatusLabel.setText(f"Fichier Excel ({len(col_names)} colonnes)")
                    self.importStatusLabel.setStyleSheet("color: #008800; font-weight: bold;")
                else:
                    QMessageBox.warning(self, "Import Excel", "Impossible de lire ce fichier Excel (format non pris en charge par GDAL/OGR).")
                    self.importStatusLabel.setText("Erreur de lecture Excel")
                    self.importStatusLabel.setStyleSheet("color: #cc0000;")
                    return

            self.importColX.addItems(col_names)
            self.importColY.addItems(col_names)
            self.importColAddr.addItems(col_names)
            self.importColPostal.addItem("(Aucune)")
            self.importColPostal.addItems(col_names)

            x_exact = {'x', 'lon', 'longitude', 'long', 'lng', 'coord_x', 'coordonnee_x', 'coordonnees_x', 'x_wgs84', 'lambert_x', 'easting'}
            y_exact = {'y', 'lat', 'latitude', 'coord_y', 'coordonnee_y', 'coordonnees_y', 'y_wgs84', 'lambert_y', 'northing'}
            addr_cands = {'adresse', 'address', 'adr', 'rue', 'voie', 'libelle', 'label', 'texte'}
            cp_cands = {'cp', 'code_postal', 'postcode', 'postal', 'codepostal', 'ville', 'commune', 'city'}

            best_x = best_y = best_addr = best_cp = -1
            for i, col in enumerate(col_names):
                cl = col.lower().strip()
                if best_x == -1 and cl in x_exact:
                    best_x = i
                elif best_y == -1 and cl in y_exact:
                    best_y = i
                if best_addr == -1 and any(c in cl for c in addr_cands):
                    best_addr = i
                if best_cp == -1 and any(c in cl for c in cp_cands):
                    best_cp = i

            if best_x == -1:
                for i, col in enumerate(col_names):
                    cl = col.lower().strip()
                    if any(cand in cl for cand in ('longitude', 'coord_x', 'lambert_x', 'x_')):
                        best_x = i
                        break
            if best_y == -1:
                for i, col in enumerate(col_names):
                    cl = col.lower().strip()
                    if any(cand in cl for cand in ('latitude', 'coord_y', 'lambert_y', 'y_')):
                        best_y = i
                        break

            if best_x != -1:
                self.importColX.setCurrentIndex(best_x)
            if best_y != -1:
                self.importColY.setCurrentIndex(best_y)
            if best_addr != -1:
                self.importColAddr.setCurrentIndex(best_addr)
            if best_cp != -1:
                self.importColPostal.setCurrentIndex(best_cp + 1)

            self.importRunButton.setEnabled(len(col_names) >= 1)
        except Exception as exc:
            QMessageBox.warning(self, "Erreur de lecture", f"Impossible d'analyser le fichier :\n{exc}")
            self.importStatusLabel.setText("Erreur de lecture")
            self.importStatusLabel.setStyleSheet("color: #cc0000;")
        finally:
            for cb in (self.importColX, self.importColY, self.importColAddr, self.importColPostal):
                cb.blockSignals(False)

        self.on_import_cols_changed()

    def _read_tabular_rows(self, filepath):
        """Lit toutes les lignes d'un CSV ou Excel sous forme (field_names, rows_list)."""
        if filepath.lower().endswith('.csv'):
            delim = self.get_selected_delimiter_char(filepath)
            text, _ = read_csv_lines_auto_encoding(filepath)
            reader = csv.reader(io.StringIO(text), delimiter=delim)
            raw_header = next(reader, None)
            if not raw_header:
                return [], []
            norm_pairs = self._normalize_headers(raw_header)
            field_names = [name for _, name in norm_pairs]
            col_indices = [idx for idx, _ in norm_pairs]
            rows = []
            for raw_row in reader:
                aligned = [raw_row[idx] if idx < len(raw_row) else '' for idx in col_indices]
                rows.append(aligned)
            return field_names, rows

        src_layer = QgsVectorLayer(self._excel_layer_uri(filepath), "src_excel", "ogr")
        if not src_layer.isValid():
            raise ValueError("Fichier Excel invalide ou illisible.")
        field_names = [f.name() for f in src_layer.fields()]
        rows = []
        for feat in src_layer.getFeatures():
            attrs = feat.attributes()
            aligned = [attrs[i] if i < len(attrs) else '' for i in range(len(field_names))]
            rows.append(aligned)
        return field_names, rows

    def run_import_layer(self):
        filepath = self.importFilePath.text()
        if not filepath:
            QMessageBox.warning(self, "Import", "Veuillez d'abord sélectionner un fichier CSV ou Excel.")
            return

        if self.importModeCombo.currentIndex() == 1:
            self._run_batch_geocode_import(filepath)
            return

        col_x = self.importColX.currentText()
        col_y = self.importColY.currentText()
        if not col_x or not col_y:
            QMessageBox.warning(self, "Import", "Veuillez sélectionner les colonnes X et Y.")
            return

        crs_selected = self.importCrsSelector.crs()
        layer_name = f"Import_{os.path.splitext(os.path.basename(filepath))[0]}"

        try:
            field_names, rows = self._read_tabular_rows(filepath)
            if not field_names:
                QMessageBox.warning(self, "Import", "Le fichier ne contient aucun en-tête.")
                return
            if col_x not in field_names or col_y not in field_names:
                QMessageBox.warning(self, "Import", "Colonnes X ou Y introuvables.")
                return

            x_idx = field_names.index(col_x)
            y_idx = field_names.index(col_y)

            mem_layer = QgsVectorLayer("Point?crs=EPSG:4326", layer_name, "memory")
            if crs_selected.isValid():
                mem_layer.setCrs(crs_selected)
            prov = mem_layer.dataProvider()
            prov.addAttributes([make_qgs_field(name, 'string') for name in field_names])
            mem_layer.updateFields()

            features_to_add = []
            rejected = 0
            for row in rows:
                try:
                    val_x = float(clean_numeric_str(row[x_idx]))
                    val_y = float(clean_numeric_str(row[y_idx]))
                    if not (math.isfinite(val_x) and math.isfinite(val_y)):
                        rejected += 1
                        continue
                except (ValueError, TypeError):
                    rejected += 1
                    continue

                feat = QgsFeature(mem_layer.fields())
                feat.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(val_x, val_y)))
                feat.setAttributes([None if v is None else str(v) for v in row])
                features_to_add.append(feat)

            if not features_to_add:
                QMessageBox.warning(self, "Import", "Aucun point valide trouvé avec des coordonnées numériques.")
                return

            prov.addFeatures(features_to_add)
            mem_layer.updateExtents()
            QgsProject.instance().addMapLayer(mem_layer)

            if mem_layer.featureCount() > 0:
                canvas = self.iface.mapCanvas()
                canvas_crs = canvas.mapSettings().destinationCrs()
                extent = mem_layer.extent()
                if mem_layer.crs() != canvas_crs:
                    try:
                        tr = QgsCoordinateTransform(mem_layer.crs(), canvas_crs, QgsProject.instance())
                        extent = tr.transformBoundingBox(extent)
                    except Exception as err:
                        QgsMessageLog.logMessage(f"GeoBan France - Reprojection emprise import : {err}", "GeoBan France", Qgis_Info)
                canvas.setExtent(extent)
                canvas.refresh()

            rej_msg = f" ({rejected} ligne(s) ignorée(s))" if rejected else ""
            self.iface.messageBar().pushMessage(
                "Import réussi",
                f"Couche « {mem_layer.name()} » ajoutée avec {len(features_to_add)} point(s){rej_msg}.",
                level=Qgis_Success,
                duration=5,
            )
        except Exception as exc:
            QMessageBox.warning(self, "Erreur d'import", f"Erreur lors de la création de la couche :\n{exc}")

    def _run_batch_geocode_import(self, filepath):
        col_addr = self.importColAddr.currentText()
        col_cp = self.importColPostal.currentText()
        if not col_addr:
            QMessageBox.warning(self, "Géocodage en lot", "Veuillez sélectionner la colonne contenant l'adresse.")
            return

        try:
            field_names, rows = self._read_tabular_rows(filepath)
        except Exception as exc:
            QMessageBox.warning(self, "Géocodage en lot", f"Lecture impossible :\n{exc}")
            return

        if not field_names or col_addr not in field_names:
            QMessageBox.warning(self, "Géocodage en lot", "Colonne d'adresse invalide.")
            return

        addr_idx = field_names.index(col_addr)
        cp_idx = field_names.index(col_cp) if (col_cp and col_cp != "(Aucune)" and col_cp in field_names) else -1

        rows_with_queries = []
        for row in rows:
            addr_val = str(row[addr_idx] or '').strip()
            cp_raw = row[cp_idx] if cp_idx != -1 else ''
            if isinstance(cp_raw, float) and cp_raw.is_integer():
                cp_val = str(int(cp_raw))
            else:
                cp_val = str(cp_raw or '').strip()
                if cp_val.endswith('.0') and cp_val[:-2].isdigit():
                    cp_val = cp_val[:-2]
            full_query = f"{addr_val} {cp_val}".strip() if cp_val else addr_val
            rows_with_queries.append((row, full_query))

        if not rows_with_queries:
            QMessageBox.warning(self, "Géocodage en lot", "Aucune ligne à géocoder.")
            return

        self._batch_field_names = field_names
        self._batch_layer_name = f"Geocode_{os.path.splitext(os.path.basename(filepath))[0]}"
        self.importRunButton.setEnabled(False)
        self.importCancelButton.setVisible(True)
        self.importProgressBar.setVisible(True)
        self.importProgressBar.setRange(0, len(rows_with_queries))
        self.importProgressBar.setValue(0)

        thread = self._start_channel_thread(
            'batch_geocode',
            lambda rid: BatchGeocodeThread(rows_with_queries, request_id=rid),
            self._on_batch_geocode_finished,
            self._on_batch_geocode_error,
        )
        thread.progress.connect(self._on_batch_geocode_progress)

    def _on_batch_geocode_progress(self, req_id, current, total):
        if self._is_cleaned_up or req_id != self._req_seq.get('batch_geocode'):
            return
        self.importProgressBar.setValue(current)

    def cancel_batch_geocode(self):
        self._req_seq['batch_geocode'] = self._req_seq.get('batch_geocode', 0) + 1
        thread = self._channel_threads.pop('batch_geocode', None)
        if thread is not None:
            thread.cancel()
        self.importRunButton.setEnabled(True)
        self.importCancelButton.setVisible(False)
        self.importProgressBar.setVisible(False)
        self.iface.messageBar().pushMessage(
            "Géocodage annulé",
            "Le géocodage en lot a été interrompu (aucune couche créée).",
            level=Qgis_Warning,
            duration=3,
        )

    def _on_batch_geocode_finished(self, geocoded_rows, failed_count):
        self.importRunButton.setEnabled(True)
        self.importCancelButton.setVisible(False)
        self.importProgressBar.setVisible(False)

        if not geocoded_rows:
            QMessageBox.warning(self, "Géocodage en lot", "Aucune adresse n'a pu être géocodée.")
            return

        mem_layer = QgsVectorLayer("Point?crs=EPSG:4326", self._batch_layer_name, "memory")
        prov = mem_layer.dataProvider()
        fields = [make_qgs_field(name, 'string') for name in self._batch_field_names]
        fields.append(make_qgs_field("adresse_ban", 'string'))
        fields.append(make_qgs_field("score_ban", 'string'))
        prov.addAttributes(fields)
        mem_layer.updateFields()

        features = []
        for row_vals, lon, lat, label, score in geocoded_rows:
            feat = QgsFeature(mem_layer.fields())
            feat.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(lon, lat)))
            attrs = [None if v is None else str(v) for v in row_vals] + [str(label), str(score)]
            feat.setAttributes(attrs)
            features.append(feat)

        prov.addFeatures(features)
        mem_layer.updateExtents()
        QgsProject.instance().addMapLayer(mem_layer)

        self.iface.messageBar().pushMessage(
            "Géocodage en lot terminé",
            f"{len(features)} adresse(s) géocodée(s), {failed_count} échec(s).",
            level=Qgis_Success,
            duration=5,
        )

    def _on_batch_geocode_error(self, err_msg):
        self.importRunButton.setEnabled(True)
        self.importCancelButton.setVisible(False)
        self.importProgressBar.setVisible(False)
        QMessageBox.warning(self, "Erreur de géocodage en lot", f"Erreur lors du géocodage :\n{err_msg}")


class dynaLocationMarker(QgsMapCanvasItem):
    """Marqueur cartographique circulaire animé pour les points localisés."""

    class aniObject(QObject):
        def __init__(self, parent=None):
            super().__init__(parent)
            self._size = 0
            self.startsize = 0
            self.maxsize = 32

        @pyqtProperty(int)
        def size(self):
            return self._size

        @size.setter
        def size(self, value):
            self._size = value

    def __init__(self, canvas, x, y, color):
        self.canvas = canvas
        self.color = color
        self.map_pos = QgsPointXY(x, y)
        self.aniObject = dynaLocationMarker.aniObject()
        super().__init__(canvas)
        self.setPos(self.toCanvasCoordinates(self.map_pos))
        self.anim = QPropertyAnimation(self.aniObject, b"size", self.aniObject)
        self.anim.setDuration(1000)
        self.anim.setStartValue(self.aniObject.startsize)
        self.anim.setEndValue(self.aniObject.maxsize)
        self.anim.setLoopCount(-1)
        self.anim.valueChanged.connect(self.value_changed)
        self.anim.start()

    @property
    def size(self):
        return self.aniObject.size

    @property
    def halfsize(self):
        return self.aniObject.maxsize / 2.0

    @property
    def maxsize(self):
        return self.aniObject.maxsize

    def value_changed(self, value):
        self.update()

    def paint(self, painter, option, widget):
        painter.setRenderHint(RenderHint_Antialiasing)
        painter.setBrush(self.color)
        painter.setPen(self.color)
        painter.drawEllipse(QPointF(0, 0), float(self.size), float(self.size))

    def boundingRect(self):
        margin = 4.0
        return QRectF(
            -self.maxsize - margin,
            -self.maxsize - margin,
            2.0 * (self.maxsize + margin),
            2.0 * (self.maxsize + margin),
        )

    def setCenter(self, map_pos):
        self.map_pos = map_pos
        self.setPos(self.toCanvasCoordinates(self.map_pos))

    def updatePosition(self):
        self.setCenter(self.map_pos)


class DialogReverseGeocodeTool(QgsMapToolEmitPoint):
    """Outil carte d'identification combinée adresse BAN + parcelle cadastrale IGN."""

    def __init__(self, canvas, dialog):
        super().__init__(canvas)
        self.canvas = canvas
        self.dialog = dialog
        self.setCursor(QCursor(Qt_CrossCursor))

    def canvasReleaseEvent(self, e):
        point_map = self.toMapCoordinates(e.pos())
        crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        crs_map = self.canvas.mapSettings().destinationCrs()
        transform = QgsCoordinateTransform(crs_map, crs_wgs84, QgsProject.instance())

        try:
            point_wgs84 = transform.transform(point_map)
        except Exception as err:
            QgsMessageLog.logMessage(f"GeoBan France - Erreur transformation point : {err}", "GeoBan France", Qgis_Info)
            return

        lon, lat = point_wgs84.x(), point_wgs84.y()

        self.dialog.identifierResultText.setPlainText("Recherche de l'adresse et de la parcelle en cours...")
        self.dialog.tabWidget.setCurrentWidget(self.dialog.identifier_tab)
        self.dialog.identifier_lon = lon
        self.dialog.identifier_lat = lat
        if hasattr(self.dialog, 'identifier_street_lon'):
            delattr(self.dialog, 'identifier_street_lon')
        if hasattr(self.dialog, 'identifier_street_lat'):
            delattr(self.dialog, 'identifier_street_lat')
        self.dialog.identifierStreetViewButton.setEnabled(True)
        self.dialog.identifierPanoramaxButton.setEnabled(True)

        self.dialog._start_channel_thread(
            'reverse_geocode',
            lambda rid: ReverseGeocodingThread(lon, lat, request_id=rid),
            self.on_finished,
            self.on_error,
        )

    def deactivate(self):
        if self.dialog is not None and hasattr(self.dialog, 'activateIdentifierButton'):
            self.dialog.activateIdentifierButton.setChecked(False)
            self.dialog.activateIdentifierButton.setText("Activer l'outil d'identification (clic carte)")
        super().deactivate()

    def on_finished(self, result):
        if self.dialog is None:
            return
        if not result or not isinstance(result, dict):
            self.dialog.identifierResultText.setPlainText("Aucune information trouvée à cet emplacement.")
            return

        ban_feat = result.get('ban')
        cad_feat = result.get('cadastre')
        text_parts = []

        if ban_feat:
            coords = ban_feat.get('geometry', {}).get('coordinates', [])
            if len(coords) >= 2:
                self.dialog.identifier_street_lon = coords[0]
                self.dialog.identifier_street_lat = coords[1]

            props = ban_feat.get('properties', {})
            label = props.get('label', 'Adresse inconnue')
            context = (props.get('context') or '').strip()
            postcode = (props.get('postcode') or '').strip()
            city = (props.get('city') or '').strip()
            dist = props.get('distance', '')
            dist_str = f" (à {dist} m)" if dist is not None and dist != '' else ""

            ban_lines = [f"ADRESSE BAN{dist_str} :", label]
            loc_parts = []
            if postcode:
                loc_parts.append(f"Code postal : {postcode}")
            if city:
                loc_parts.append(f"Commune : {city}")
            if loc_parts:
                ban_lines.append(" | ".join(loc_parts))
            if context:
                ban_lines.append(f"Contexte : {context}")
            text_parts.append("\n".join(ban_lines))

        if cad_feat:
            props_cad = cad_feat.get('properties', {})
            code_insee = props_cad.get('code_insee', '')
            section = props_cad.get('section', '')
            numero = props_cad.get('numero', '')
            contenance = props_cad.get('contenance', '')
            cad_lines = [
                "PARCELLE CADASTRALE (IGN) :",
                f"Commune (INSEE) : {code_insee}",
                f"Section : {section} | n° : {numero}",
            ]
            if contenance:
                cad_lines.append(f"Surface : {contenance} m²")
            text_parts.append("\n".join(cad_lines))

        if text_parts:
            self.dialog.identifierResultText.setPlainText("\n\n----------------------------------------\n\n".join(text_parts))
        else:
            self.dialog.identifierResultText.setPlainText("Aucune adresse ou parcelle trouvée à cet emplacement.")

    def on_error(self, err):
        if self.dialog is not None:
            self.dialog.identifierResultText.setPlainText(str(err))


class DialogStreetViewDirectTool(QgsMapToolEmitPoint):
    """Outil carte ouvrant Google Street View au clic (avec recalage asynchrone sur la voie)."""

    def __init__(self, canvas, dialog):
        super().__init__(canvas)
        self.canvas = canvas
        self.dialog = dialog
        self.setCursor(QCursor(Qt_CrossCursor))

    def canvasReleaseEvent(self, e):
        if self.dialog is None:
            return
        point_map = self.toMapCoordinates(e.pos())
        crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        crs_map = self.canvas.mapSettings().destinationCrs()
        transform = QgsCoordinateTransform(crs_map, crs_wgs84, QgsProject.instance())

        try:
            point_wgs84 = transform.transform(point_map)
        except Exception as err:
            QgsMessageLog.logMessage(f"GeoBan France - Erreur transformation Street View : {err}", "GeoBan France", Qgis_Info)
            return

        lon, lat = point_wgs84.x(), point_wgs84.y()
        self.dialog._open_street_view_async(lat, lon, provider='streetview')

    def deactivate(self):
        if self.dialog is not None and hasattr(self.dialog, 'activateStreetViewToolButton'):
            self.dialog.activateStreetViewToolButton.setChecked(False)
            self.dialog.activateStreetViewToolButton.setText("Outil clic direct Street View (pointer sur la carte)")
        super().deactivate()
