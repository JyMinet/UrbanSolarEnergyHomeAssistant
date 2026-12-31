**Sécurité — variante locale 1.1.1b2, réévaluation du 31 décembre 2026**

Cette variante est une préversion locale. Ne jamais publier de mots de passe, cookies, PDL complets ou sauvegardes non nettoyées.

Les secrets utilisent le stockage standard des entrées HA, sans chiffrement applicatif ajouté. Les sessions sont distinctes par entrée ; les journaux sont minimisés ; les diagnostics sont limités à des métadonnées de santé. Les identifiants internes dérivés du PDL et les états économiques restent accessibles dans HA.

Le client API utilise le JSON standard, conserve HTTPS et refuse les redirections. Il ne remplace aucun module global de HA.

**Le rapport d’inventaire ne doit pas être interprété comme cinq failles actives du composant.**

La réévaluation détaillée est dans [DEPENDENCY_APPLICABILITY.md](DEPENDENCY_APPLICABILITY.md). Elle corrige la qualification précédente :

- Les quatre avis orjson sont traités dans l’environnement HA 2026.12.4 vérifié par le remplacement officiel MeteorJSON. L’ancien paquet figure encore dans l’inventaire, mais les imports normaux et les fonctions des helpers HA utilisent le moteur corrigé.
- L’avis Pillow ImageMath n’a pas de chemin d’exécution pertinent identifié dans les 8 modules du composant, qui ne traitent pas d’images ou d’opérations ImageMath.
- Le scan brut reste conservé. Aucune absence de risque générale n’est affirmée pour d’autres intégrations ou pour un environnement modifié.

Sources : [correctif officiel HA 2026.12.2](https://www.home-assistant.io/blog/2026/12/11/critical-security-update-in-home-assistant-2026-12-2/), [dépendances de HA 2026.12.4](https://github.com/home-assistant/core/blob/2026.12.4/pyproject.toml), [avis Pillow](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9).

La cible validée du composant reste HA 2026.12.4. La correction compatible est celle des versions officielles HA et de leurs dépendances ; le composant n’installe ni ne remplace orjson, MeteorJSON ou Pillow. Les huit tests du complément sont intégrés dans cette archive ; ils vérifient le backend actif sans exploiter les avis.

La maintenance annoncée de MeteorJSON va jusqu’au 31 mai 2027 ; réévaluer les versions avec les évolutions HA. La version de votre instance personnelle n’a pas été contrôlée.

Aucun signalement n’est envoyé automatiquement. Pour préparer un rapport, utiliser uniquement des valeurs fictives et des diagnostics minimaux.
