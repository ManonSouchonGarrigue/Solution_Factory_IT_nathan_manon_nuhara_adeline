#!/usr/bin/env bash
# Lance le backend (Linux / macOS) : installe les dépendances puis démarre l'API
set -e
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
[ -f data/metro_v2.json ] || python3 -m backend.pretraitement_gtfs --gtfs Version2_Version3/gtfs --sortie data/metro_v2.json
python3 -m backend.api
