@echo off
REM Lance le backend sous Windows (sans make) : installe les dependances puis demarre l'API
python -m pip install -r requirements.txt
if not exist data\metro_v2.json (
  python -m backend.pretraitement_gtfs --gtfs Version2_Version3/gtfs --sortie data/metro_v2.json
)
python -m backend.api
