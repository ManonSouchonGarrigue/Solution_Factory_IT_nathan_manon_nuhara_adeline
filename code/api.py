"""API web : lien entre les algos et l'interface.

lancer avec : python code/api.py
"""
import json
from pathlib import Path

from flask import Flask, jsonify

from Quai import Quai, est_fortement_connexe
from graphe import Graphe

FICHIER_DONNEES = Path(__file__).resolve().parent.parent / "data" / "metro_v2.json"


def charger_donnees():
    with open(FICHIER_DONNEES, encoding="utf-8") as f:
        return json.load(f)


def construire_graphe(donnees):
    """pareil que dans Quai.py mais avec le JSON, pas besoin des fichiers GTFS"""
    stations = donnees["stations"]
    graphe = Graphe(oriente=True)

    def quai(station_id, ligne):
        return Quai(station_id, stations[station_id]["nom"], ligne)

    # on ajoute tous les quais d'abord, sinon une station sans tronçon serait oubliée
    for station_id, station in stations.items():
        for ligne in station["lignes"]:
            graphe.ajouter_sommet(quai(station_id, ligne))

    # "a>b" = le métro va de a vers b (certaines boucles sont à sens unique)
    for troncon in donnees["troncons"]:
        ligne = troncon["ligne"]
        for sens in troncon["directions"]:
            a, b = sens.split(">")
            graphe.ajouter_arete(quai(a, ligne), quai(b, ligne), troncon["duree"])

    # changements de ligne, 0 s en V2
    for station_id, station in stations.items():
        for ligne_a in station["lignes"]:
            for ligne_b in station["lignes"]:
                if ligne_a != ligne_b:
                    graphe.ajouter_arete(quai(station_id, ligne_a), quai(station_id, ligne_b), 0)
    return graphe


app = Flask(__name__, static_folder="../front", static_url_path="")
donnees = charger_donnees()
graphe = construire_graphe(donnees)


@app.get("/")
def accueil():
    return app.send_static_file("index.html")


@app.get("/api/reseau")
def reseau():
    """données pour dessiner la carte"""
    return jsonify({
        "lignes": donnees["lignes"],
        "stations": [
            {cle: station[cle] for cle in ("id", "nom", "lat", "lon", "lignes")}
            for station in donnees["stations"].values()
        ],
        "troncons": [
            {cle: troncon[cle] for cle in ("ligne", "a", "b", "duree")}
            for troncon in donnees["troncons"]
        ],
    })


@app.get("/api/connexite")
def connexite():
    return jsonify({
        "connexe": est_fortement_connexe(graphe),
        "nb_stations": len(donnees["stations"]),
        "nb_quais": len(graphe),
        "nb_lignes": len(donnees["lignes"]),
    })


if __name__ == "__main__":
    app.run(port=5000)
