# Qu’est-ce qu’une API, en vrai
Un programme qui écoute sur une adresse
et qui répond à des questions précises.

Pas une interface graphique.
Pas un site web.
Pas un notebook.

Juste :
on lui envoie un message
elle répond

# Ce que dit le code, concrètement

Tu as construit un serveur.

Quand tu lances :

uvicorn app.main:app

tu Lances le programme app, défini dans main.py,
et rends-le accessible depuis l’extérieur.”

À partir de là :
ton programme tourne en continu
il attend des requêtes
il ne fait rien tant qu’on ne lui parle pas

# Où est “l’API” dans ton code ?

👉 L’API, c’est ton fichier main.py.

app = FastAPI(...)

Ça veut dire :

“Je crée une application API.”

Puis quand tu écris :
@app.get("/health")
def health():
    return {"status": "ok"}


Tu dis :
“Quand quelqu’un demande /health, réponds ça.”

Même chose ici :

@app.post("/predict")
def predict(...):

👉 C’EST ÇA l’API.




# Et le /docs, alors ?

FastAPI l’a généré automatiquement, à partir de :

des routes (@app.get, @app.post)

des schémas Pydantic (TransactionInput, PredictionOutput)

donc un lien : http://127.0.0.1:8000/docs


FastAPI te dit :

“Voilà ce que ton API sait faire.”

C’est une documentation vivante, pas un site.

Tu n’as rien “oublié”.
Tu viens juste de découvrir un effet secondaire puissant.

# Pourquoi / affiche 404 (et pourquoi ça t’a perturbé)

si la route n’existe pas → 404
et c’est une bonne chose car

pas de route défini :

@app.get("/")


# Comment on “teste” une API (conceptuellement)

Tester une API, c’est :

envoyer une requête

regarder la réponse

vérifier qu’elle est correcte

Peu importe l’outil :

navigateur

Swagger

curl

PowerShell

tests automatisés plus tard

👉 L’important, c’est le couple entrée → sortie.


# Pourquoi on a séparé main / schemas / inference


main.py

👉 parle HTTP

routes

statuts

erreurs

schemas.py

👉 parle contrat

ce qui est autorisé

ce qui est interdit

ce qui sort

inference.py

👉 parle ML

chargement du modèle

prédiction

seuil

Tu pourrais jeter FastAPI et garder inference.py.
Tu pourrais changer le modèle sans toucher à main.py.

# C’est ça, l’architecture.

#################################################################################################################################

Explication: 

# 1) main.py:

from __future__ import annotations

Ça permet d’utiliser des annotations de type modernes (InferenceEngine | None) sans soucis de compatibilité.

Ça n’impacte pas l’exécution, c’est surtout pour le typing.

from fastapi import FastAPI, HTTPException

FastAPI = l’objet principal qui représente ton application web.

HTTPException = une exception spéciale pour renvoyer une erreur HTTP propre (500, 404, etc.) avec un message.

from app.schemas import TransactionInput, PredictionOutput

Tu importes les contrats (Pydantic).

TransactionInput décrit ce que /predict accepte.

PredictionOutput décrit ce que /predict renvoie.

Avantage: FastAPI génère automatiquement la doc /docs à partir de ça.

from app.inference import InferenceEngine

Tu importes la classe qui sait charger le modèle et faire la prédiction.

Ça permet de garder main.py “HTTP-only” (propre et maintenable).

app = FastAPI(title="Fraud Detection API", version="0.1.0")

Tu crées ton application.

title et version servent à /docs et /openapi.json.

engine: InferenceEngine | None = None

Variable globale qui contiendra le modèle chargé.

Au début: None parce qu’on n’a pas encore démarré le serveur.

@app.on_event("startup")

Décorateur: “ce code s’exécute une seule fois quand le serveur démarre”.

But: charger le modèle une fois, pas à chaque requête.

def load_model() -> None:

Fonction appelée au démarrage.

Retourne None (normal, c’est juste un hook).

global engine

On dit à Python qu’on veut modifier la variable engine globale (celle définie au-dessus).

Sinon, Python créerait une variable locale engine et l’API resterait avec engine=None.

try: engine = InferenceEngine()

On instancie InferenceEngine:

charge models/model.joblib

lit models/config.json

lit models/features.json

