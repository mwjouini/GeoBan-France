# -*- coding: utf-8 -*-
"""
GeoBan France - Client API REST (Géoplateforme IGN / BAN, APICarto Cadastre, Panoramax)
Auteur : JOUINI Mohamed Wael
Licence : GNU GPL v2.0 or later
"""

from collections import OrderedDict
import json
import math
import re
import threading
import time
import urllib.parse

from qgis.PyQt.QtCore import QThread, QUrl, pyqtSignal
from qgis.PyQt.QtNetwork import QNetworkRequest
from qgis.core import Qgis, QgsBlockingNetworkRequest, QgsFeedback, QgsMessageLog

# Helpers de compatibilité QGIS 3.x / 4.x
Qgis_Info = getattr(getattr(Qgis, 'MessageLevel', Qgis), 'Info', 0)
Qgis_Warning = getattr(getattr(Qgis, 'MessageLevel', Qgis), 'Warning', 1)

# Domaines HTTPS autorisés (minimisés aux seuls hôtes utilisés)
ALLOWED_HOSTS = frozenset({
    'data.geopf.fr',
    'api-adresse.data.gouv.fr',
    'apicarto.ign.fr',
    'api.panoramax.xyz',
})

GEOPF_SEARCH_URL = 'https://data.geopf.fr/geocodage/search'
GEOPF_REVERSE_URL = 'https://data.geopf.fr/geocodage/reverse'
BAN_LEGACY_SEARCH_URL = 'https://api-adresse.data.gouv.fr/search/'
BAN_LEGACY_REVERSE_URL = 'https://api-adresse.data.gouv.fr/reverse/'
APICARTO_PARCELLE_URL = 'https://apicarto.ign.fr/api/cadastre/parcelle'
PANORAMAX_SEARCH_URL = 'https://api.panoramax.xyz/api/search'

USER_AGENT = b'GeoBan-France-QGIS/1.4.0'
INSEE_PATTERN = re.compile(r'^(?:\d{5}|2[AB]\d{3})$')

BAN_TYPE_LABELS_FR = {
    'housenumber': 'Numéro',
    'street': 'Voie',
    'locality': 'Lieu-dit',
    'municipality': 'Commune',
}


class RequestCancelledError(Exception):
    """Exception levée lorsqu'une requête réseau est annulée via QgsFeedback."""


class NonRetryableAPIError(RuntimeError):
    """Erreur HTTP client ou limite de débit (400, 429) ne devant pas déclencher de repli."""


class _ResponseCache:
    """Cache mémoire LRU borné avec durée de vie (TTL)."""

    def __init__(self, max_size=256, ttl_seconds=300):
        self._max_size = max_size
        self._ttl = ttl_seconds
        self._lock = threading.Lock()
        self._store = OrderedDict()

    def get(self, key):
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if now > expires_at:
                del self._store[key]
                return None
            self._store.move_to_end(key)
            return value

    def set(self, key, value):
        now = time.monotonic()
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = (now + self._ttl, value)
            while len(self._store) > self._max_size:
                self._store.popitem(last=False)

    def clear(self):
        with self._lock:
            self._store.clear()


_API_CACHE = _ResponseCache(max_size=256, ttl_seconds=300)


def clear_api_cache():
    """Vide le cache mémoire des appels API."""
    _API_CACHE.clear()


def _validate_https_url(url_str):
    """Vérifie que l'URL cible utilise HTTPS, un port standard, sans identifiants, vers un hôte autorisé."""
    if not isinstance(url_str, str) or not url_str:
        raise ValueError("URL invalide ou vide.")
    parsed = urllib.parse.urlparse(url_str)
    if parsed.scheme != 'https':
        raise ValueError("Seul le protocole HTTPS est autorisé.")
    if parsed.username or parsed.password:
        raise ValueError("Les identifiants dans l'URL sont interdits.")
    if parsed.port is not None and parsed.port != 443:
        raise ValueError(f"Port non autorisé : {parsed.port}")
    if parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"Hôte non autorisé : {parsed.hostname}")
    return url_str


