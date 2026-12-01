# Feuille de route (ROADMAP) — GeoBan France

Les évolutions futures ci-dessous sont priorisées selon la valeur ajoutée pour les utilisateurs SIG et l'effort technique estimé.

| Priorité | Évolution proposée | Valeur utilisateur | Effort estimé | Cible |
| :--- | :--- | :--- | :--- | :--- |
| **P1 (Haute)** | **Couche vectorielle / tuiles Panoramax native dans QGIS** : afficher la couverture photo Panoramax (couverture vectorielle MVT/GeoJSON) directement dans QGIS sans dépendance à des tuiles Google non officielles. | Élevée (données ouvertes souveraines, fiabilité long terme) | Moyen (1-2 j) | v1.5.0 |
| **P1 (Haute)** | **Autocomplétion des communes (code INSEE) dans l'onglet Cadastre** : rechercher la commune par son nom (ex. « Lyon 3e ») sans connaître son code INSEE par cœur. | Très élevée (gain de temps majeur en saisie) | Faible (0,5 j) | v1.5.0 |
| **P1 (Haute)** | **Export direct PDF / PNG depuis l'onglet Outils SIG** et choix du modèle de mise en page (A4 Portrait / Paysage, A3). | Élevée (productivité cartographique) | Faible (0,5-1 j) | v1.5.0 |
| **P2 (Moyenne)** | **Cache disque persistant optionnel & limiteur de débit adaptatif** pour les gros lots de géocodage (> 1 000 lignes) avec reprise sur incident. | Moyenne à élevée (géocodage massif fiable) | Moyen (1 j) | v1.6.0 |
| **P2 (Moyenne)** | **Support des requêtes cadastrales multi-parcelles / feuille entière** (téléchargement d'une section complète ou sélection polygonale sur le canevas). | Élevée (études foncières / urbanisme) | Moyen (1,5 j) | v1.6.0 |
| **P2 (Moyenne)** | **Enrichissement d'adresse / parcelle via API DVF (Demandes de Valeurs Foncières) et GPU (Géoportail de l'Urbanisme / PLU)** dans l'onglet Identifier. | Très élevée (contexte foncier et réglementaire) | Élevé (2-3 j) | v1.7.0 |
| **P3 (Basse)** | **Internationalisation (`.ts` / `.qm`) anglais / français** et profils d'interface configurables (dockable `QDockWidget` en option). | Moyenne (ergonomie avancée dans QGIS) | Moyen (1,5 j) | v1.7.0 |
| **P3 (Basse)** | **Intégration CI GitHub Actions** : exécution automatique de `flake8`, `bandit` et de la suite `unittest` à chaque PR. | Élevée (non-régression continue) | Faible (0,5 j) | v1.5.0 |
