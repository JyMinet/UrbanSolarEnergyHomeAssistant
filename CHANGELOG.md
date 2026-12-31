**1.1.1b2 — préversion locale complète**

Cette version intègre le complément de réévaluation des dépendances à la préversion corrigée 1.1.1b1. Elle se distribue comme dépôt personnalisé HACS, sans référencement dans son catalogue officiel.

- Huit tests de contrôle du backend JSON et de sa compatibilité HA sont intégrés ; la suite contient 185 tests.
- La notice et l’analyse d’applicabilité distinguent les cinq avis d’inventaire de l’exposition réelle : quatre avis orjson traités par le remplacement officiel MeteorJSON, et un avis Pillow ImageMath sans chemin pertinent identifié dans le composant.
- Les rapports de validation sont régénérés pour la version 1.1.1b2.
- La procédure d’installation différée, les preuves, le manifeste de contenu et les empreintes de l’archive sont inclus.

Les huit modules Python d’exécution sont identiques à ceux de 1.1.1b1. Le manifeste porte la version 1.1.1b2 ; les dépendances et la cible HA 2026.12.4 sont conservées. Les corrections de calcul et de confidentialité de la préversion précédente sont toutes incluses.

Base amont : Ducatel/UrbanSolarEnergyHomeAssistant, commit `10ff84c2cd6ab182406f6d41abdfd07ac4c855c5`. Licence MIT conservée. La validation avec un compte réel reste une recette ultérieure.
