> Historical initial integration evidence (Catalog2.0.0). Catalog security/deployment findings are superseded by [CAT01](CATALOG_CAT01_VALIDATION.md); Analytics1.0 findings below are superseded by [ANA03](ANALYTICS_ANA03_DELIVERY.md); historical evidence remains archived.

# Intégration Catalog et Analytics — bilan et déploiement

## Verdict et périmètre

**PARTIEL au niveau collectif ; flux Catalog→Kafka→Analytics validé (31/31).**
Contribution de HAMROUDI Ayoub, branche`feature/catalog-analytics-integration`,
base`dbda28ababe2e0d2f4509822d5bfc39aedfd8397`. Les images publiques existantes sont réutilisées ; aucun
build ni publication d'image. Aucun codeapplicatif complet ajouté au collectif.

| Service | Source indépendante | Image publique | Digest public vérifié |
|---|---|---|---|
| Catalog | https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Catalog | hamroudi/catalog-service:2.0.0 | `sha256:2da2e66b0f39530d6b8dc7baa60d9bada99fc6ec207ef4d751c1165c6a02d33a` |
| Analytics | https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Analytics | hamroudi/analytics-service:1.0.0 | `sha256:b1be3dd8638c1b12a0332fffb34ce9644d9ccdce81eefdc159f31dc46dfb9363` |

