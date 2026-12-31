**Tests de la variante corrigée**

Installer les dépendances figées de requirements_test.txt dans un environnement virtuel. Aucun compte Urban Solar réel n’est nécessaire.

Exécuter `python -m pytest --cov=custom_components/urban_solar_energy --cov-branch --cov-fail-under=90`. Le pytest.ini bloque les sockets réseau et autorise uniquement les sockets Unix nécessaires à la boucle asyncio. Les RuntimeWarning font échouer les tests.

La suite amont est conservée et adaptée aux règles corrigées : données inconnues, libellés masqués, mois réellement courant, prix courant indépendant et capteur de date supplémentaire. Les faux callbacks async des tests d’origine ont été remplacés par des callbacks synchrones lorsque l’API HA l’exige.

test_regressions.py couvre les tarifs multiples et leur ordre, les arrondis, les calendriers et changements d’année, les relevés incomplets, les types de données invalides, les lignes multiples de cagnotte, les redirections, les erreurs HTTP/GraphQL, la confidentialité des journaux, les valeurs par défaut de formulaire, un vrai coordinateur HA, l’isolation de cookies de sessions HA et les diagnostics limités.

Les réponses HTTP sont simulées. aioresponses 0.7.9 ne renseigne pas le nouveau stream_writer de ClientResponse ; CompatibleMockResponse, dans conftest.py, adapte uniquement sa fabrique de réponses avec un writer fictif. La classe de production aiohttp n’est pas modifiée.

Le test de sessions HA remplace uniquement le service de découverte DNS non initialisé du laboratoire ; il n’émet aucune résolution DNS ni connexion. Les objets HA sont créés dans des répertoires temporaires, sans démarrer le service Home Assistant.

Les résultats livrés sont dans VALIDATION.md et validation/. La suite ne démontre ni l’exactitude du contrat fournisseur ni le comportement de la connexion réelle ; une recette de laboratoire authentifiée reste nécessaire avant installation principale.

Le module test_dependency_reachability.py ajoute huit contrôles du backend MeteorJSON réellement utilisé, des helpers HA et de la frontière JSON standard du client. Les 185 tests font partie de cette archive complète.
