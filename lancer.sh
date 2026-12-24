#!/usr/bin/env bash
# Lance l'application (Linux / macOS) : installe les dépendances puis démarre le serveur
set -e
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
python3 code/api.py
