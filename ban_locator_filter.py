# -*- coding: utf-8 -*-
"""
GeoBan France - Filtre Locator QGIS
Auteur : JOUINI Mohamed Wael
Licence : GNU GPL v2.0 or later
"""

from qgis.PyQt.QtCore import QSettings
from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsLocatorFilter,
    QgsLocatorResult,
    QgsMessageLog,
    QgsPointXY,
    QgsProject,
)

try:
    from .api_client import BAN_TYPE_LABELS_FR, RequestCancelledError, fetch_geocodage_features
except (ImportError, ValueError):
    from api_client import BAN_TYPE_LABELS_FR, RequestCancelledError, fetch_geocodage_features

# Helpers de compatibilité QGIS 3.x / 4.x
Qgis_Warning = getattr(getattr(Qgis, 'MessageLevel', Qgis), 'Warning', 1)


def _locator_fast_flag():
    """Retourne le drapeau FlagFast compatible QGIS 3 (Qt5) et QGIS 4 (Qt6)."""
    flag_cls = getattr(QgsLocatorFilter, 'Flag', None)
    if flag_cls is not None and hasattr(flag_cls, 'FlagFast'):
        return flag_cls.FlagFast
    return getattr(QgsLocatorFilter, 'FlagFast', None)


class BanLocatorFilter(QgsLocatorFilter):
    """Filtre de recherche rapide BAN intégré à la barre Locator de QGIS."""

    def __init__(self, plugin):
        super().__init__(None)
        self.plugin = plugin

    def clone(self):
        return BanLocatorFilter(self.plugin)

    def name(self):
        return "recherche_adresse_ban"

    def prefix(self):
        return "ban"

    def displayName(self):
        return "Adresses BAN (France)"

    def flags(self):
        flag = _locator_fast_flag()
        return flag if flag is not None else super().flags()

    def fetchResults(self, search, context, feedback):
        query = (search or '').strip()
        if len(query) < 3:
            return

        try:
            features = fetch_geocodage_features(
                'search',
                {'q': query, 'limit': 5},
                timeout=8000,
                feedback=feedback,
            )

            for feature in features:
                if feedback is not None and feedback.isCanceled():
                    return

                props = feature.get('properties', {})
                coords = feature.get('geometry', {}).get('coordinates', [])
                if not isinstance(coords, list) or len(coords) < 2:
                    continue

                raw_type = props.get('type', '')
                type_fr = BAN_TYPE_LABELS_FR.get(raw_type, raw_type or 'Adresse')
                postcode = (props.get('postcode') or '').strip()
                desc_parts = [f"Type : {type_fr}"]
                if postcode:
                    desc_parts.append(f"Code postal : {postcode}")

                result = QgsLocatorResult()
                result.filter = self
                result.displayString = props.get('label', '')
                result.description = " | ".join(desc_parts)
                result.userData = {
                    'lon': float(coords[0]),
                    'lat': float(coords[1]),
                    'label': props.get('label', ''),
                    'properties': props,
                    'geometry': feature.get('geometry', {}),
                }
                self.resultFetched.emit(result)
        except RequestCancelledError:
            return
        except Exception as exc:
            QgsMessageLog.logMessage(f"Erreur Locator BAN : {exc}", "GeoBan France", Qgis_Warning)

    def triggerResult(self, result):
        data = result.userData
        if not data:
            return

        try:
            lon, lat = float(data['lon']), float(data['lat'])
            crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
            canvas = self.plugin.iface.mapCanvas()
            crs_map = canvas.mapSettings().destinationCrs()
            transform = QgsCoordinateTransform(crs_wgs84, crs_map, QgsProject.instance())
            point = transform.transform(QgsPointXY(lon, lat))
            zoom_scale = QSettings().value("geoban/zoom_level", 2500, type=int)
            canvas.setCenter(point)
            if canvas.scale() > zoom_scale:
                canvas.zoomScale(zoom_scale)
            canvas.refresh()
        except Exception as exc:
            QgsMessageLog.logMessage(f"Erreur centrage Locator BAN : {exc}", "GeoBan France", Qgis_Warning)
