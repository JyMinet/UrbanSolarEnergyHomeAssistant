**Urban Solar Energy (JyMinet) — préversion corrigée 1.1.1b2**

Variante non officielle du projet de David Ducatel, distribuée sous la licence MIT d’origine. Ce dépôt conserve l’historique amont ; il ne représente ni Urban Solar Energy ni le dépôt d’origine. Les améliorations sont détaillées dans CHANGELOG.md et VALIDATION.md.

**Installation via HACS / Marketplace**

Ajouter `https://github.com/JyMinet/UrbanSolarEnergyHomeAssistant` comme dépôt personnalisé de type **Intégration**, puis choisir la préversion **v1.1.1b2**. Activer l’affichage des versions bêta si nécessaire. Installer « Urban Solar Energy (JyMinet) », redémarrer HA, puis ajouter l’intégration depuis Paramètres > Appareils et services. La cible testée est HA 2026.12.4. Consulter [la procédure officielle des dépôts personnalisés](https://hacs.xyz/docs/faq/custom_repositories/).

Cette version de travail non officielle est dérivée du dépôt [Ducatel/UrbanSolarEnergyHomeAssistant](https://github.com/Ducatel/UrbanSolarEnergyHomeAssistant), commit `10ff84c2cd6ab182406f6d41abdfd07ac4c855c5`. Elle conserve la licence MIT. Cette variante est publiée dans ce dépôt pour un ajout personnalisé dans HACS ; elle n’est pas référencée dans le catalogue officiel.

Elle lit l’énergie injectée sur le réseau et les données de valorisation BMS. Elle ne mesure pas toute la production des panneaux, l’autoconsommation ou une puissance instantanée. La compatibilité avec une offre de stockage virtuel distincte doit être confirmée auprès du fournisseur.

La préversion **1.1.1b2 intègre le complément de sécurité et ses 8 tests**, pour une suite de 185 tests. La notice classe désormais les avis selon le moteur réellement chargé : les quatre avis orjson sont traités par le remplacement officiel MeteorJSON dans HA 2026.12.4 ; aucun chemin ImageMath pertinent n’est identifié dans le composant. Voir `DEPENDENCY_APPLICABILITY.md`.

La procédure à conserver pour plus tard est dans `INSTALLATION_DIFFEREE.md`.

**Les corrections apportées concernent les calculs et la confidentialité.**

- Le mois affiché est le mois calendaire du fuseau configuré dans HA. Sans données pour ce mois, le capteur reste inconnu.
- Le prix actuel est recherché à la date du jour, indépendamment du dernier relevé.
- Chaque relevé journalier est valorisé au tarif de sa période. Le prix mensuel devient une moyenne pondérée ; l’ordre des réponses ne change plus les montants.
- La cagnotte additionne toutes les lignes reconnues comme `INJECTION`, en excluant `CONSUMPTION` et `WITHDRAWAL`. Un type inconnu ou un volume/prix nécessaire manquant rend la cagnotte inconnue, sans supposition sur le contrat réel.
- Les valeurs manquantes ne deviennent plus des zéros. Les attributs `data_quality` exposent la complétude et le nombre de jours incomplets.
- Les calculs monétaires utilisent Decimal et un arrondi final au centime, demi vers l’extérieur (`ROUND_HALF_UP`). Le total est calculé avant l’arrondi de chaque mois : une somme des valeurs mensuelles déjà arrondies peut donc différer de quelques centimes.
- Le capteur mensuel annonce son changement de cycle via `last_reset`, au premier jour du mois dans le fuseau HA.
- Le compteur d’échecs inclut le correctif de `main` absent du tag v1.1.0.
- Les traces du composant ne contiennent plus e-mail, PDL, requête/réponse, historique ou montants. Les erreurs distantes sont remplacées par des messages locaux et leur contexte sensible est masqué.
- Les requêtes refusent les redirections, conservent HTTPS et les délais de 30 secondes. La connexion demande `rememberMe=false`. L’encodage/décodage JSON du client utilise la bibliothèque standard.
- Le mot de passe n’est plus réinjecté dans un formulaire après erreur. Les libellés de l’appareil masquent le PDL sauf ses quatre derniers chiffres.
- Le téléchargement de diagnostics utilise une liste explicite de métadonnées de santé, sans configuration, identifiants ou données économiques.
- Les actions CI sont référencées par commits, les droits sont limités à la lecture, les dépendances directes de test sont figées et le service Docker de laboratoire est lié à `127.0.0.1`.

**Les dates ont deux significations différentes.**

« Dernière mise à jour » indique la dernière récupération réussie. Le nouveau capteur « Dernier relevé complet » indique la date la plus récente dont les compteurs d’injection sont tous renseignés. Une réponse contenant seulement des valeurs nulles ne rafraîchit pas artificiellement cette date. Une ancienne date de relevé peut coexister avec une récupération récente.

Les données sont interrogées toutes les 24 heures par défaut ; l’option autorise 1 à 168 heures. Le bouton de rafraîchissement utilise le coordinateur HA. Le tarif historique est basé sur des dates calendaires, comme dans la version d’origine : une tarification intrajournalière demanderait un autre modèle.

**La cible de validation est explicite.**

Python 3.14 et Home Assistant 2026.12.4. Le minimum HACS est volontairement fixé à la version testée ; cela n’affirme pas que toutes les versions antérieures sont incompatibles. Les tests utilisent de vrais types HA/aiohttp, un coordinateur HA et des sessions HA ; les réponses HTTP sont simulées et les sockets réseau bloquées.

Consultez `VALIDATION.md` et le dossier `validation/` dans le paquet livré pour les résultats exacts. La commande de reproduction, depuis une copie de travail, est :

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements_test.txt
.venv/bin/python -m pip install -r requirements_security.txt
.venv/bin/python -m pytest --cov=custom_components/urban_solar_energy --cov-branch --cov-fail-under=90
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/bandit -r custom_components/urban_solar_energy
.venv/bin/pip-audit --local
```

La création du venv et l’installation de paquets de test ne démarrent pas HA et n’installent pas cette intégration dans une instance existante. Les tests sont hors ligne ; le téléchargement des dépendances et la consultation des avis par pip-audit nécessitent Internet.

**Des limites de sécurité subsistent et ne sont pas cachées par cette correction.**

Le mot de passe reste stocké par HA dans son entrée de configuration, sans chiffrement applicatif des secrets au repos. Cette version ne crée pas un faux chiffrement dont la clé serait stockée à côté. Utiliser un mot de passe Urban Solar unique et protéger la configuration et les sauvegardes. Une intégration personnalisée reste du code de confiance dans le processus HA.

Les identifiants internes existants, dérivés du PDL, sont conservés pour éviter les doublons lors d’une éventuelle migration. Le masquage d’un libellé n’anonymise donc pas le registre interne. Les montants et l’historique restent volontairement disponibles comme états/attributs pour l’utilisateur HA.

Le rapport d’inventaire et son analyse d’applicabilité sont inclus dans `validation/`. L’inventaire des paquets conserve cinq avis, dont quatre traités par le mécanisme officiel HA et un sans chemin pertinent identifié ici. Les détails sont dans `SECURITY.md` et `DEPENDENCY_APPLICABILITY.md`. Le composant emploie le JSON standard pour le portail et laisse HA gérer ses dépendances.

**La validation avec un compte réel reste une étape ultérieure.**

Aucun identifiant réel ni accès authentifié au portail n’a été utilisé. Il reste à comparer les résultats au portail, à confirmer les types de lignes BMS et l’unité des volumes, à vérifier le parcours de connexion avec `rememberMe=false`, puis à observer une panne et un changement de mois dans un laboratoire HA séparé. Les tests ne certifient pas un contrat fournisseur, toutes les versions HA, Linux, ni le TLS du portail réel.

Cette archive ne contient pas d’installateur automatique. Le dossier `custom_components/urban_solar_energy/` est le composant ; les tests et documents permettent son examen. Aucune installation ne doit être effectuée implicitement.

Pour une migration future : conserver les unique IDs évite de dupliquer les entités, mais HA peut garder des noms personnalisés existants. Les anciennes statistiques erronées ne sont pas réparées par le code ; examiner leur historique avant toute utilisation comptable. Une mise à jour officielle HACS pourrait remplacer cette variante locale : comparer les changements avant de l’accepter.

L’historique demandé commence toujours au 1er janvier 2025 et est relu à chaque récupération. Les statistiques passées ne sont pas réimportées rétrospectivement dans HA. La valorisation estimée reste désactivée par défaut.

Sources de conception : [capteurs et cycles statistiques HA](https://contributors.home-assistant.io/core/entities/sensor/), [helpers de sécurité HA](https://contributors.home-assistant.io/security/reference/helpers/), [modèle de confiance HA](https://contributors.home-assistant.io/security/how-it-works/).
