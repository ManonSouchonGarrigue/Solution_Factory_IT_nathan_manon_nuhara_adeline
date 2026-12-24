# Projet « Métro, Efrei, Dodo » : commandes de l'application (Version 2, GTFS IDFM)
PYTHON ?= python3

.PHONY: install run

install:
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) code/api.py
