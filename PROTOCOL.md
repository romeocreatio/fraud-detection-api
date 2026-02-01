# Fraud Detection API — Protocol d’industrialisation

## ÉTAPE 0 — Contrat d’inférence (API Contract)

### Objectif
Définir un contrat stable entre les clients et le modèle afin de garantir :
- compatibilité client
- absence de data leakage
- robustesse en production

### Pourquoi
- Une API sans contrat est une source d’incidents
- Le modèle ne doit jamais recevoir des données ambiguës ou partielles
- Le seuil de décision est un choix métier, pas un paramètre ML

### Décisions prises
- API unitaire (1 transaction par requête)
- Champs obligatoires stricts
- Rejet des champs inattendus (fail fast)
- Seuil externalisé dans un fichier JSON

### Format d’entrée attendu
- Numériques : amt, lat, long, merch_lat, merch_long, city_pop
- Catégorielles : merchant, category, gender, city, state, job

### Format de sortie
- label (Fraude / OK)
- proba_fraud
- threshold
- scenario
- request_id

### Livrable
- Schéma JSON documenté
- Implémentation dans schemas.py

############################################################################################

## ÉTAPE 1 — Produire les artefacts du modèle (packaging ML)

### (1) Objectif
Transformer le POC en artefacts **chargeables en production** (sans ré-entraîner), en figeant :
- un **pipeline sklearn complet** (prétraitement + modèle) sérialisé
- une **configuration métier** (seuils + scénario par défaut + labels)
- un **contrat d’entrée** (features attendues + champs interdits)
- une **métadonnée d’audit** (versions, seed, métriques, notes)

### (2) Pourquoi
- Un modèle non sérialisé = n’existe pas hors notebook.
- Prétraitement hors pipeline = mismatch train/inference assuré (OneHot, scaling, ordre des colonnes).
- Seuil codé en dur = redéploiement pour une décision métier (mauvaise pratique).
- Sans contrat d’entrée, l’API accepte des JSON “presque bons” et produit des prédictions incohérentes.

### (3) Risques / pièges
- Sauvegarder uniquement le classifieur (sans preprocess) → crash ou prédictions invalides.
- Multiples fichiers de seuils (double source de vérité) → incidents silencieux.
- Colonnes interdites (PII/IDs/temps brut) qui réapparaissent → fuite de données + biais + non conformité.
- Artefacts non versionnés → impossibilité d’expliquer “quel modèle tourne en prod”.

### (4) Alternatives
- Registry (MLflow) pour versionner et promouvoir les modèles (plus “entreprise”, plus lourd).
- ONNX pour interop/perf (plus complexe, pas nécessaire ici).
- Validation schéma via Pandera (plus strict), mais Pydantic côté API suffit pour ce projet.

### (5) Livrable attendu
Dossier `models/` contenant **une seule source de vérité** :

models/
- model.joblib        (Pipeline sklearn complet : preprocess + modèle)
- config.json         (Seuils + default_scenario + labels + model_version)
- features.json       (Contrat d’entrée : required + forbidden)
- metadata.json       (Audit : versions, seed, métriques, notes)

#### Règles d’acceptation
- L’API charge `model.joblib` au démarrage et ne ré-entraîne jamais.
- Le seuil est lu depuis `config.json` (jamais hardcodé dans le code).
- Toute requête doit respecter `features.json` (champs manquants/extra → 422).
- Les artefacts sont cohérents (même pipeline utilisé au fit et au predict).

############################################################################################

## ÉTAPE 2 — Structure projet 

### (1) Objectif
Mettre en place une arborescence claire et maintenable afin de :
- séparer API, logique métier et artefacts ML
- préparer le projet à la dockerisation
- faciliter les revues, tests et évolutions

### (2) Pourquoi
- Une mauvaise structure crée de la dette technique immédiate
- FastAPI incite au “tout dans main.py” (anti-pattern)
- Docker rend visibles tous les mauvais choix

### (3) Décisions prises
- Séparation stricte :
  - app/main.py : API uniquement
  - app/schemas.py : contrats d’entrée/sortie
  - app/inference.py : logique ML
- Les artefacts ML vivent uniquement dans /models
- Aucun chargement de modèle à ce stade

### (4) Structure cible
fraud-api/
- app/
  - main.py
  - schemas.py
  - inference.py