Si une version sklearn ne match pas, si un fichier manque, ça pète ici.

Et c’est bien: on veut que ça se voie au démarrage.

print("✅ Model and config loaded")

Log simple pour confirmer que l’initialisation est OK.

except Exception as e: ... engine = None

Si ça casse: on log l’erreur, et on laisse engine=None.

Résultat: /health peut répondre OK (service vivant), mais /predict renverra 500 (modèle pas prêt).

@app.get("/health") + def health(): return {"status":"ok"}

Route HTTP GET.

Quand on appelle http://127.0.0.1:8000/health, FastAPI exécute cette fonction.

Ça sert au monitoring: “le service répond”.

@app.post("/predict", response_model=PredictionOutput)

Route HTTP POST /predict.

response_model=PredictionOutput = FastAPI valide et documente la réponse (et la montre dans Swagger).

def predict(transaction: TransactionInput):

transaction est automatiquement rempli par FastAPI:

il lit le JSON du body

il valide avec Pydantic

si ça ne correspond pas → 422 (validation error) automatique

if engine is None: raise HTTPException(500, ...)

Sécurité: si le modèle n’a pas été chargé, on refuse.

500 = erreur serveur (logique ici: l’API est mal initialisée).

result = engine.predict(transaction.model_dump())

transaction est un objet Pydantic.

model_dump() transforme ça en dict Python pur.

On passe ce dict à la logique ML.

return result

FastAPI convertit automatiquement le dict en JSON.

Et comme on a response_model, ça se retrouve dans le schéma /docs.

# 2) schemas.py 

expliqué (pour comprendre pourquoi /docs existe)

Ton PDF montre un schéma TransactionInput et PredictionOutput. C’est exactement ça. 

Fraud Detection API - Swagger UI

Concept:

Pydantic = garde du corps: il bloque les inputs cassés.

FastAPI s’en sert pour générer Swagger.

Points importants:

les champs marqués * dans Swagger = obligatoires

“Additional properties forbidden” = extra="forbid" → si tu envoies un champ en trop, FastAPI renvoie 422.

# 3) Explication du Swagger UI 

Le PDF “Fraud Detection API - Swagger UI” est littéralement un snapshot de /docs. 

Fraud Detection API - Swagger UI

Ce que ça veut dire, section par section
Fraud Detection API /openapi.json

/openapi.json est un fichier JSON généré automatiquement, standard “OpenAPI”.

Il décrit toute ton API: routes, schémas, types, erreurs.

Swagger UI (la page /docs) lit ce JSON pour afficher une interface.

default

C’est un “tag” (groupe) automatique.
Ça liste tes routes.

GET /health

Route GET

Renvoie un JSON simple

Sert à vérifier que le service répond.

POST /predict

Route POST

Prend un JSON (TransactionInput)

Renvoie un JSON (PredictionOutput)

Schemas

C’est LA partie la plus importante.

TransactionInput

Tu vois:

amt, lat, long, merch_lat, merch_long, city_pop (numériques)

merchant, category, gender, city, state, job (strings)
Et le PDF montre “Additional properties forbidden” → donc pas de champ en plus. 

Fraud Detection API - Swagger UI

PredictionOutput

Tu vois:

label

proba_fraud (borné entre 0 et 1)

threshold

scenario 

Fraud Detection API - Swagger UI

HTTPValidationError / ValidationError

Ça, c’est FastAPI qui dit:

“Si tu envoies un JSON invalide, voilà le format de l’erreur 422.”

Et tu l’as déjà vu quand ton curl était mal formé.

# 4) Comment “tu l’as construit” (la phrase qui manquait)

Tu n’as pas “fabriqué Swagger à la main”.

Tu as écrit:

des routes (@app.get, @app.post) dans main.py

des modèles Pydantic dans schemas.py

FastAPI a fait le reste:

génère /openapi.json

affiche /docs

valide automatiquement les entrées

documente automatiquement les sorties

Donc oui:

Tu as construit /docs indirectement en écrivant du code propre.

# 5) Ce que tu dois retenir (version simple)

FastAPI = un serveur Python qui répond à des routes (/health, /predict)

main.py = le “routeur” (HTTP)

schemas.py = le contrat (validation + doc)

inference.py = le cerveau ML (chargement + prédiction)

/docs = une doc automatique basée sur routes + schémas 

