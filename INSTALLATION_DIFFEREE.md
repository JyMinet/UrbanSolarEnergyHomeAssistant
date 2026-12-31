**Urban Solar Energy 1.1.1b2 — procédure à conserver pour une installation ultérieure**

Cette livraison est une préversion locale non officielle. Aucun installateur automatique n’est inclus et aucune installation n’a été effectuée pendant sa préparation. La licence, le code, les tests, les rapports et les empreintes sont dans l’archive complète.

**Avant d’utiliser le composant**, lire README.md, SECURITY.md, DEPENDENCY_APPLICABILITY.md et VALIDATION.md. La cible testée est Home Assistant 2026.12.4 avec Python 3.14 ; le fichier HACS annonce ce minimum. Une autre version de HA devra être évaluée avant utilisation. Le composant couvre l’injection et les données BMS ; la compatibilité avec votre offre commerciale et les données réelles reste à confirmer.

Pour une première recette, utiliser une instance HA séparée avec une configuration vierge. Le stockage des identifiants est celui de HA : utiliser un mot de passe Urban Solar unique et protéger les fichiers et sauvegardes. Une sauvegarde de la future instance principale permettra une restauration avant toute installation sur celle-ci.

**Le jour où l’installation sera décidée :**

1. Vérifier l’empreinte SHA-256 de l’archive avec le fichier `.sha256` livré à côté. Après extraction, `FILES.sha256` permet de contrôler le contenu. Une empreinte détecte une différence de fichier ; elle n’est pas une signature de l’auteur.
2. Extraire le dossier `urban-solar-energy-1.1.1b2/`. Le composant à copier est uniquement `custom_components/urban_solar_energy/`.
3. Dans l’instance de laboratoire, placer ce dossier sous `/config/custom_components/urban_solar_energy/`. Conserver notamment `manifest.json`, les traductions et les images de marque. Ne pas copier un environnement virtuel ni installer les dépendances de test dans HA.
4. Redémarrer cette instance HA puis ajouter « Urban Solar Energy » dans Paramètres > Appareils et services. Saisir les identifiants et le PDL exclusivement dans l’interface de cette instance.
5. Garder initialement la période de 24 heures et la valorisation estimée désactivée. Comparer les chiffres au portail : plusieurs mois, changement de tarif, cagnotte, date du dernier relevé complet et indicateurs de complétude.
6. Vérifier la réauthentification, les échecs de récupération et le passage de mois. Les tests de cette livraison simulent les réponses HTTP ; la connexion avec le fournisseur réel n’a pas été testée.
7. Envisager l’instance principale après cette recette. Conserver cette archive et les résultats du laboratoire pour pouvoir revenir à l’état précédent.

Les chemins d’entités dépendent des noms attribués par HA ; sélectionner les entités effectivement créées. Les identifiants internes sont conservés pour une éventuelle migration depuis une version précédente, mais les noms personnalisés et les anciennes statistiques peuvent demander un examen. Le code ne répare pas automatiquement les statistiques passées.

**La variante publiée se sélectionne comme dépôt personnalisé HACS.** Une mise à jour officielle ultérieure peut remplacer les fichiers d’une variante locale ; comparer ses changements avant de l’accepter. La livraison ne crée aucun dépôt ni aucune mise à jour automatique supplémentaire.

Les dépendances orjson/MeteorJSON et Pillow restent gérées par Home Assistant. Le correctif officiel JSON est inclus dans la cible HA testée ; aucune commande de mise à niveau forcée de ces bibliothèques n’est nécessaire pour ce paquet.

Pour retirer plus tard le composant : supprimer son entrée depuis HA, retirer son dossier `custom_components/urban_solar_energy/`, puis redémarrer. Les anciennes sauvegardes et journaux doivent conserver une protection adaptée puisqu’ils peuvent contenir des données de configuration.
