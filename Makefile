# Projet « Métro, Efrei, Dodo » : commandes du backend (Version 2, GTFS IDFM)
PYTHON ?= python3
GTFS ?= Version2_Version3/gtfs

.PHONY: install data run test

install:
	$(PYTHON) -m pip install -r requirements.txt

data:
	$(PYTHON) -m backend.pretraitement_gtfs --gtfs $(GTFS) --sortie data/metro_v2.json

run:
	$(PYTHON) -m backend.api

test:
	$(PYTHON) -m pytest -q backend/tests
