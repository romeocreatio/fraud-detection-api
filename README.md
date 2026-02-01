# Fraud Detection API (FastAPI + Docker)

API de scoring fraude basée sur un modèle sklearn sérialisé (pipeline complet preprocessing + modèle).
Livrée sous forme d’un conteneur Docker exécutable.

## 🔎 TL;DR
- `GET /health` → status service
- `POST /predict` → score + décision métier (seuil configurable)
- Artefacts chargés au démarrage (pas de ré-entraînement)
- Docker-ready + tests pytest

---

## Architecture

fraud-api/

    app/
    
        main.py # API FastAPI
        
        schemas.py # contrats d'entrée/sortie
        
        inference.py # moteur d'inférence (charge artefacts + predict)
        
    models/
    
        model.joblib
        
        config.json
        
        features.json
        
        metadata.json

    
    tests/
    
    Dockerfile
    
    requirements.txt
    
    requirements-dev.txt

---

## Contrat d’inférence

### Input (Transaction)
Champs attendus (obligatoires) :
- Numériques : `amt`, `lat`, `long`, `merch_lat`, `merch_long`, `city_pop`
- Catégorielles : `merchant`, `category`, `gender`, `city`, `state`, `job`

### Output
- `label` : `"Fraude"` ou `"OK"`
- `proba_fraud` : float ∈ [0, 1]
- `threshold` : seuil utilisé
- `scenario` : scénario utilisé
- `request_id` : identifiant de requête

---

## Lancer en local (dev)

### Installer
python -m venv .venv
# activer l'environnement puis :
pip install -r requirements.txt
pip install -r requirements-dev.txt

## Démarrer
uvicorn app.main:app --reload

Swagger UI:
http://127.0.0.1:8000/docs

Tests (local)
pytest -q

## Lancer avec Docker

Build
docker build -t fraud-api .

Run
docker run --rm -p 8000:8000 fraud-api

Test
Invoke-RestMethod http://127.0.0.1:8000/health

## Exemple d’appel /predict (PowerShell)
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

## Notes “production”

- Seuil et scénario sont externalisés (models/config.json)

- Les features attendues sont validées (models/features.json)

- Versions sklearn/numpy/pandas doivent rester cohérentes avec model.joblib

## Limites et risques ML (monitoring)

- Drift : les distributions des features peuvent évoluer (fraude adaptative)

- Les labels “vrais” arrivent souvent en retard (chargeback), donc suivi différé

- Le seuil doit être recalibré selon les coûts métier (FP vs FN)

## Next steps (CI/CD & déploiement - concept)

Ce projet fournit un conteneur exécutable. En environnement entreprise, les étapes suivantes seraient :

1. CI : pytest + build Docker sur chaque merge

2. Registry : tagger et pousser l’image (fraud-api:1.0.0)

3. CD : déployer via rolling update (VM/Kubernetes)

4. Observabilité : centraliser logs + métriques (latence, taux d’erreur)

5. Monitoring ML : data quality + drift + recalibration seuil
