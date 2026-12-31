**Urban Solar Energy — réévaluation des cinq avis de dépendances**

Vérification du 31 décembre 2026 sur la variante locale 1.1.1b2, avec l’environnement existant Home Assistant 2026.12.4 / Python 3.14.7. Aucun paquet installé ou mis à niveau, aucun service HA démarré, aucun accès au HA personnel ou au compte Urban Solar.

**Le précédent rapport surestimait l’exposition effective.** Il relevait correctement les paquets présents, mais n’avait pas vérifié quel moteur JSON était réellement chargé. Dans cet environnement, quatre alertes correspondent à du code remplacé par le mécanisme officiel de HA. La cinquième concerne une opération absente des chemins du composant.

| Avis | Condition pertinente | Conclusion pour cette intégration dans l’environnement vérifié |
| --- | --- | --- |
| [CVE-2026-111186 / GHSA-gxwc-9pfr-x84p](https://github.com/advisories/GHSA-gxwc-9pfr-x84p) | Sérialisation par le moteur orjson vulnérable | Remplacement corrigé actif dans HA ; le client Urban Solar utilise en plus le JSON standard pour ses requêtes. |
| [CVE-2026-111189 / GHSA-xx49-6mph-j9xm](https://github.com/advisories/GHSA-xx49-6mph-j9xm) | Décodage natif d’une vue mémoire libérée | Moteur HA remplacé ; le composant ne crée ni ne transmet de vue mémoire libérée et impose le décodeur JSON standard au portail. |
| [CVE-2026-111182 / GHSA-8w9h-qcf8-jg86](https://github.com/advisories/GHSA-8w9h-qcf8-jg86) | Décodage par le cache de clés du moteur vulnérable | Moteur corrigé dans HA ; décodeur standard côté client. Aucun travail de recherche de collisions ni test d’exploitation effectué. |
| [CVE-2026-120506 / GHSA-x24x-6cph-g679](https://github.com/advisories/GHSA-x24x-6cph-g679) | Sérialisation de tableaux imbriqués par le moteur vulnérable | Moteur HA remplacé, y compris pour les helpers qui exportent les états et attributs de capteurs. |
| [CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) | Certaines divisions ou opérations modulo dans Pillow ImageMath sur une image entière | Paquet présent dans HA, mais aucune opération ImageMath dans le composant ; pas de chemin d’exploitation identifié via ses échanges de données. |

Il s’agit d’une conclusion d’applicabilité sur un périmètre défini. Elle ne certifie pas l’absence de toute vulnérabilité dans HA ou dans les autres intégrations de votre installation.

**La correction compatible existe déjà dans Home Assistant.**

Home Assistant a publié son correctif de sécurité dans la version 2026.12.2, en remplaçant orjson par MeteorJSON. L’éditeur confirme que ce remplacement contient les corrections. La version 2026.12.4 du laboratoire inclut ce mécanisme. [Annonce officielle HA](https://www.home-assistant.io/blog/2026/12/11/critical-security-update-in-home-assistant-2026-12-2/)

Les dépendances officielles de HA 2026.12.4 comprennent simultanément orjson 3.13.0, meteorjson 3.13.0 et meteorjson-orjson 0.1.0. Le commentaire du projet explique que le dernier paquet redirige les imports existants. La présence d’orjson dans l’inventaire ne suffit donc pas à établir l’utilisation de son moteur natif. [Configuration officielle figée à 2026.12.4](https://github.com/home-assistant/core/blob/2026.12.4/pyproject.toml), [inventaire officiel](https://github.com/home-assistant/core/blob/2026.12.4/requirements.txt)

La vérification dans un processus normal a établi :

- `import orjson` et `import meteorjson` désignent le même module ;
- les fonctions `dumps` et `loads` proviennent de MeteorJSON ;
- l’import historique `orjson.orjson` désigne également l’extension native MeteorJSON ;
- les helpers HA `json_bytes` et `json_bytes_sorted`, y compris leurs fonctions déjà liées, utilisent MeteorJSON ;
- le décodeur commun de HA et le décodeur par défaut de sa réponse HTTP passent par ce même moteur ;
- un état HA ordinaire avec historique mensuel se sérialise et se relit correctement.

Le mécanisme de compatibilité est fourni par le paquet officiel déjà présent. Aucun remplacement global, import hook ou monkeypatch n’a été ajouté par cette réévaluation. La documentation du fork décrit ce mode de compatibilité. [MeteorJSON](https://pypi.org/project/meteorjson/)

Ces constats couvrent aussi les traitements effectués par Core après la récupération : publication d’états, attributs et exports. Se limiter à lire `import orjson` dans le code source aurait manqué la substitution effective.

Les quatre vulnérabilités d’orjson restent des avis réels concernant sa distribution d’origine. Elles restent pertinentes si quelqu’un contourne le démarrage Python normal ou charge volontairement l’ancienne extension par un autre chemin. Ce comportement n’a pas été observé dans le laboratoire ; la version réelle de votre HA n’a pas été inspectée.

**Pillow nécessite un classement différent.**

Les 8 modules Python du composant ne contiennent aucun import PIL/ImageMath et ne traitent pas d’image reçue du fournisseur. Les deux icônes PNG locales n’impliquent aucune opération de calcul ImageMath. Un relevé textuel des 11 206 fichiers Python de HA installé n’a pas trouvé de mention ImageMath ; cela ne couvre pas les intégrations tierces de votre installation.

L’avis du mainteneur décrit une condition de calcul précise. La seule présence de Pillow, ou le simple affichage d’une image, ne suffit pas à démontrer cette condition. [Avis du mainteneur Pillow](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)

Cet avis annonce Pillow 13.1.0 comme version corrigée et la correction source est fusionnée. Le projet PyPI consulté présente encore 13.0.0 comme publication courante observée ; les données du scan précédent n’indiquaient aucune version corrective. Il faut donc distinguer un correctif source annoncé d’une version distribuée et intégrée à HA. [Correction Pillow](https://github.com/python-pillow/Pillow/pull/10641), [publication PyPI](https://pypi.org/project/pillow/)

La recommandation compatible consiste à laisser HA gérer cette dépendance, puis à suivre une version officielle qui intègre la correction. Aucune mise à niveau forcée de Pillow dans le processus HA n’est requise pour le fonctionnement d’Urban Solar Energy au vu du chemin examiné.

**Proposition concrète, sans installation.**

1. Conserver la variante 1.1.1b2 et son client JSON standard. Son minimum HACS est déjà fixé à 2026.12.4, la cible testée qui contient le correctif officiel.
2. Si le futur HA cible est antérieur à 2026.12.2, prévoir une mise à jour officielle HA avant intégration ; pour cette variante, conserver au minimum la cible validée 2026.12.4. Aucun changement de votre système n’a été effectué.
3. Conserver les huit tests de ce complément désormais intégrés : il vérifie les fonctions réellement chargées dans le laboratoire et les frontières JSON du client. Ce sont des tests de compatibilité et de non-régression avec des données ordinaires.
4. Corriger la notice de sécurité pour distinguer l’inventaire brut et l’exposition évaluée. Conserver le rapport du scanner ; éviter une exclusion générale et permanente des identifiants d’avis sans justification contextuelle.
5. Réévaluer les dépendances lors d’une mise à jour HA. La maintenance annoncée du fork MeteorJSON va jusqu’au 31 mai 2027 ; la stratégie future doit rester celle de HA. [Engagement du mainteneur](https://pypi.org/project/meteorjson/)

Le complément est désormais intégré à l’archive complète 1.1.1b2. Il ne modifie aucun des huit modules Python d’exécution ni les dépendances de la préversion précédente. Le manifeste identifie la nouvelle préversion ; les documents et les huit tests supplémentaires font partie de la livraison. Les empreintes de cette nouvelle archive sont recalculées.

**Validation obtenue.** Les 177 tests précédents et les 8 nouveaux passent : 185 réussites, aucun échec, aucun test ignoré. Les sockets réseau sont bloquées pendant les tests. Ruff passe. L’avertissement de dépréciation déjà connu de la bibliothèque HTTP de HA subsiste. Aucun exploit, fichier image malveillant, vue mémoire libérée ou attaque de cache n’a été exécuté.

Le rapport initial du scanner demeure un inventaire de 9 enregistrements regroupés en 5 avis distincts. Sa lecture corrigée pour ce laboratoire est : **4 avis traités par le remplacement officiel actif de HA, et 1 avis sans chemin d’exécution pertinent identifié dans Urban Solar Energy**. Cela ne vaut pas constat de sécurité de votre instance personnelle.