Fraud Detection API - Swagger UI

#################################################################################################################################
inference.py 

# Imports

from __future__ import annotations

Permet d’utiliser des types modernes (str | Path | None) sans soucis.

Ça ne change pas la logique, c’est du confort + compatibilité typing.

import json

Sert à lire config.json et features.json.

from pathlib import Path

Path = gestion propre des chemins de fichiers (Windows/Linux/Docker).

Évite les \\ et les concaténations de strings dégueu.

from typing import Any

Permet d’annoter des structures “JSON-like” (dicts hétérogènes) sans se battre.

import joblib

Sert à charger model.joblib.

joblib.load() reconstruit ton pipeline sklearn sérialisé.

import pandas as pd

On crée un DataFrame à partir du dict d’entrée.

Pourquoi pandas ici ? Parce que sklearn (surtout ColumnTransformer + OneHot) adore recevoir un DataFrame avec noms de colonnes.

# La classe InferenceEngine

class InferenceEngine:

C’est un wrapper autour de ton pipeline + configs.

Objectif: encapsuler tout ce qui est “ML inference” dans un objet.

# Docstring
"""
Load artifacts (pipeline + config + features) and run inference.
No training here. Ever.
"""
“No training here” = règle de prod : pas de fit() dans l’API.

Ton API charge un artefact déjà entraîné, point.

__init__ = chargement des artefacts
def __init__(self, models_dir: str | Path | None = None):

Paramètre optionnel:

si None → on utilise .../models automatiquement.

si tu veux tester → tu peux passer un autre dossier.

# Calcul du chemin de base
base_dir = Path(__file__).resolve().parents[1]


__file__ = chemin du fichier inference.py

resolve() = chemin absolu

parents[1] = remonte 2 niveaux:

.../fraud-api/app/inference.py

parents[0] = app/

parents[1] = fraud-api/

Donc base_dir = racine du projet.

👉 Pourquoi c’est important ?

Parce que ça marche pareil en local et en Docker.

Sinon, Path("models") dépend du répertoire courant et peut casser.

# Choix du dossier models
models_dir = Path(models_dir) if models_dir is not None else (base_dir / "models")


Si tu passes un dossier → on l’utilise.

Sinon → fraud-api/models.

# Définition des chemins de fichiers
model_path = models_dir / "model.joblib"
config_path = models_dir / "config.json"
features_path = models_dir / "features.json"


Path / "file" = concaténation de chemin propre.

Fonctionne sous Windows/Linux.

# Checks d’existence
if not model_path.exists(): raise FileNotFoundError(...)
...


Ça évite un crash cryptique plus loin.

Ça rend l’erreur claire: “il manque tel fichier”.

👉 Très important en prod: fail fast au startup.

Chargement du pipeline
self.pipeline = joblib.load(model_path)


Reconstruit l’objet sklearn complet:

preprocess (ColumnTransformer)

modèle (RandomForest)

C’est LA ligne qui a cassé avant quand sklearn était en mauvaise version.

# Lecture de config.json
with open(config_path, "r", encoding="utf-8") as f:
    self.config = json.load(f)


config.json = décisions métier:

thresholds

default_scenario

labels

# Lecture de features.json
with open(features_path, "r", encoding="utf-8") as f:
    self.features = json.load(f)


features.json = contrat technique:

required features

forbidden features

etc.

# Extraction des paramètres utiles
self.default_scenario = self.config["default_scenario"]
self.thresholds = self.config["thresholds"]
self.labels = self.config["labels"]
self.required_features = self.features["required"]


On “met en mémoire” ce qu’on utilisera souvent.

Ça évite d’aller relire self.config["..."] partout.

predict = inférence (la partie scoring)

# Signature
def predict(self, data: dict[str, Any], scenario: str | None = None) -> dict[str, Any]:


data = dict Python (venant de transaction.model_dump() dans main.py)

scenario optionnel (plus tard, tu pourras le passer via query param)

# Choix du scénario
scenario = scenario or self.default_scenario


Si l’appelant ne donne rien → on prend le défaut.

# Vérif scénario
if scenario not in self.thresholds:
    raise ValueError(...)


Empêche les KeyError.

Erreur explicite: “scénario inconnu”.

# Récupération du seuil
threshold = float(self.thresholds[scenario])


