**Urban Solar Energy 1.1.1b2 — validation de l’archive complète**

**Publication GitHub :** les métadonnées HACS identifient cette variante sous « Urban Solar Energy (JyMinet) » et renvoient vers le fork JyMinet. Les 185 tests ont été réexécutés avec succès après ces ajustements ; les huit modules Python d’exécution sont identiques à ceux de l’archive locale 1.1.1b2. Les résultats ci-dessous documentent sa préparation avant publication.

Préversion locale préparée le 31 décembre 2026 à partir du dépôt Ducatel/UrbanSolarEnergyHomeAssistant, commit `10ff84c2cd6ab182406f6d41abdfd07ac4c855c5`. Le complément de sécurité et les huit tests supplémentaires sont intégrés dans cette livraison.

**Les contrôles ont été exécutés avec l’environnement existant.** Aucun paquet installé ou mis à niveau, aucun service HA démarré, aucune publication et aucun accès à une instance utilisateur ou au portail authentifié.

| Contrôle | Résultat |
| --- | --- |
| Suite complète de cette version | 185 tests réussis, aucun échec ni test ignoré |
| Évolution de la suite | 118 tests amont, 59 cas ajoutés avec les corrections, puis 8 contrôles du complément JSON |
| Réseau pendant les tests | Sockets réseau bloquées ; sockets Unix autorisées pour asyncio ; réponses fournisseur simulées |
| Couverture du composant | 530/558 lignes, soit 94.98 % ; 112/130 branches, soit 86.15 % |
| Couverture combinée lignes et branches | 93.31 %, supérieure au seuil de 90 % |
| Ruff | Analyse et formatage conformes |
| Bandit | Aucun constat dans les huit modules Python d’exécution ; aucune suppression `nosec` |
| pip check | Aucune incompatibilité de dépendances détectée |
| Métadonnées et ressources | JSON/YAML valides, version 1.1.1b2 supérieure à 1.1.1b1, icônes de 256×256 et 512×512 |
| Backend JSON de HA | MeteorJSON confirmé sur les fonctions réellement chargées ; résultats dans validation/dependency-applicability.json |
| Vérification du paquet | Patch reconstitué, empreintes de contenu et archive vérifiées ; sources extraites soumises aux 185 tests |

Cible exécutée : Home Assistant 2026.12.4, Python 3.14.7, aiohttp 3.14.5, pytest 9.2.0, macOS arm64. La CI Linux est incluse mais n’a pas été lancée à distance pour cette préversion.

Un avertissement de dépréciation reste dans la bibliothèque HTTP de HA : héritage de HomeAssistantApplication depuis aiohttp.web.Application. Les RuntimeWarning sont traités comme des erreurs dans les tests.

**Les corrections fonctionnelles et de confidentialité sont incluses.** Tarifs appliqués par jour et indépendants de l’ordre des réponses, cagnotte à plusieurs lignes reconnues, mois calendaire réel, valeurs inconnues conservées, cycles mensuels déclarés, date du dernier relevé complet distincte de la récupération, journaux et erreurs minimisés, diagnostics limités et redirections refusées.

Les contrôles du complément vérifient le module chargé sous le nom orjson, les fonctions liées dans les helpers HA, l’import historique de son extension, un état HA ordinaire et le JSON standard du client. L’inventaire historique conserve cinq avis distincts : quatre sont traités par le remplacement officiel actif de HA, et aucun chemin pertinent ImageMath n’est identifié dans le composant pour le cinquième. Consulter SECURITY.md et DEPENDENCY_APPLICABILITY.md ; ces conclusions ne valent pas audit de votre instance personnelle.

**L’installation et la recette réelle restent différées.** Le guide INSTALLATION_DIFFEREE.md décrit la copie future du seul dossier custom_components/urban_solar_energy dans un laboratoire HA séparé. Aucun compte réel, MFA/CAPTCHA, TLS du portail ou cycle Recorder complet n’a été testé. La sémantique des données BMS et leur concordance avec votre portail doivent être confirmées. Le stockage des secrets reste celui de HA.

Les huit modules Python d’exécution sont identiques à ceux de 1.1.1b1. Cette préversion augmente le numéro du manifeste et intègre les documents, les tests et les preuves de réévaluation. Les anciennes archives sont conservées.

Le dossier validation/ contient les rapports actuels et les références d’inventaire datées. UPSTREAM.patch permet de comparer les sources au commit amont. FILES.sha256 contrôle les fichiers de l’archive ; l’empreinte de l’archive elle-même est livrée à côté. Ces empreintes ne sont pas une signature de l’auteur.

La vérification après extraction utilise les mêmes fichiers source et tests que l’archive finale. Les rapports de cette vérification sont ajoutés avant le scellement final ; les empreintes des sources confirment leur identité.
