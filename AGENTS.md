**Conventions de cette variante locale**

Base amont : Ducatel/UrbanSolarEnergyHomeAssistant, commit 10ff84c2cd6ab182406f6d41abdfd07ac4c855c5. Licence MIT conservée. Version de travail : 1.1.1b2.

Le composant se trouve dans custom_components/urban_solar_energy. Il utilise un client aiohttp asynchrone, une session distincte par entrée et un DataUpdateCoordinator. Ne pas installer, publier ni démarrer de serveur HA sans instruction utilisateur explicite.

Ne jamais journaliser e-mail, PDL, identifiants, cookies, requêtes/réponses, montants ou contexte d’exception distant. Utiliser uniquement des valeurs fictives dans les tests. Les mots de passe des entrées HA ne sont pas chiffrés au repos par ce composant.

Calculer la valeur au niveau du relevé journalier avec Decimal, conserver les valeurs inconnues, distinguer calendrier local et UTC de récupération, et signaler les cycles mensuels via last_reset. Ne pas deviner la sémantique de nouveaux types de lignes du fournisseur.

Cible testée : HA 2026.12.4 / Python 3.14. Exécuter pytest, Ruff et Bandit avant de livrer. Le pytest.ini bloque les sockets réseau. Les tests HTTP utilisent aioresponses ; le petit adaptateur de tests/conftest.py fournit le stream_writer requis par aiohttp 3.14 uniquement aux réponses simulées. Ne pas appliquer cet adaptateur au code d’exécution.

README.md, SECURITY.md et VALIDATION.md décrivent les limites. Aucun résultat de test avec compte fournisseur réel, Linux ou TLS réel ne doit être inventé. Les avis de sécurité des bibliothèques HA restent visibles dans les rapports.
