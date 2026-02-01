# Image légère et explicite (pas de latest)
FROM python:3.12-slim

# Bonnes pratiques: éviter les .pyc, logs flush
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Dossier de travail dans le conteneur
WORKDIR /app

# Installer les dépendances système minimales (souvent utiles pour numpy/scipy)
# Slim est minimal, mais scipy/numpy wheels s'installent généralement sans build tools sur Linux.
# On garde ça léger.
RUN pip install --no-cache-dir --upgrade pip

# Copier d'abord les requirements pour profiter du cache Docker
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copier le code + modèles
COPY app /app/app
COPY models /app/models

# Sécurité: user non-root
RUN useradd -m appuser
USER appuser

# Exposer le port (documentation; le -p du docker run fait le mapping)
EXPOSE 8000

# Lancer l'API: IMPORTANT host=0.0.0.0 pour être accessible depuis l'hôte
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
