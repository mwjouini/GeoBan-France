# -*- coding: utf-8 -*-
"""
GeoBan France - Extension QGIS
Auteur : JOUINI Mohamed Wael
Licence : GNU GPL v2.0 or later
"""


def classFactory(iface):
    """Instancie le plugin principal pour l'interface QGIS."""
    try:
        from .recherche_france import RechercheFrance
    except (ImportError, ValueError):
        from recherche_france import RechercheFrance
    return RechercheFrance(iface)