def _apply_manual_redirect_policy(request):
    """Désactive les redirections automatiques inter-domaines si le binding Qt le supporte."""
    redirect_attr = getattr(
        getattr(QNetworkRequest, 'Attribute', QNetworkRequest),
        'RedirectPolicyAttribute',
        None,
    )
    redirect_enum = getattr(QNetworkRequest, 'RedirectPolicy', QNetworkRequest)
    manual_policy = getattr(redirect_enum, 'ManualRedirectPolicy', None)
    if redirect_attr is not None and manual_policy is not None:
        try:
            request.setAttribute(redirect_attr, manual_policy)
        except Exception as exc:
            QgsMessageLog.logMessage(f"GeoBan France - Politique de redirection : {exc}", "GeoBan France", Qgis_Info)


def _safe_int(val):
    try:
        return int(val) if val is not None else None
    except (TypeError, ValueError):
        return None


def safe_urlopen(url_str, timeout=10000, feedback=None, force_refresh=False):
    """Exécute une requête HTTPS via QgsBlockingNetworkRequest avec validation stricte, cache et annulation."""
    _validate_https_url(url_str)

    if feedback is not None and feedback.isCanceled():
        raise RequestCancelledError("Requête annulée.")

    if not force_refresh:
        cached = _API_CACHE.get(url_str)
        if cached is not None:
            return cached

    req = QgsBlockingNetworkRequest()
    request = QNetworkRequest(QUrl(url_str))
    request.setRawHeader(b'User-Agent', USER_AGENT)
    _apply_manual_redirect_policy(request)
    if hasattr(request, 'setTransferTimeout') and timeout:
        request.setTransferTimeout(int(timeout))

    err = req.get(request, forceRefresh=force_refresh, feedback=feedback)

    if feedback is not None and feedback.isCanceled():
        raise RequestCancelledError("Requête annulée.")

    reply = req.reply()
    if reply is not None and hasattr(reply, 'url'):
        final_url = reply.url().toString()
        if final_url:
            _validate_https_url(final_url)

    status_attr = getattr(
        getattr(QNetworkRequest, 'Attribute', QNetworkRequest),
        'HttpStatusCodeAttribute',
        None,
    )
    status_code = None
    if reply is not None and status_attr is not None:
        try:
            status_code = _safe_int(reply.attribute(status_attr))
        except Exception:
            status_code = None

    no_error = getattr(getattr(QgsBlockingNetworkRequest, 'ErrorCode', QgsBlockingNetworkRequest), 'NoError', 0)
    if err != no_error or (status_code is not None and status_code >= 300):
        if status_code == 429:
            raise NonRetryableAPIError("Trop de requêtes envoyées à l'API (HTTP 429). Patientez quelques secondes.")
        if status_code == 400:
            raise NonRetryableAPIError("Requête invalide (HTTP 400). Vérifiez les critères saisis.")
        if status_code is not None and status_code >= 400:
            raise RuntimeError(f"Erreur HTTP {status_code} lors de l'appel au service distant.")
        if status_code is not None and 300 <= status_code < 400:
            raise RuntimeError(f"Redirection HTTP {status_code} bloquée par la politique de sécurité.")
        raise RuntimeError(f"Erreur réseau : {req.errorMessage()}")

    raw_bytes = reply.content().data() if reply is not None else b''
    text = raw_bytes.decode('utf-8', errors='replace')
    _API_CACHE.set(url_str, text)
    return text