Docker Hub : [Catalog](https://hub.docker.com/r/hamroudi/catalog-service),
[Analytics](https://hub.docker.com/r/hamroudi/analytics-service).
Les tags locaux exécutés ont un ID identique au manifeste public confirmé ;
le cache est réutilisé sans retéléchargement ni reconstruction.

## Fichiers et responsabilités

- README, registre et contratd'intégration : adresses, liens, statut réel.
- ContratCatalog actualisé et nouveau contratAnalytics : API, Kafka, SQL,
  autorisation, variables et limites ; contratsAuth/Shipping/Order préservés.
- `compose.catalog-analytics.yaml` : complément final autonome Catalog/Analytics,
  PostgreSQL privé et Gateway de recette facultatif ; pas la totalité des six services.
- `docker/final/catalog-postgres/` : initialisation d'un volume **neuf**, six
  produits pédagogiques et migration additive de propriété, sous rôlecatalog_app.
- `docker/final/.env.example` : valeurs de configuration et marqueurs sans secret.
- `kubernetes/catalog/`, `kubernetes/analytics/`, overlaynamespaceisolé ; seul ajout
  au Gateway existant : entréeCatalog dans la carte statique, Auth/Shipping conservés.
- `scripts/catalog-analytics/validate.py` : recette reproductible sur ressources
  nouvelles, topic/groupe privés, aucun reset et arrêt des seuls conteneurs créés.

Les fichiersCompose historiques et tous les assets partenaires restent inchangés
(hors extension déclarée de la carteGateway). Aucun namespaceLAB7/8/9 modifié.

## Déploiement Compose

Prérequis : DockerCompose récent, deux images publiques ou cache vérifié, PostgreSQL17
et Kafka accessibles. Les composantsKafka ne sont ni recréés ni reconfigurés par
ce complément. Le réseauexterne doit exister et le broker doit annoncer des
adresses joignables depuis les conteneurs ; exemple partagé `kafka:9092`.

1. Créer `runtime-data/catalog-final/`, copier `docker/final/.env.example` vers
   `runtime-data/catalog-final/compose.env` et remplacer les marqueurs en privé.
2. Créer deux fichiers de mots de passe distincts admin/app. PourJWT, employer
   Base64(UTF8(clébruteAuth)) ; ne pas réutiliser une clé de test dans le collectif.
3. Adapter le nomréseau, le bootstrap, les ports et le groupeAnalytics. Une base
   vide nécessite un nouveaugroupe pour une nouvelle lecture ; ne jamais avancer
   ou réinitialiser un groupehistorique pour rendre le test « réussi ».
4. Vérifier `docker compose --env-file runtime-data/catalog-final/compose.env -f
   compose.catalog-analytics.yaml config --quiet`, puis `up -d catalog-postgres
   catalog analytics` avec les mêmes options globales.

Le provisionnement PostgreSQL automatique ne s'exécute que sur PGDATA vide.
Les scripts sont versionnés en LF pour les montagesDockerWindows. Aucun volume
existant n'est reseedé ni supprimé. Pour une base existante, sauvegarder et revoir
la migration avant exécution explicite :

```powershell
docker compose --env-file runtime-data/catalog-final/compose.env -f compose.catalog-analytics.yaml --profile catalog-ownership-migration run --no-deps --rm catalog-ownership-migrate
```

Cette commande ne supprime que le conteneur ponctuel qu'elle crée, jamais le
volume. Elle nécessite un PostgreSQL déjà disponible. Le schéma de propriété
doit appartenir àcatalog_app, pas au rôlebootstrapadministrateur.

Les portsHôte par défaut sontlocalhost18092(Catalog),18097(Analytics),18191(Gateway
optionnel). La base n'a aucun portpublic. Le Gateway de profil `gateway-integration`
reste un montage isolé pour Catalog ; ses entréesAuth/Shipping conservées ne
prouvent pas leur joignabilité dans ce réseau. Le Gateway collectif doit partager
le réseauapplicatif approprié ; ne pas exposer Analytics au Gateway.

Le healthcheckAnalytics vérifie HTTP etconsumerRunning, pas le lag ou la disponibilité
garantie du broker. Les rapports sensibles sont désactivés, les gardesloopback
existants inchangés. Il n'y a pas d'authentificationAnalyticscoordonnée.

## Kubernetes : assets validés, pas déploiement collectif exécuté

Treize objets de l'overlay sont rendus par Kustomize et validés en **dry-runclient**
avec Kubernetes1.34 ; le Job de migration séparé est aussi validé. Rien n'est
appliqué au cluster pendant cette mission. Le HPA n'est pas réexpérimenté.

```powershell
kubectl kustomize kubernetes/final-catalog-analytics
kubectl create --dry-run=client -k kubernetes/final-catalog-analytics
```

L'overlay cible le nouveau namespace`dsbd-catalog-analytics`. Il ne déploie pas
Kafka, Auth, Shipping ou Keycloak. Avant toute application réelle, fournir une
StorageClass adaptée et le broker/DNS annoncé dans **le même namespace**, ou
adapter ensemble le bootstrap et advertised.listeners ; un bootstrapFQDN seul
ne corrige pas un nom`kafka` annoncé dans un autre namespace.

Les bases sansnamespace peuvent être intégrées dans un nouveau namespacecollectif
avec les manifestsKafka/Gateway correspondants. La carteGateway conserve ses hôtes
autorisés et suppose des Services de même namespace. Ne pas viser un namespace
historique pour effectuer la recette.

Le fichier jwt_base64 doit contenir une seule valeur Base64 UTF-8, **sans fin de ligne**.
Ne pas activer le profil fournisseur avec les tokens opaquesAuth.

Secrets requis, non fournis : `catalog-db-secret` avec clés
`catalog_admin_password`/`catalog_app_password` (fichiersmontés), et
`catalog-jwt-secret` avec clé`MSOA_JWT_SECRET`. Les créer depuis des fichiers locaux,
sans afficher leurs valeurs. Exemple après création du namespace choisi :

```powershell
kubectl -n dsbd-catalog-analytics create secret generic catalog-db-secret --from-file=catalog_admin_password=runtime-data/catalog-final/admin_password --from-file=catalog_app_password=runtime-data/catalog-final/app_password
kubectl -n dsbd-catalog-analytics create secret generic catalog-jwt-secret --from-file=MSOA_JWT_SECRET=runtime-data/catalog-final/jwt_base64
```

Catalog : Deployment1initial, HPA1–6, CPUContainerResource70% de200m, readinessGET/products,
livenessTCP ; PG dédié, PVC et rôleappnonprivilégié. Analytics : **un seul réplica**,
Recreate, RWO PVC, jamais de HPA. RWO n'autorise pas implicitement une architecture
SQLitemulti-instance ; stockage et sauvegardes restent à qualifier sur le clustercible.
La migration existante est explicite via `ownership-migrate-job.yaml`, pas rejouée
silencieusement à chaque application de l'overlay.

## Recette réellement exécutée

ProjetDocker`dsbd-ca-it-23e9314778`, topic`catalog-ca-it-23e9314778`, groupe`analytics-ca-it-23e9314778`.
JWT générés localement pour une clé privée propre au test ; **pas de loginAuth réel**.
PostgreSQL réellement utilisé :17.12 (Debian 17.12-1.pgdg12+1).

Les31contrôles suivants ont réussi :

| Contrôle | Résultat |
|---|---|
| new external aliases do not shadow existing services | PASS |
| cached published image identity: hamroudi/catalog-service:2.0.0 | PASS |
| cached published image identity: hamroudi/analytics-service:1.0.0 | PASS |
| Compose rendered without configuration errors | PASS |
| HTTP availability of all new services | PASS |
| private PG has exactly initial six IDs | PASS |
| app role is not privileged | PASS |
| ownership schema is owned by application role | PASS |
| current Gateway static registry keeps Auth and Shipping and adds Catalog | PASS |
| Gateway routes full Catalog list | PASS |
| Gateway registration stays disabled | PASS |
| GET by ID preserved | PASS |
| invalid filters return400 | PASS |
| unknown product returns404 | PASS |
| unauthenticated mutation rejected | PASS |
| CUSTOMER mutation rejected | PASS |
| ADMIN create via actual Gateway source | PASS |
| combined filters and sort preserve array | PASS |
| ADMIN update via Gateway | PASS |
| ADMIN delete via Gateway | PASS |
| Analytics projects exactly three accepted events | PASS |
| refused REST calls emitted no extra events | PASS |
| price snapshots persisted exactly | PASS |
| event UUIDs and v1 identity preserved | PASS |
| sensitive reports disabled and not exposed | PASS |
| initial products untouched after CRUD | PASS |
| SQLite persists through new container with same volume | PASS |
| PG persists initial data after restart | PASS |
| exactly three Kafka records in isolated topic | PASS |
| Kafka keys and lifecycle order correct | PASS |
| historical topic offsets unchanged | PASS |

Résultat métier : un produittemporaire créé/modifié/supprimé par les routesGateway,
trois événements dansKafka, troisévénementsuniques acceptés parAnalytics,
clés/UUID/snapshots et prix17.125→23.125→null corrects. Les refus401/403 ne produisent
pas d'événement. Les sixproduitsinitiaux sont inchangés après la recette.
SQLite est conservé après recréation du seul conteneurAnalytics de test ; PG
conserve ses données après redémarrage du seul nouveau conteneurPostgreSQL.

Le Gateway testé exécute **les sources actuelles du dépôt**, montées en lectureseule
dans une image de runtime déjà présente. Aucune imageGateway nouvelle n'est bâtie.
Cela vérifie le routage actuel mais ne certifie pas le packaging d'une future
imageGatewaycollective. Les partenaires Auth/Shipping ne sont pas démarrés/testés.

Tous les conteneurs du projet de recette sont arrêtés ; ses volumes et topic sont
conservés. Aucun broker ni groupehistorique n'est arrêté/réinitialisé. L'offset
du topicCataloghistorique est identique avant/après.

Pour reproduire sur des ressources nouvelles uniquement :

```powershell
python scripts/catalog-analytics/validate.py --network <reseau-du-broker> --broker-container <conteneur-kafka> --gateway-runtime-image <runtime-gateway-disponible>
```

Le script demande un runtimeGateway avec les dépendances du code existant ; le test
de cette mission utilisemouadboulatar/dsbd-gateway:v2 déjà présent. Il ne reconstruit
pas les deux microservices. Les traces détaillées et secrets éphémères sont dans
`runtime-data/`, ignoré parGit ; aucun JWT ni mot de passe n'est dans ce rapport.

## Validations historiques réutilisées, non répétées

- Catalog :78tests distincts LAB9 réussis après reprise ciblée du bancsécurité,
  pas une nouvelle campagnecollective ; HPA3→1/3→5/5→3→1 observé, onzeerreursclient.
- Analytics :207tests réussis, aucun échec, un test de sauvegardehistorique ignoré ;
  producteurs de fixtures, pas preuve des nouveaux producteursréels.
- Les résultatsAuth54/Shipping40/Postman17 restent ceux des collègues et de leurs
  campagnes antérieures ; aucun de ces tests n'est revendiqué comme réexécuté ici.

## Blocages et limites conservés

| Parcours | Constat réel | Décision de cette contribution |
|---|---|---|
| Auth OAuth→Catalog fournisseurs | Opaque/products:write/introspection vs KeycloakRS256/deuxscopes/supplier_id | Non compatible ; profil fournisseur désactivé, coordination/new release requise |
| Auth Kafka→Analytics | UserCreated/createdAt vs UserRegistered exactementid/role et login events | Désactivé ; aucun renommage silencieux ni faux registredeconnexion |
| Shipping Kafka→Analytics | ShipmentUpdated et absencechangeOrigin vs ShipmentStatusChanged/dataexact | Désactivé, création aussi incompatible par saforme |
| Order→Analytics | Dernier contratproducteur non confirmé par propriétaire | Non vérifié, désactivé |
| Cataloguevents→Analytics | v1/source/key/snapshots correspondants | Validé sur imagespubliques |
| Auth JWT→Catalog | MappingBase64/clébrute compatible statiquement | TestJWTlocal seulement, pas de logincollectif |
| mTLS global | FonctionnementLAB9 isolé, aucuneactivation de toutes les liaisons ici | Ne pas assimiler HTTPinterne de base à mTLScollectif |

Aucune compensationSaga ni CQRScollectif complet n'est développé. Le readmodel
Analytics est un consommateur implémenté, pas un tableau de bord globalvalidé.
PGmono-instance, SQLiteunréplica, données observées seulement, pas de garantie
exactly-once ou de réparation de messages jamaispubliés. Pour activer le profil
KeycloakLAB9 séparé : issuer/JWKS/audience explicites et schémapropriété ; ce profil
ne réalise pas l'introspection du contratAuth. Ne jamais convertir un scope enADMIN.

## Publication

Commit et lien dePR sont fournis dans le bilan final et après publication ci-dessous.
Aucune fusion automatique. Les responsables doivent trancher les écarts de
contrat avant de qualifier l'architecture complète d'opérationnelle.