json.load peut donner int/float, on force en float.

threshold est une décision métier.

Construction de X (DataFrame)
X = pd.DataFrame([data], columns=self.required_features)


On crée un DataFrame à 1 ligne.

Colonnes imposées dans un ordre stable (celui de features.json).

Pourquoi c’est important ?

ColumnTransformer s’appuie sur les noms

l’ordre stable évite les surprises si un dict arrive dans un ordre différent

# Prédiction probabilité fraude
proba = float(self.pipeline.predict_proba(X)[0, 1])


predict_proba renvoie une matrice:

[0,0] prob classe 0

[0,1] prob classe 1 (= fraude)

On prend donc [0,1].

float(...) pour être sûr que c’est JSON-serializable.

# Décision label
label = self.labels["fraud"] if proba >= threshold else self.labels["ok"]


Règle métier:

si proba au-dessus du seuil → fraude

sinon → OK

Les mots (Fraude/OK) viennent du config, pas du code.

# Retour dict
return {
  "label": ...,
  "proba_fraud": ...,
  "threshold": ...,
  "scenario": ...
}


Ça correspond exactement à PredictionOutput.

FastAPI s’occupe de transformer en JSON.

# A retenir (simple)

__init__ = charge les artefacts une fois

predict() = transforme le dict en DataFrame, appelle predict_proba, applique le seuil

features.json garantit l’ordre et les noms

config.json contient la logique métier (seuils + labels)


#################################################################################################################################

# Imports
from __future__ import annotations

Permet d’utiliser des annotations modernes sans se battre.

Ça ne change pas ton runtime, c’est surtout du typing.

from typing import Literal

Literal["M","F"] permet de dire: gender ne peut être que M ou F.

Si tu envoies "gender": "X", FastAPI renvoie 422.

from pydantic import BaseModel, Field, ConfigDict

BaseModel = classe de base Pydantic pour créer un schéma.

Field = ajouter des contraintes (ex: min/max).

ConfigDict = config Pydantic v2 (et ça évite les confusions avec Pydantic v1).

class TransactionInput(BaseModel):

C’est le format d’entrée de ton endpoint /predict.

Quand FastAPI reçoit le JSON, il le parse en TransactionInput.

Si ça ne correspond pas → FastAPI refuse automatiquement (422).

model_config = ConfigDict(extra="forbid")

Très important.

Ça dit: “si le JSON contient un champ en plus, je refuse”.

Exemple: si quelqu’un envoie zip ou dob, tu bloques.

Pourquoi c’est bien ?

protège ton modèle

protège ton contrat

évite les données “bizarres” en prod

# Sections “Numériques” et “Catégorielles”

Ici tu listes exactement les features attendues.

Pydantic vérifie:

présence des champs

types (float / str)

et pour gender: valeurs autorisées

⚠️ Un détail: Pydantic va accepter des choses comme "amt": "87.23" en convertissant parfois. C’est ok pour un POC, mais on peut durcir plus tard si tu veux du strict.

class PredictionOutput(BaseModel):

C’est le format de sortie de /predict.

Tu ne l’utilises pas “à la main”: tu renvoies un dict, FastAPI valide et sérialise.

proba_fraud: float = Field(..., ge=0.0, le=1.0)

Field(... veut dire “champ obligatoire”.

ge=0.0, le=1.0 = contrainte: la proba doit être entre 0 et 1.

Si ton code bug et renvoie 1.2, FastAPI hurle au lieu de sortir une réponse incohérente.

label, threshold, scenario

Simple et clair.

C’est exactement ce que ton InferenceEngine renvoie.

# 3) Ce que schemas.py “crée” automatiquement

Grâce à schemas.py, FastAPI peut:

valider les inputs

renvoyer des erreurs 422 propres

générer /docs

générer /openapi.json

Donc oui, ton Swagger vient de ces classes.

# 4) Mini test mental (pour vérifier que tu as compris)

Si tu envoies:

{ "amt": 10, "...": "...", "zip": "83000" }


➡️ Réponse: 422 (extra field interdit)
Parce que extra="forbid".

Si tu envoies:

{ "amt": 10 }


➡️ Réponse: 422 (champs manquants)

Si tu envoies:

{ ..., "gender": "X" }


➡️ Réponse: 422 (pas dans Literal)