- models/
- tests/
- requirements.txt
- Dockerfile
- PROTOCOL.md

### (5) Livrable attendu
- Projet lançable avec FastAPI
- Endpoint /health fonctionnel
- Aucun entraînement ou scoring implémenté

############################################################################################

## ÉTAPE 3 — Implémenter l’API FastAPI (/predict)

### (1) Objectif
Exposer le modèle via une API FastAPI stable avec validation stricte, chargement unique des artefacts et décision métier externalisée.

### (2) Pourquoi
- Charger le modèle par requête dégrade fortement les performances
- La validation d’entrée protège le modèle des erreurs humaines
- Le seuil est une décision métier, pas un paramètre ML

### (3) Décisions prises
- Pydantic pour la validation (fail fast)
- Chargement du pipeline et des configs au startup
- Séparation claire :
  - main.py : API
  - inference.py : logique ML
  - schemas.py : contrat

### (4) Endpoints
- GET /health → readiness
- POST /predict → prédiction unitaire

### (5) Livrable attendu
- API fonctionnelle en local
- Réponse normalisée (label, proba, seuil, scénario)
- Aucun entraînement ou logique ML dans les routes

############################################################################################

## ÉTAPE 4 — Tests (validation API)

### (1) Objectif
Vérifier que l’API fonctionne correctement avant conteneurisation et garantir sa stabilité dans un contexte CI/CD.

### (2) Types de tests réalisés

#### A. Tests automatisés (pytest)

Tests effectués via FastAPI TestClient, sans lancer un serveur réel.

- **GET /health**
  - Objectif: vérifier que le service répond
  - Entrée: aucune
  - Attendu:
    - HTTP 200
    - payload: {"status": "ok"}

- **POST /predict**
  - Objectif: vérifier que l’API peut traiter une requête de prédiction valide
  - Entrée: payload JSON conforme au schéma TransactionInput
  - Attendu:
    - HTTP 200
    - réponse JSON contenant:
      - label
      - proba_fraud ∈ [0,1]
      - threshold
      - scenario

Ces tests garantissent:
- le bon routage HTTP
- la validation des données via Pydantic
- le chargement du modèle au démarrage
- le bon fonctionnement du pipeline d’inférence

---

#### B. Tests manuels (local)

Tests effectués après lancement de l’API avec Uvicorn.

- Vérification des logs au démarrage:
  - "Model and config loaded"
- Appel manuel des endpoints:
  - GET /health
  - POST /predict (via PowerShell ou Swagger)

Ces tests permettent:
- de vérifier le comportement réel du service
- d’inspecter les logs
- de confirmer que l’API fonctionne hors environnement de test

---

### (3) Critères de validation
- Tous les tests pytest passent (2/2)
- L’API démarre sans erreur
- Les endpoints répondent comme attendu

---

### (4) Livrable
- tests automatisés exécutables via `pytest`
- validation complète avant conteneurisation


### (5) Vue d’ensemble (qui appelle qui ?)

tests/… → appelle → app/main.py
app/main.py → utilise → app/schemas.py (validation)
app/main.py → appelle → app/inference.py (prédiction)
app/inference.py → charge → models/model.joblib, config.json, features.json

############################################################################################

## ÉTAPE 5 — Dockerisation (conteneuriser l’API)

### (1) Objectif
Construire une image Docker exécutable qui embarque :
- l’API FastAPI (code)
- les artefacts du modèle (`models/`)
- les dépendances Python (versions figées)

Et permettre l’exécution standard :
- `docker build -t fraud-api .`
- `docker run -p 8000:8000 fraud-api`

### (2) Pourquoi
- Reproductibilité : même environnement partout (local, CI, prod)
- Portabilité : exécutable sans installer Python/venv sur la machine cible
- Déploiement : standard entreprise (Kubernetes/VM/CI/CD)

### (3) Décisions prises
- Image de base : `python:3.12-slim` (léger, standard)
- Dépendances figées dans `requirements.txt` (évite les surprises et les erreurs de compatibilité sklearn)
- Chargement du modèle au démarrage (via lifespan), jamais à la requête
- Le conteneur expose le port 8000 et Uvicorn écoute sur `0.0.0.0` (obligatoire en Docker)
- Le dossier `models/` est copié dans l’image (simplifie la démo et l’exécution offline)

