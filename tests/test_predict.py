from fastapi.testclient import TestClient
from app.main import app

def test_predict_valid_payload():
    payload = {
        "amt": 87.23,
        "lat": 48.8566,
        "long": 2.3522,
        "merch_lat": 48.8650,
        "merch_long": 2.3300,
        "city_pop": 2148000,
        "merchant": "fraud_Rippin, Kub and Mann",
        "category": "shopping_net",
        "gender": "M",
        "city": "PARIS",
        "state": "FR",
        "job": "Engineer, data",
    }

    with TestClient(app) as client:
        r = client.post("/predict", json=payload)
        assert r.status_code == 200

        data = r.json()
        assert data["label"] in ["OK", "Fraude"]
        assert 0.0 <= data["proba_fraud"] <= 1.0
        assert "threshold" in data
        assert "scenario" in data
