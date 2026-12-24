@echo off
REM Lance l'application sous Windows : installe les dependances puis demarre le serveur
python -m pip install -r requirements.txt
if not exist data\metro_v2.json (
  python -m backend.pretraitement_gtfs --gtfs Version2_Version3/gtfs --sortie data/metro_v2.json
)
python code/api.py