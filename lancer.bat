@echo off
REM Lance l'application sous Windows : installe les dependances puis demarre le serveur
python -m pip install -r requirements.txt
python code/api.py
