FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1

# Les dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
