# Projet « Métro, Efrei, Dodo » : commandes de l'application (Version 2, GTFS IDFM)
PYTHON ?= python3
GTFS ?= Version2_Version3/gtfs

.PHONY: install data run

install:
	$(PYTHON) -m pip install -r requirements.txt

data:
	$(PYTHON) -m backend.pretraitement_gtfs --gtfs $(GTFS) --sortie data/metro_v2.json

run:
	$(PYTHON) code/api.py