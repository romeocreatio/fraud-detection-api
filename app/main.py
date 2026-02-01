from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from app.inference import InferenceEngine
from app.schemas import PredictionOutput, TransactionInput

engine: InferenceEngine | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan handler: runs once on startup and once on shutdown.
    This is more reliable than deprecated on_event() and works well with TestClient.
    """
    global engine
    try:
        engine = InferenceEngine()
        print("✅ Model and config loaded")
        yield
    except Exception as e:
        print(f"❌ Failed to load artifacts: {type(e).__name__}: {e}")
        engine = None
        # On laisse l'app démarrer quand même, mais /predict renverra 500
        yield
    finally:
        engine = None


app = FastAPI(title="Fraud Detection API", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    # service up
    return {"status": "ok"}


@app.post("/predict", response_model=PredictionOutput)
def predict(transaction: TransactionInput):
    if engine is None:
        raise HTTPException(status_code=500, detail="Model not loaded")

    return engine.predict(transaction.model_dump())
