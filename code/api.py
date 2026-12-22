"""API web : lien entre les algos et l'interface.

lancer avec : python code/api.py
"""
import json
from pathlib import Path

from flask import Flask, jsonify, request

from acpm import kruskal
from Quai import Quai, est_fortement_connexe
from graphe import Graphe
from itineraire import itineraire

FICHIER_DONNEES = Path(__file__).resolve().parent.parent / "data" / "metro_v2.json"

# avec des changements à 0 s, Dijkstra change de ligne 5 fois pour gagner 12 s
# on compte donc 60 s par changement pour choisir le trajet, retirées de la durée affichée
COUT_CHANGEMENT = 60


def charger_donnees():
    with open(FICHIER_DONNEES, encoding="utf-8") as f:
        return json.load(f)


def construire_graphe(donnees, cout_changement=0):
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

    # changements de ligne, 0 s en V2 par défaut
    for station_id, station in stations.items():
        for ligne_a in station["lignes"]:
            for ligne_b in station["lignes"]:
                if ligne_a != ligne_b:
                    graphe.ajouter_arete(quai(station_id, ligne_a), quai(station_id, ligne_b), cout_changement)
    return graphe


app = Flask(__name__, static_folder="../front", static_url_path="")
donnees = charger_donnees()
graphe = construire_graphe(donnees)
graphe_trajets = construire_graphe(donnees, COUT_CHANGEMENT)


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
    # stations dans l'ordre où le parcours les atteint, pour l'animation
    depart = next(iter(graphe))
    parcours = []
    for quai in graphe.parcours_profondeur(depart):
        if quai.station_id not in parcours:
            parcours.append(quai.station_id)

    return jsonify({
        "parcours": parcours,
        "connexe": est_fortement_connexe(graphe),
        "nb_stations": len(donnees["stations"]),
        "nb_quais": len(graphe),
        "nb_lignes": len(donnees["lignes"]),
    })


def lire_directions(donnees):
    """(ligne, a, b) -> terminus des métros qui vont de a vers b"""
    directions = {}
    for troncon in donnees["troncons"]:
        for sens, terminus in troncon["directions"].items():
            a, b = sens.split(">")
            directions[troncon["ligne"], a, b] = set(terminus)
    return directions


directions = lire_directions(donnees)


def decouper_en_etapes(chemin):
    """une étape = un métro qu'on prend sans en descendre"""
    etapes = []
    for a, b in zip(chemin, chemin[1:]):
        if a.ligne != b.ligne:
            continue  # on change de ligne à pied

        terminus = directions[a.ligne, a.station_id, b.station_id]
        # même ligne mais aucun terminus en commun : il faut changer de métro
        # (par exemple d'une branche à l'autre de la ligne 7)
        if etapes and etapes[-1]["ligne"] == a.ligne and etapes[-1]["direction"] & terminus:
            etapes[-1]["stations"].append(b.station_id)
            etapes[-1]["direction"] &= terminus
        else:
            etapes.append({"ligne": a.ligne, "stations": [a.station_id, b.station_id], "direction": terminus.copy()})

    for etape in etapes:
        # certains métros s'arrêtent avant le bout, on affiche plutôt les vrais terminus
        vrais = {donnees["stations"][s]["nom"] for s in donnees["lignes"][etape["ligne"]]["terminus"]}
        etape["direction"] = sorted(etape["direction"] & vrais or etape["direction"])
    return etapes


@app.get("/api/itineraire")
def api_itineraire():
    try:
        duree, chemin = itineraire(graphe_trajets, request.args.get("depart", ""), request.args.get("arrivee", ""))
    except ValueError as erreur:
        return jsonify({"erreur": str(erreur)}), 404

    changements_de_ligne = sum(a.ligne != b.ligne for a, b in zip(chemin, chemin[1:]))
    return jsonify({
        "duree": duree - changements_de_ligne * COUT_CHANGEMENT,
        "etapes": decouper_en_etapes(chemin),
    })


@app.get("/api/acpm")
def api_acpm():
    total, arbre = kruskal(graphe)
    return jsonify({
        "poids_total": total,
        # les correspondances (0 s) sont dans l'arbre mais ne se voient pas sur la carte
        "troncons": [
            {"ligne": a.ligne, "a": a.station_id, "b": b.station_id, "poids": poids}
            for poids, a, b in arbre if a.ligne == b.ligne
        ],
    })


if __name__ == "__main__":
    app.run(port=5000)
