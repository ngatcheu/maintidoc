FROM python:3.12.16-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14

WORKDIR /app
ENV PYTHONUNBUFFERED=1

# Les dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Un utilisateur sans privilèges, même uid que l'utilisateur WSL : les fichiers écrits
# dans eval/ lui appartiennent, et une faille dans le code ne donne pas root
RUN useradd --uid 1000 --create-home app
USER app