### (4) Risques / pièges
- **Host binding** : si Uvicorn écoute sur `127.0.0.1`, le conteneur est inaccessible depuis l’hôte → utiliser `0.0.0.0`
- **Artefacts manquants** : si `models/` n’est pas copié, `/predict` renvoie 500 ("Model not loaded")
- **Versions** : si scikit-learn/numpy/pandas ne sont pas figées, le modèle joblib peut être illisible
- **.dockerignore trop agressif** : exclure par erreur `models/` ou `app/` casse l’image

### (5) Bonnes pratiques (recommandées)
- Copier `requirements.txt` avant le code pour bénéficier du cache Docker
- Utiliser `--no-cache-dir` pour réduire la taille de l’image
- Logs vers stdout/stderr (`PYTHONUNBUFFERED=1`)
- Éviter d’embarquer des fichiers inutiles (venv, caches, notebooks, notes perso) via `.dockerignore`
- Garder l’image simple pour le projet (pas de multi-stage inutile)


### (6) Tests de validation (Local & Docker)

Cette étape vise à **valider le bon fonctionnement de l’API** à chaque niveau
(local Python, puis conteneur Docker), avant toute démo ou livraison.

---

### A. Tests automatisés (local, avant Docker)

### Objectif
Vérifier que l’API est fonctionnelle sans lancer de serveur réel, et qu’elle respecte
le contrat HTTP et métier.

### Commande
pytest -q

### Tests exécutés

GET /health
POST /predict avec payload valide

Attendu:
Tous les tests passent (2 passed)
Aucun 500 Internal Server Error
Validation Pydantic fonctionnelle
Modèle chargé correctement au démarrage des tests

Interprétation:
Le routage FastAPI est correct
Le contrat d’entrée est respecté
La logique d’inférence fonctionne hors Docker

### B. Test manuel local (API hors Docker)
Objectif:
Valider le comportement réel du service FastAPI en conditions locales.

#### 1. Lancer l’API
uvicorn app.main:app --reload

Attendu (logs):
Application startup complete
Model and config loaded

#### 2. Vérifier le health check
Invoke-RestMethod http://127.0.0.1:8000/health

Attendu:
{"status": "ok"}

#### Tester la prédiction
- Option 1 — Swagger UI:
Ouvrir : http://127.0.0.1:8000/docs
Endpoint : POST /predict
Fournir un JSON brut valide (clé/valeur)
Exécuter la requête