def fetch_json_checked(url_str, timeout=10000, feedback=None, force_refresh=False):
    """Télécharge et valide une réponse JSON objet/GeoJSON."""
    text = safe_urlopen(url_str, timeout=timeout, feedback=feedback, force_refresh=force_refresh)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Réponse JSON invalide reçue du serveur : {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Format de réponse inattendu (objet JSON attendu).")
    return data


def fetch_geocodage_features(endpoint_kind, params, timeout=10000, feedback=None):
    """Interroge la Géoplateforme IGN avec repli automatique sur l'API BAN historique."""
    if endpoint_kind == 'search':
        primary_base, fallback_base = GEOPF_SEARCH_URL, BAN_LEGACY_SEARCH_URL
    elif endpoint_kind == 'reverse':
        primary_base, fallback_base = GEOPF_REVERSE_URL, BAN_LEGACY_REVERSE_URL
    else:
        raise ValueError(f"Type d'endpoint inconnu : {endpoint_kind}")

    query_str = urllib.parse.urlencode(params)
    primary_url = f"{primary_base}?{query_str}"
    fallback_url = f"{fallback_base}?{query_str}"

    try:
        data = fetch_json_checked(primary_url, timeout=timeout, feedback=feedback)
    except (RequestCancelledError, NonRetryableAPIError):
        raise
    except Exception as primary_err:
        QgsMessageLog.logMessage(
            f"GeoBan France - Repli vers BAN historique après erreur Géoplateforme : {primary_err}",
            "GeoBan France",
            Qgis_Info,
        )
        data = fetch_json_checked(fallback_url, timeout=timeout, feedback=feedback)

    features = data.get('features', [])
    if not isinstance(features, list):
        raise ValueError("Structure GeoJSON invalide ('features' doit être une liste).")
    return features


def normalize_insee_and_arr(code_insee):
    """Normalise un code INSEE et gère les arrondissements de Paris, Lyon et Marseille pour APICarto."""
    code = (code_insee or '').strip().upper()
    if not code:
        return '', ''
    if not INSEE_PATTERN.match(code):
        raise ValueError("Code INSEE invalide (5 caractères attendus, ex. 75101, 2A004 ou 97105).")

    # Paris (75101..75120) -> 75056 + code_arr=101..120
    if code.startswith('751') and code[3:].isdigit() and 1 <= int(code[3:]) <= 20:
        return '75056', code[2:]
    # Lyon (69381..69389) -> 69123 + code_arr=381..389
    if code.startswith('6938') and code[4:].isdigit() and 1 <= int(code[4:]) <= 9:
        return '69123', code[2:]
    # Marseille (13201..13216) -> 13055 + code_arr=201..216
    if code.startswith('132') and code[3:].isdigit() and 1 <= int(code[3:]) <= 16:
        return '13055', code[2:]

    return code, ''


def build_cadastre_params(code_insee=None, section=None, numero=None, prefixe=None):
    """Construit et valide les paramètres APICarto Cadastre."""
    params = {}
    insee_norm, code_arr = normalize_insee_and_arr(code_insee)
    if insee_norm:
        params['code_insee'] = insee_norm
    if code_arr:
        params['code_arr'] = code_arr

    sec = (section or '').strip().upper()
    pref = (prefixe or '').strip().upper()

    # Si l'utilisateur saisit des lettres dans le préfixe alors que la section est vide, l'interpréter en section.
    if pref and not sec and not pref.isdigit():
        sec = pref
        pref = ''

    if sec:
        if not sec.isalnum():
            raise ValueError("Section cadastrale invalide (lettres et chiffres uniquement).")
        params['section'] = sec
    if numero and str(numero).strip():
        num_clean = str(numero).strip().upper()
        if not num_clean.isalnum():
            raise ValueError("Numéro de parcelle invalide.")
        params['numero'] = num_clean.zfill(4)
    if pref and pref.isdigit():
        params['prefixe'] = pref.zfill(3)
    return params


def _validate_lon_lat(lon, lat):
    lon_f, lat_f = float(lon), float(lat)
    if not (math.isfinite(lon_f) and math.isfinite(lat_f)):
        raise ValueError("Coordonnées géographiques non finies.")
    return lon_f, lat_f


class BANSearchThread(QThread):
    """Thread annulable de recherche d'adresses (Géoplateforme IGN / BAN)."""

    results_ready = pyqtSignal(int, list)
    error = pyqtSignal(int, str)

    def __init__(self, query, postcode=None, citycode=None, search_type=None, limit=20, request_id=0, parent=None):
        super().__init__(parent)
        self.query = query
        self.postcode = postcode
        self.citycode = citycode
        self.search_type = search_type
        self.limit = limit
        self.request_id = request_id
        self.feedback = QgsFeedback()

    def cancel(self):
        """Annule proprement la requête réseau associée."""
        self.feedback.cancel()

    def run(self):
        try:
            params = {'q': self.query, 'limit': self.limit}
            if self.postcode:
                params['postcode'] = self.postcode
            if self.citycode:
                params['citycode'] = self.citycode
            if self.search_type:
                params['type'] = self.search_type

            features = fetch_geocodage_features('search', params, feedback=self.feedback)
            if not self.feedback.isCanceled():
                self.results_ready.emit(self.request_id, features)
        except RequestCancelledError:
            return
        except Exception as exc:
            if not self.feedback.isCanceled():
                self.error.emit(self.request_id, str(exc))


class CadastreSearchThread(QThread):
    """Thread annulable de recherche cadastrale APICarto IGN."""

    results_ready = pyqtSignal(int, list)
    error = pyqtSignal(int, str)

    def __init__(self, code_insee=None, section=None, numero=None, prefixe=None, lon=None, lat=None, request_id=0, parent=None):
        super().__init__(parent)
        self.code_insee = code_insee
        self.section = section
        self.numero = numero
        self.prefixe = prefixe
        self.lon = lon
        self.lat = lat
        self.request_id = request_id
        self.feedback = QgsFeedback()

    def cancel(self):
        """Annule proprement la requête réseau associée."""
        self.feedback.cancel()

    def run(self):
        try:
            if self.lon is not None and self.lat is not None:
                lon_f, lat_f = _validate_lon_lat(self.lon, self.lat)
                geom_json = json.dumps({'type': 'Point', 'coordinates': [lon_f, lat_f]})
                url = f"{APICARTO_PARCELLE_URL}?geom={urllib.parse.quote(geom_json)}"
            else:
                params = build_cadastre_params(
                    code_insee=self.code_insee,
                    section=self.section,
                    numero=self.numero,
                    prefixe=self.prefixe,
                )
                url = f"{APICARTO_PARCELLE_URL}?{urllib.parse.urlencode(params)}"

            data = fetch_json_checked(url, feedback=self.feedback)
            features = data.get('features', [])
            if not isinstance(features, list):
                raise ValueError("Réponse APICarto invalide.")
            if not self.feedback.isCanceled():
                self.results_ready.emit(self.request_id, features)
        except RequestCancelledError:
            return
        except Exception as exc:
            if not self.feedback.isCanceled():
                self.error.emit(self.request_id, str(exc))


class ReverseGeocodingThread(QThread):
    """Thread annulable d'identification combinée (Géoplateforme/BAN + Cadastre IGN)."""

    results_ready = pyqtSignal(int, dict)
    error = pyqtSignal(int, str)

    def __init__(self, lon, lat, request_id=0, parent=None):
        super().__init__(parent)
        self.lon, self.lat = _validate_lon_lat(lon, lat)
        self.request_id = request_id
        self.feedback = QgsFeedback()

    def cancel(self):
        """Annule proprement les requêtes réseau associées."""
        self.feedback.cancel()

    def run(self):
        result = {'ban': None, 'cadastre': None}

        try:
            features_ban = fetch_geocodage_features(
                'reverse',
                {'lon': self.lon, 'lat': self.lat},
                feedback=self.feedback,
            )
            if features_ban:
                result['ban'] = features_ban[0]
        except RequestCancelledError:
            return
        except Exception as err_ban:
            QgsMessageLog.logMessage(f"GeoBan France - Géocodage inverse BAN : {err_ban}", "GeoBan France", Qgis_Info)

        try:
            geom_json = json.dumps({'type': 'Point', 'coordinates': [self.lon, self.lat]})
            url_cad = f"{APICARTO_PARCELLE_URL}?geom={urllib.parse.quote(geom_json)}"
            data_cad = fetch_json_checked(url_cad, feedback=self.feedback)
            features_cad = data_cad.get('features', [])
            if isinstance(features_cad, list) and features_cad:
                result['cadastre'] = features_cad[0]
        except RequestCancelledError:
            return
        except Exception as err_cad:
            QgsMessageLog.logMessage(f"GeoBan France - Géocodage inverse Cadastre : {err_cad}", "GeoBan France", Qgis_Info)

        if self.feedback.isCanceled():
            return

        if result['ban'] or result['cadastre']:
            self.results_ready.emit(self.request_id, result)
        else:
            self.error.emit(self.request_id, "Aucune adresse ou parcelle trouvée à cet emplacement.")


class StreetSnapThread(QThread):
    """Thread annulable pour recaler un clic sur la voie la plus proche (Street View / Panoramax)."""

    results_ready = pyqtSignal(int, float, float, str, str)
    error = pyqtSignal(int, str)

    def __init__(self, lat, lon, provider='streetview', request_id=0, parent=None):
        super().__init__(parent)
        self.lon, self.lat = _validate_lon_lat(lon, lat)
        self.provider = provider
        self.request_id = request_id
        self.feedback = QgsFeedback()

    def cancel(self):
        """Annule proprement la requête réseau."""
        self.feedback.cancel()

    def run(self):
        snap_lat, snap_lon = self.lat, self.lon
        pic_id = ''
        try:
            if self.provider == 'panoramax':
                params = {
                    'place_position': f"{self.lon},{self.lat}",
                    'place_distance': '0-80',
                    'limit': 1,
                }
                url = f"{PANORAMAX_SEARCH_URL}?{urllib.parse.urlencode(params)}"
                data = fetch_json_checked(url, timeout=6000, feedback=self.feedback)
                features = data.get('features', [])
                if isinstance(features, list) and features:
                    feat = features[0]
                    pic_id = str(feat.get('id', '') or '')
                    coords = feat.get('geometry', {}).get('coordinates', [])
                    if len(coords) >= 2:
                        snap_lon, snap_lat = _validate_lon_lat(coords[0], coords[1])
            else:
                features = fetch_geocodage_features(
                    'reverse',
                    {'lon': self.lon, 'lat': self.lat, 'limit': 1},
                    timeout=6000,
                    feedback=self.feedback,
                )
                if features:
                    coords = features[0].get('geometry', {}).get('coordinates', [])
                    if len(coords) >= 2:
                        snap_lon, snap_lat = _validate_lon_lat(coords[0], coords[1])
        except RequestCancelledError:
            return
        except Exception as exc:
            QgsMessageLog.logMessage(f"GeoBan France - Recalage vue rue ({self.provider}) : {exc}", "GeoBan France", Qgis_Info)

        if not self.feedback.isCanceled():
            self.results_ready.emit(self.request_id, snap_lat, snap_lon, self.provider, pic_id)


class BatchGeocodeThread(QThread):
    """Thread annulable de géocodage d'adresses en lot (Import CSV/Excel)."""

    progress = pyqtSignal(int, int, int)
    results_ready = pyqtSignal(int, list, int)
    error = pyqtSignal(int, str)

    def __init__(self, rows_with_queries, request_id=0, parent=None):
        super().__init__(parent)
        self.rows_with_queries = rows_with_queries
        self.request_id = request_id
        self.feedback = QgsFeedback()

    def cancel(self):
        """Interrompt le géocodage en lot."""
        self.feedback.cancel()

    def _interruptible_pause(self, total_ms=40):
        step = 10
        elapsed = 0
        while elapsed < total_ms:
            if self.feedback.isCanceled():
                return False
            self.msleep(step)
            elapsed += step
        return not self.feedback.isCanceled()

    def run(self):
        total = len(self.rows_with_queries)
        geocoded_rows = []
        failed_count = 0
        try:
            for idx, (row_values, query) in enumerate(self.rows_with_queries, start=1):
                if self.feedback.isCanceled():
                    return
                query_clean = (query or '').strip()
                if len(query_clean) < 3:
                    failed_count += 1
                    self.progress.emit(self.request_id, idx, total)
                    continue
                try:
                    features = fetch_geocodage_features(
                        'search',
                        {'q': query_clean, 'limit': 1},
                        timeout=8000,
                        feedback=self.feedback,
                    )
                    if features:
                        feat = features[0]
                        coords = feat.get('geometry', {}).get('coordinates', [])
                        props = feat.get('properties', {})
                        if len(coords) >= 2:
                            lon_f, lat_f = _validate_lon_lat(coords[0], coords[1])
                            geocoded_rows.append((
                                row_values,
                                lon_f,
                                lat_f,
                                props.get('label', ''),
                                props.get('score', ''),
                            ))
                        else:
                            failed_count += 1
                    else:
                        failed_count += 1
                except RequestCancelledError:
                    return
                except Exception as exc:
                    QgsMessageLog.logMessage(f"GeoBan France - Lot ligne {idx} : {exc}", "GeoBan France", Qgis_Warning)
                    failed_count += 1

                if self.feedback.isCanceled():
                    return
                self.progress.emit(self.request_id, idx, total)
                if idx < total and not self._interruptible_pause(40):
                    return

            if not self.feedback.isCanceled():
                self.results_ready.emit(self.request_id, geocoded_rows, failed_count)
        except Exception as exc:
            if not self.feedback.isCanceled():
                self.error.emit(self.request_id, str(exc))
