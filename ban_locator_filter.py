# -*- coding: utf-8 -*-
"""
GeoBan France - Filtre Locator QGIS
Auteur : JOUINI Mohamed Wael
Licence : GNU GPL v2.0 or later
"""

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
    if hasattr(QgsLocatorFilter, 'Flag') and hasattr(QgsLocatorFilter.Flag, 'FlagFast'):
        return QgsLocatorFilter.Flag.FlagFast
    if hasattr(QgsLocatorFilter, 'FlagFast'):
        return QgsLocatorFilter.FlagFast
    return QgsLocatorFilter.Flags()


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
        return _locator_fast_flag()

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
                postcode = props.get('postcode', '')

                result = QgsLocatorResult()
                result.filter = self
                result.displayString = props.get('label', '')
                result.description = f"Type : {type_fr} | Code postal : {postcode}"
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
            canvas.setCenter(point)
            canvas.zoomScale(2500)
            canvas.refresh()
        except Exception as exc:
            QgsMessageLog.logMessage(f"Erreur centrage Locator BAN : {exc}", "GeoBan France", Qgis_Warning)