- Option 2 — PowerShell
$body = @{
  amt = 87.23
  lat = 48.8566
  long = 2.3522
  merch_lat = 48.865
  merch_long = 2.33
  city_pop = 2148000
  merchant = "fraud_Rippin, Kub and Mann"
  category = "shopping_net"
  gender = "M"
  city = "PARIS"
  state = "FR"
  job = "Engineer, data"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri http://127.0.0.1:8000/predict `
  -Method POST `
  -ContentType "application/json" `
  -Body $body

Attendu:
HTTP 200
Réponse contenant :
label
proba_fraud
threshold
scenario

### C. Tests Docker (conteneurisé)
Objectif:
Valider que l’image Docker est exécutable, autonome, et équivalente à l’exécution locale.

1. Build de l’image
docker build -t fraud-api .

Attendu:
Build sans erreur
Image fraud-api:latest créée

Vérification :
docker images

2. Lancer le conteneur
docker run --rm -p 8000:8000 fraud-api

Attendu (logs):
Application startup complete
Model and config loaded
Uvicorn running on 0.0.0.0:8000

3. Vérifier le conteneur actif

Dans un autre terminal :
docker ps

Attendu:
Conteneur en statut Up
Port exposé 0.0.0.0:8000->8000/tcp

4. Tester les endpoints dans Docker
Health
Invoke-RestMethod http://127.0.0.1:8000/health

Predict
Via Swagger : http://127.0.0.1:8000/docs
Ou via PowerShell (POST JSON identique au test local)

### D. Cas d’erreurs attendus (comportement normal)

- GET /predict → 405 Method Not Allowed

- JSON invalide / champs manquants → 422 Unprocessable Entity

- Modèle absent → 500 Internal Server Error

Ces erreurs confirment que la validation et le contrat sont correctement appliqués.

**Conclusion des tests**

L’API est considérée validée si :

tous les tests pytest passent

l’API démarre sans erreur en local et en Docker

/health et /predict répondent correctement dans le conteneur

Cette validation clôt l’étape de dockerisation.


### (7) Livrable attendu
- `Dockerfile` à la racine
- `.dockerignore` minimal et sûr
- `docker build` OK
- `docker run` OK
- Tests manuels dans Docker :
  - `GET /health` → 200
  - `POST /predict` → 200 + réponse normalisée

############################################################################################

## ÉTAPE 6 — Exécution & Démo (preuve de fonctionnement)

### (1) Objectif
Démontrer que l’API de détection de fraude est :
- exécutable via Docker
- fonctionnelle sans environnement Python local
- testable en conditions proches de la production

Cette étape sert de **preuve finale** que le projet est industrialisé et livrable.

---

### (2) Principe
L’API est exécutée **exclusivement via Docker**, sans :
- virtualenv Python
- dépendances installées sur la machine hôte
- notebook ou script ad hoc

Le conteneur est considéré comme l’unité de livraison.

---

### (3) Pré-requis
- Docker Desktop démarré
- Image Docker construite (`fraud-api:latest`)

Vérification :
docker images




############################################################################################

## ÉTAPE 7 — Qualité “pro-ready” (logs, erreurs, README, monitoring)

### (1) Objectif
Améliorer la robustesse et la lisibilité “production” de l’API afin de :
- faciliter le debug (logs exploitables)
- gérer proprement les erreurs (contrat HTTP clair)
- documenter l’usage et l’architecture (README)
- poser les bases du monitoring ML (drift, qualité data, seuil)

---

### (2) Pourquoi
- En production, les incidents viennent rarement du modèle, mais de :
  - données invalides
  - contrats cassés
  - environnements différents
  - absence de logs et de règles de décision explicites
- Le README est un livrable “entreprise” : onboarding, CI/CD, audit.

---

### (3) Actions prévues (scope du projet 2)

#### A. Logging minimal structuré
Ajouter des logs utiles (sans usine à gaz) :
- `request_id`
- `endpoint`
- `status_code`
- `latency_ms`
- `scenario`, `threshold`, `label` (uniquement après prédiction)

But : pouvoir tracer et diagnostiquer.

#### B. Gestion d’erreurs propre
- 422 : erreurs de validation Pydantic (input invalide)
- 500 : erreur interne (modèle non chargé, crash pipeline)
- message clair, sans fuite de stacktrace en prod

#### C. README complet
Documenter :
- comment lancer (local / docker)
- comment tester
- exemples d’appel (payload JSON)
- limites connues (drift, seuil à recalibrer)
- versioning des artefacts et compatibilité sklearn

#### D. “Next steps” documentés (sans implémentation)
Décrire comment on ferait en entreprise :
- CI/CD (tests → build → push → deploy)
- registry (tagging versionné)
- déploiement (rolling update)
- monitoring (data drift, perf, alerting)
- recalibration seuil (métier)

---

### (4) Risques / pièges
- Logs trop verbeux (pollution)
- Logs avec données sensibles (PII) → interdit
- Debug en prod (`--reload`, stack traces) → à éviter
- Mélanger décision métier et code (seuil hardcodé) → anti-pattern

---

### (5) Alternatives (entreprise)
- Logging JSON via `structlog` (plus “pro”)
- Observabilité via OpenTelemetry
- Monitoring ML via Evidently / WhyLabs

---

### (6) Livrable attendu
- README.md complet
- logs minimum (request_id + latence + décision)
- erreurs propres (422 / 500)
- section “Next steps” expliquant CI/CD + monitoring

############################################################################################

BILAN FINAL — PROJET 2 (Docker & API) : VALIDÉ

Tu as terminé exactement ce qui était attendu, ni trop, ni pas assez, au bon niveau industriel.

Ce que tu as livré (objectivement)

✔️ Contrat d’inférence clair et stable

✔️ Pipeline ML sérialisé proprement (pas de retrain, pas de fuite)

✔️ Séparation score / décision métier (scénarios, seuils)

✔️ API FastAPI propre (health + predict)

✔️ Validation stricte via Pydantic

✔️ Tests automatisés (pytest)

✔️ Dockerfile propre, reproductible

✔️ Exécution locale et Docker validée

✔️ README structuré “entreprise”