# -*- coding: utf-8 -*-
"""
GeoBan France - Module d'intégration QGIS (Menu & Barre d'outils)
Auteur : JOUINI Mohamed Wael
Licence : GNU GPL v2.0 or later
"""

import os

try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction

from qgis.PyQt.QtGui import QIcon

try:
    from .recherche_dialog import RechercheDialog, toggle_street_view_coverage_layer
except (ImportError, ValueError):
    from recherche_dialog import RechercheDialog, toggle_street_view_coverage_layer

try:
    from .ban_locator_filter import BanLocatorFilter
except (ImportError, ValueError):
    from ban_locator_filter import BanLocatorFilter


class RechercheFrance:
    """Point d'entrée principal du plugin GeoBan France dans QGIS."""

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.actions = []
        self.menu = 'GeoBan France'
        self.dialog = None
        self.locator_filter = None

    def initGui(self):
        icon_path = os.path.join(self.plugin_dir, 'icon.png')
        self.action = QAction(QIcon(icon_path), 'GeoBan France', self.iface.mainWindow())
        self.action.triggered.connect(self.run)

        self.iface.addPluginToMenu(self.menu, self.action)
        self.iface.addToolBarIcon(self.action)
        self.actions.append(self.action)

        self.sv_layer_action = QAction("Afficher la couverture Street View (lignes bleues)", self.iface.mainWindow())
        self.sv_layer_action.triggered.connect(self.toggle_sv_layer)
        self.iface.addPluginToMenu(self.menu, self.sv_layer_action)
        self.actions.append(self.sv_layer_action)

        self.sv_click_action = QAction("Outil clic direct Street View", self.iface.mainWindow())
        self.sv_click_action.triggered.connect(self.activate_sv_tool)
        self.iface.addPluginToMenu(self.menu, self.sv_click_action)
        self.actions.append(self.sv_click_action)

        self.locator_filter = BanLocatorFilter(self)
        self.iface.registerLocatorFilter(self.locator_filter)

    def unload(self):
        if self.dialog is not None:
            try:
                self.dialog.cleanup()
                self.dialog.close()
                if not self.dialog.has_running_threads():
                    self.dialog.deleteLater()
            except RuntimeError:
                self.dialog = None
            self.dialog = None

        for action in self.actions:
            self.iface.removePluginMenu(self.menu, action)
            self.iface.removeToolBarIcon(action)
            action.deleteLater()
        self.actions.clear()

        if self.locator_filter:
            self.iface.deregisterLocatorFilter(self.locator_filter)
            self.locator_filter = None

    def run(self):
        if not self.dialog:
            self.dialog = RechercheDialog(self.iface, self.iface.mainWindow())
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def toggle_sv_layer(self):
        if self.dialog is not None:
            self.dialog.toggle_street_view_layer()
        else:
            toggle_street_view_coverage_layer(self.iface)

    def activate_sv_tool(self):
        if not self.dialog:
            self.dialog = RechercheDialog(self.iface, self.iface.mainWindow())
        self.dialog.tabWidget.setCurrentWidget(self.dialog.identifier_tab)
        self.dialog.activateStreetViewToolButton.setChecked(True)
        self.dialog.toggle_street_view_tool(True)
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
